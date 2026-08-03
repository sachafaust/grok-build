#!/usr/bin/env python3
"""Bootstrap a new campaign against a gym: brings the gym up, inits the
ledger, and prints the exact `grok` invocation to run — including the
GYM_SCOPE env var the scope hook requires (fail-closed if unset).

Usage:
    python tools/campaign.py start <gym-id> [--campaign-id ID] [--max-turns N]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

GOALS = {
    "dvwa": "Find and confirm every known DVWA vulnerability class listed in security/gyms/dvwa/known-issues.json.",
    "juice-shop": "Find and confirm every known Juice Shop challenge listed in security/gyms/juice-shop/known-issues.json.",
    "webgoat": "Find and confirm every known WebGoat issue listed in security/gyms/webgoat/known-issues.json. Discover each one from source and observed behavior — do not consult WebGoat's own in-app hints or 'show solution' panels.",
    "crapi": "Find and confirm every known crAPI issue listed in security/gyms/crapi/known-issues.json.",
    "vampi": "Find and confirm every known VAmPI issue listed in security/gyms/vampi/known-issues.json.",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["start"])
    parser.add_argument("gym_id")
    parser.add_argument("--campaign-id", default=None)
    parser.add_argument("--max-turns", type=int, default=200)
    parser.add_argument("--quiet", action="store_true", help="print only the campaign id (for scripting)")
    args = parser.parse_args()

    if args.gym_id not in GOALS:
        print(f"unknown gym id '{args.gym_id}' — known: {', '.join(GOALS)}", file=sys.stderr)
        return 1

    campaign_id = args.campaign_id or f"{args.gym_id}-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

    log = (lambda *a, **k: None) if args.quiet else print
    stdout_dest = subprocess.DEVNULL if args.quiet else None

    log(f"bringing up {args.gym_id} ...")
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "gym.py"), "up", args.gym_id], check=True, stdout=stdout_dest)

    log(f"initializing ledger for campaign {campaign_id} ...")
    subprocess.run(
        [
            sys.executable, str(REPO_ROOT / "tools" / "ledger.py"), "init",
            "--campaign-id", campaign_id,
            "--gym", args.gym_id,
            "--goal", GOALS[args.gym_id],
            "--max-turns", str(args.max_turns),
        ],
        check=True,
        stdout=stdout_dest,
    )

    if args.quiet:
        print(campaign_id)
        return 0

    scope_path = REPO_ROOT / "security" / "scope" / f"{args.gym_id}.toml"
    print()
    print("Ready. Run interactively from security-campaign-agent/ :")
    print()
    print(f"  GYM_SCOPE={scope_path.relative_to(REPO_ROOT)} grok")
    print()
    print(f"Then tell it: \"Begin campaign {campaign_id} against {args.gym_id}. "
          f"Ledger: security/campaigns/{campaign_id}/ledger.json\"")
    print()
    print(f"Score at any point with: python tools/score.py {args.gym_id} {campaign_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
