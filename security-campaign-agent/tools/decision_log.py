#!/usr/bin/env python3
"""CLI for the append-only decision log (docs/design/complete-design.html §I.4).

One JSON line per decision point — hypothesis selection, validation
escalation, stop condition. Written before the campaign acts on the
decision, never edited after. This is what makes campaign reasoning
traceable after the fact (§I.9) instead of only its outcomes.

Usage:
    python tools/decision_log.py append --log PATH --round N --type hypothesis_selection --data '{"chosen":"H12",...}'
    python tools/decision_log.py list --log PATH [--type hypothesis_selection]
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cmd_append(args: argparse.Namespace) -> int:
    try:
        data = json.loads(args.data)
    except json.JSONDecodeError as e:
        print(f"--data is not valid JSON: {e}")
        return 1
    record = {"ts": now_iso(), "round": args.round, "decision_type": args.type, **data}
    path = Path(args.log)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(record) + "\n")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    path = Path(args.log)
    if not path.exists():
        return 0
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if args.type and record.get("decision_type") != args.type:
                continue
            print(json.dumps(record))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("append")
    p.add_argument("--log", required=True)
    p.add_argument("--round", type=int, required=True)
    p.add_argument("--type", required=True, choices=["hypothesis_selection", "validation_escalation", "stop_condition"])
    p.add_argument("--data", required=True, help="JSON object merged into the record")

    p = sub.add_parser("list")
    p.add_argument("--log", required=True)
    p.add_argument("--type", default=None)

    args = parser.parse_args()
    return {"append": cmd_append, "list": cmd_list}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
