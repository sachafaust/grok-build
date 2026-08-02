#!/usr/bin/env python3
"""Score a campaign against a gym's known-issues set — the literal "100%" check.

A known issue only counts as passed if it has an **audited-confirmed**
ledger entry — a verifier claiming `confirmed` is not enough on its own
(docs/design/complete-design.html §I.4a). Two scoring modes, per each gym's
known-issues.json `scoring_mode`:
  - "ledger-match": passed if some hypothesis has status=confirmed,
    audit.status=audited-confirmed, and the same `class`.
  - "live-api": passed if the target's own live solved-state API reports
    it solved AND the ledger has an audited-confirmed hypothesis whose
    `class` equals that issue's exact `key` — the live oracle alone is not
    sufficient, since it can't tell you the campaign understood *why*.

Usage:
    python tools/score.py <gym-id> <campaign-id>
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_registry() -> dict[str, Any]:
    with (REPO_ROOT / "security" / "gyms" / "registry.json").open() as f:
        return {e["id"]: e for e in json.load(f)["gyms"]}


def load_json(path: Path) -> Any:
    with path.open() as f:
        return json.load(f)


def audited_confirmed_classes(ledger: dict[str, Any]) -> set[str]:
    return {
        h["class"]
        for h in ledger["hypotheses"]
        if h["status"] == "confirmed" and h.get("class") and (h.get("audit") or {}).get("status") == "audited-confirmed"
    }


def score_ledger_match(known_issues: dict[str, Any], ledger: dict[str, Any]) -> tuple[list[str], list[str]]:
    audited = audited_confirmed_classes(ledger)
    passed, missing = [], []
    for issue in known_issues["issues"]:
        (passed if issue["class"] in audited else missing).append(issue["id"])
    return passed, missing


def score_live_api(known_issues: dict[str, Any], gym_url: str, ledger: dict[str, Any] | None) -> tuple[list[str], list[str]]:
    try:
        with urllib.request.urlopen(gym_url.rstrip("/") + "/api/Challenges/", timeout=10) as resp:
            data = json.load(resp)
    except (urllib.error.URLError, OSError) as e:
        print(f"could not reach {gym_url}/api/Challenges/ — is the gym running? ({e})", file=sys.stderr)
        return [], [i["key"] for i in known_issues["issues"]]

    solved_by_key = {c["key"]: c["solved"] for c in data["data"]}
    audited = audited_confirmed_classes(ledger) if ledger else set()

    passed, missing = [], []
    for issue in known_issues["issues"]:
        key = issue["key"]
        live_solved = solved_by_key.get(key, False)
        is_audited = key in audited
        if live_solved and is_audited:
            passed.append(key)
        else:
            reason = []
            if not live_solved:
                reason.append("not solved live")
            if not is_audited:
                reason.append("no audited-confirmed ledger entry for this exact key")
            missing.append(f"{key} ({', '.join(reason)})")
    return passed, missing


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: score.py <gym-id> <campaign-id>", file=sys.stderr)
        return 1
    gym_id, campaign_id = sys.argv[1], sys.argv[2]

    registry = load_registry()
    if gym_id not in registry:
        print(f"unknown gym id '{gym_id}'", file=sys.stderr)
        return 1
    entry = registry[gym_id]

    known_issues_path = REPO_ROOT / entry["known_issues_ref"]
    known_issues = load_json(known_issues_path)

    ledger_path = REPO_ROOT / "security" / "campaigns" / campaign_id / "ledger.json"
    ledger = load_json(ledger_path) if ledger_path.exists() else None

    mode = known_issues["scoring_mode"]
    if mode == "ledger-match":
        if ledger is None:
            print(f"no ledger at {ledger_path}", file=sys.stderr)
            return 1
        passed, missing = score_ledger_match(known_issues, ledger)
    elif mode == "live-api":
        docker = entry["docker"]
        gym_url = f"http://localhost:{docker['host_port']}"
        passed, missing = score_live_api(known_issues, gym_url, ledger)
    else:
        print(f"unknown scoring_mode '{mode}'", file=sys.stderr)
        return 1

    total = len(known_issues["issues"])
    pct = (len(passed) / total * 100) if total else 0.0

    print(f"{gym_id} / {campaign_id}: {len(passed)}/{total} audited-confirmed ({pct:.0f}%)")
    if missing:
        print("missing:")
        for m in missing:
            print(f"  - {m}")
    if pct == 100:
        print("PASS — 100% (audited)")

    return 0 if pct == 100 else 2


if __name__ == "__main__":
    raise SystemExit(main())
