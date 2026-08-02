#!/usr/bin/env python3
"""CLI for reading and writing a campaign's hypothesis ledger.

Schema follows docs/design/complete-design.html §I.4. Hypothesis IDs are
auto-assigned (H1, H2, ...). All writes are whole-file rewrites of the
ledger JSON — simple and safe for the single-writer-at-a-time shape a
campaign orchestrator actually has.

A `confirmed` hypothesis is the *verifier's* claim, not proof. Nothing
counts toward a gym's pass score (tools/score.py) until it also has
audit.status == "audited-confirmed" — set by an independent auditor
(tools/ledger.py record-audit) that never sees the verifier's own evidence.
See docs/design/complete-design.html §I.4a.

Usage:
    python tools/ledger.py init --campaign-id ID --gym GYM --goal "..." [--max-turns N]
    python tools/ledger.py add-hypothesis --ledger PATH --statement "..." [--parent H1] [--priority 0.7] [--class sqli] [--location "vulnerabilities/sqli/"]
    python tools/ledger.py update-status --ledger PATH --id H1 --status confirmed [--evidence-ref path] [--spawns H4,H5]
    python tools/ledger.py record-audit --ledger PATH --id H1 --audit-status audited-confirmed --method deterministic-script [--evidence-ref path] [--notes "..."]
    python tools/ledger.py status --ledger PATH
    python tools/ledger.py list --ledger PATH [--status confirmed] [--audit-status pending]
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
VALID_STATUSES = {"untested", "testing", "confirmed", "refuted", "inconclusive"}
VALID_AUDIT_STATUSES = {"pending", "audited-confirmed", "disputed", "not-independently-testable"}
VALID_AUDIT_METHODS = {"deterministic-script", "independent-subagent", "source-proof"}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_ledger_path(campaign_id: str) -> Path:
    return REPO_ROOT / "security" / "campaigns" / campaign_id / "ledger.json"


def load(path: Path) -> dict[str, Any]:
    with path.open() as f:
        return json.load(f)


def save(path: Path, ledger: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        json.dump(ledger, f, indent=2)
        f.write("\n")


def next_hypothesis_id(ledger: dict[str, Any]) -> str:
    existing = [h["id"] for h in ledger["hypotheses"]]
    nums = [int(m.group(1)) for hid in existing if (m := re.match(r"H(\d+)$", hid))]
    return f"H{max(nums, default=0) + 1}"


def cmd_init(args: argparse.Namespace) -> int:
    ledger = {
        "campaign_id": args.campaign_id,
        "target": args.gym,
        "goal": {
            "type": "positive",
            "statement": args.goal,
            "success_condition": "all_known_issues_confirmed_or_budget_exhausted",
            "budget": {"max_turns": args.max_turns, "max_verifier_spawns": args.max_verifier_spawns},
        },
        "created_at": now_iso(),
        "hypotheses": [],
        "attack_graph_edges": [],
    }
    path = Path(args.ledger) if args.ledger else default_ledger_path(args.campaign_id)
    save(path, ledger)
    print(str(path))
    return 0


def cmd_add_hypothesis(args: argparse.Namespace) -> int:
    path = Path(args.ledger)
    ledger = load(path)
    hid = next_hypothesis_id(ledger)
    entry = {
        "id": hid,
        "statement": args.statement,
        "status": "untested",
        "priority": args.priority,
        "parent": args.parent,
        "class": args.vuln_class,
        "location": args.location,
        "evidence_ref": None,
        "spawned_hypotheses": [],
        "audit": {"status": "pending", "method": None, "evidence_ref": None, "notes": None},
        "created_at": now_iso(),
    }
    ledger["hypotheses"].append(entry)
    if args.parent:
        for h in ledger["hypotheses"]:
            if h["id"] == args.parent and hid not in h["spawned_hypotheses"]:
                h["spawned_hypotheses"].append(hid)
    save(path, ledger)
    print(hid)
    return 0


def cmd_update_status(args: argparse.Namespace) -> int:
    if args.status not in VALID_STATUSES:
        print(f"invalid status '{args.status}' — must be one of {sorted(VALID_STATUSES)}", flush=True)
        return 1
    path = Path(args.ledger)
    ledger = load(path)
    for h in ledger["hypotheses"]:
        if h["id"] == args.id:
            h["status"] = args.status
            h["updated_at"] = now_iso()
            if args.evidence_ref:
                h["evidence_ref"] = args.evidence_ref
            if args.spawns:
                for sid in args.spawns.split(","):
                    sid = sid.strip()
                    if sid and sid not in h["spawned_hypotheses"]:
                        h["spawned_hypotheses"].append(sid)
            if args.status == "confirmed":
                # any fresh confirmed claim needs (re-)auditing — never
                # inherit a stale audit verdict from an earlier status change
                h["audit"] = {"status": "pending", "method": None, "evidence_ref": None, "notes": None}
            save(path, ledger)
            print(f"{args.id}: {args.status}")
            return 0
    print(f"no hypothesis with id {args.id}")
    return 1


def cmd_record_audit(args: argparse.Namespace) -> int:
    if args.audit_status not in VALID_AUDIT_STATUSES:
        print(f"invalid audit-status '{args.audit_status}' — must be one of {sorted(VALID_AUDIT_STATUSES)}")
        return 1
    if args.method not in VALID_AUDIT_METHODS:
        print(f"invalid method '{args.method}' — must be one of {sorted(VALID_AUDIT_METHODS)}")
        return 1
    path = Path(args.ledger)
    ledger = load(path)
    for h in ledger["hypotheses"]:
        if h["id"] == args.id:
            if h["status"] != "confirmed":
                print(f"{args.id} has status '{h['status']}', not 'confirmed' — nothing to audit")
                return 1
            h["audit"] = {
                "status": args.audit_status,
                "method": args.method,
                "evidence_ref": args.evidence_ref,
                "notes": args.notes,
                "audited_at": now_iso(),
            }
            save(path, ledger)
            print(f"{args.id}: audit={args.audit_status} ({args.method})")
            return 0
    print(f"no hypothesis with id {args.id}")
    return 1


def cmd_status(args: argparse.Namespace) -> int:
    ledger = load(Path(args.ledger))
    counts: dict[str, int] = {s: 0 for s in VALID_STATUSES}
    audit_counts: dict[str, int] = {s: 0 for s in VALID_AUDIT_STATUSES}
    confirmed = 0
    for h in ledger["hypotheses"]:
        counts[h["status"]] = counts.get(h["status"], 0) + 1
        if h["status"] == "confirmed":
            confirmed += 1
            audit_status = (h.get("audit") or {}).get("status", "pending")
            audit_counts[audit_status] = audit_counts.get(audit_status, 0) + 1
    print(f"campaign: {ledger['campaign_id']}  target: {ledger.get('target', '?')}")
    print(f"goal: {ledger['goal']['statement']}")
    print(f"hypotheses: {len(ledger['hypotheses'])} total")
    for status in ("confirmed", "refuted", "testing", "untested", "inconclusive"):
        print(f"  {status:14s} {counts.get(status, 0)}")
    if confirmed:
        print(f"of {confirmed} confirmed, audit status:")
        for astatus in ("audited-confirmed", "pending", "disputed", "not-independently-testable"):
            if audit_counts.get(astatus):
                print(f"  {astatus:24s} {audit_counts[astatus]}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    ledger = load(Path(args.ledger))
    for h in ledger["hypotheses"]:
        if args.status and h["status"] != args.status:
            continue
        if args.audit_status and (h.get("audit") or {}).get("status") != args.audit_status:
            continue
        print(json.dumps(h))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init")
    p.add_argument("--campaign-id", required=True)
    p.add_argument("--gym", required=True)
    p.add_argument("--goal", required=True)
    p.add_argument("--max-turns", type=int, default=400)
    p.add_argument("--max-verifier-spawns", type=int, default=60)
    p.add_argument("--ledger", default=None, help="override default path")

    p = sub.add_parser("add-hypothesis")
    p.add_argument("--ledger", required=True)
    p.add_argument("--statement", required=True)
    p.add_argument("--parent", default=None)
    p.add_argument("--priority", type=float, default=0.5)
    p.add_argument("--class", dest="vuln_class", default=None)
    p.add_argument("--location", default=None)

    p = sub.add_parser("update-status")
    p.add_argument("--ledger", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--status", required=True)
    p.add_argument("--evidence-ref", default=None)
    p.add_argument("--spawns", default=None, help="comma-separated hypothesis ids this result spawned")

    p = sub.add_parser("record-audit")
    p.add_argument("--ledger", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--audit-status", required=True)
    p.add_argument("--method", required=True)
    p.add_argument("--evidence-ref", default=None)
    p.add_argument("--notes", default=None)

    p = sub.add_parser("status")
    p.add_argument("--ledger", required=True)

    p = sub.add_parser("list")
    p.add_argument("--ledger", required=True)
    p.add_argument("--status", default=None)
    p.add_argument("--audit-status", default=None)

    args = parser.parse_args()
    return {
        "init": cmd_init,
        "add-hypothesis": cmd_add_hypothesis,
        "update-status": cmd_update_status,
        "record-audit": cmd_record_audit,
        "status": cmd_status,
        "list": cmd_list,
    }[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
