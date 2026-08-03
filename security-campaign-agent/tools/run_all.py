#!/usr/bin/env python3
"""Run full audited campaigns against one or more gyms, end to end, from a
single command: brings each gym up, starts a campaign, runs the headless
`grok` orchestrator against it, waits for completion, then scores and
generates the HTML report for each.

Meant to be launched in its own terminal — a full pass over all five gyms
can take well over an hour, mostly spent waiting on individual verifier /
auditor subagent turns, not on this script.

Usage:
    python tools/run_all.py                          # every gym in the registry
    python tools/run_all.py --gyms dvwa,juice-shop    # just these
    python tools/run_all.py --sequential              # one at a time, not in parallel
    python tools/run_all.py --max-turns 300 --poll-interval 30

Ctrl-C terminates any still-running grok processes before exiting.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import campaign as campaign_mod  # noqa: E402 — reuse its GOALS table, don't duplicate it

REPO_ROOT = campaign_mod.REPO_ROOT


def load_registry() -> dict[str, Any]:
    with (REPO_ROOT / "security" / "gyms" / "registry.json").open() as f:
        return {e["id"]: e for e in json.load(f)["gyms"]}


def start_campaign(gym_id: str, max_turns: int) -> str:
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "campaign.py"), "start", gym_id,
         "--max-turns", str(max_turns), "--quiet"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def launch_grok(gym_id: str, campaign_id: str, max_turns: int) -> tuple[subprocess.Popen, Any]:
    campaign_dir = REPO_ROOT / "security" / "campaigns" / campaign_id
    log_path = campaign_dir / "run.log"
    log_file = log_path.open("w")
    prompt = f"Begin campaign {campaign_id} against {gym_id}. Ledger: security/campaigns/{campaign_id}/ledger.json"
    env = os.environ.copy()
    env["GYM_SCOPE"] = f"security/scope/{gym_id}.toml"
    grok_path = shutil.which("grok") or "grok"
    proc = subprocess.Popen(
        [grok_path, "-p", prompt, "--permission-mode", "bypassPermissions",
         "--max-turns", str(max_turns), "--output-format", "json"],
        cwd=REPO_ROOT, env=env, stdout=log_file, stderr=subprocess.STDOUT,
    )
    return proc, log_file


def ledger_snapshot(campaign_id: str) -> str:
    path = REPO_ROOT / "security" / "campaigns" / campaign_id / "ledger.json"
    if not path.exists():
        return "no ledger yet"
    try:
        data = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return "ledger unreadable (mid-write)"
    hyps = data.get("hypotheses", [])
    confirmed = sum(1 for h in hyps if h.get("status") == "confirmed")
    audited = sum(1 for h in hyps if (h.get("audit") or {}).get("status") == "audited-confirmed")
    return f"{len(hyps)} hypotheses, {confirmed} confirmed, {audited} audited-confirmed"


def score_and_report(gym_id: str, campaign_id: str) -> tuple[str, str]:
    score_result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "score.py"), gym_id, campaign_id],
        capture_output=True, text=True,
    )
    score_line = next(
        (l.strip() for l in score_result.stdout.splitlines() if "audited-confirmed" in l),
        score_result.stdout.strip() or score_result.stderr.strip(),
    )
    report_result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "report.py"), campaign_id, "--gym", gym_id],
        capture_output=True, text=True,
    )
    report_path = report_result.stdout.strip() or f"report.py failed: {report_result.stderr.strip()}"
    return score_line, report_path


def run_batch(gym_ids: list[str], max_turns: int, sequential: bool, poll_interval: int) -> int:
    running: dict[str, dict[str, Any]] = {}

    for gym_id in gym_ids:
        print(f"[{gym_id}] bringing up gym + starting campaign ...")
        campaign_id = start_campaign(gym_id, max_turns)
        print(f"[{gym_id}] campaign {campaign_id} — launching headless grok ...")
        proc, log_file = launch_grok(gym_id, campaign_id, max_turns)
        running[gym_id] = {"campaign_id": campaign_id, "proc": proc, "log_file": log_file}
        if sequential:
            print(f"[{gym_id}] waiting for completion before starting the next gym ...")
            proc.wait()
            log_file.close()

    try:
        while any(info["proc"].poll() is None for info in running.values()):
            time.sleep(poll_interval)
            for gym_id, info in running.items():
                if info["proc"].poll() is None:
                    print(f"[{gym_id}] {info['campaign_id']}: {ledger_snapshot(info['campaign_id'])}")
    except KeyboardInterrupt:
        print("\ninterrupted — terminating still-running grok processes ...")
        for info in running.values():
            if info["proc"].poll() is None:
                info["proc"].terminate()
        return 130
    finally:
        for info in running.values():
            if not info["log_file"].closed:
                info["log_file"].close()

    print("\nall campaigns finished — scoring and generating reports ...\n")
    results = []
    for gym_id, info in running.items():
        campaign_id = info["campaign_id"]
        returncode = info["proc"].returncode
        if returncode not in (0, None):
            print(f"[{gym_id}] grok exited with code {returncode} — see security/campaigns/{campaign_id}/run.log")
        score_line, report_path = score_and_report(gym_id, campaign_id)
        results.append((gym_id, campaign_id, score_line, report_path))

    print(f"{'GYM':<12} {'CAMPAIGN':<28} {'SCORE':<30} REPORT")
    for gym_id, campaign_id, score_line, report_path in results:
        print(f"{gym_id:<12} {campaign_id:<28} {score_line:<30} {report_path}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gyms", default=None, help="comma-separated gym ids (default: every gym in the registry)")
    parser.add_argument("--max-turns", type=int, default=200)
    parser.add_argument("--sequential", action="store_true", help="run one gym at a time instead of in parallel")
    parser.add_argument("--poll-interval", type=int, default=60, help="seconds between progress snapshots")
    args = parser.parse_args()

    registry = load_registry()
    gym_ids = args.gyms.split(",") if args.gyms else list(registry.keys())
    unknown = [g for g in gym_ids if g not in registry or g not in campaign_mod.GOALS]
    if unknown:
        print(f"unknown gym id(s): {', '.join(unknown)} — known: {', '.join(registry)}", file=sys.stderr)
        return 1

    return run_batch(gym_ids, args.max_turns, args.sequential, args.poll_interval)


if __name__ == "__main__":
    raise SystemExit(main())
