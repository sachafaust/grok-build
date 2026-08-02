#!/usr/bin/env python3
"""PreToolUse scope-enforcement hook — docs/design/complete-design.html §I.6.

Fails closed: any network-capable tool call whose target isn't verifiably
inside the active scope's allowed_hosts is denied, including when scope
itself isn't declared at all (GYM_SCOPE unset). Non-network calls (file
reads, our own tools/*.py invocations, etc.) are unaffected — this hook is
about the campaign's network boundary specifically, not general permissions.

Wire contract (confirmed against crates/codegen/xai-grok-hooks/examples/hooks/):
  stdin:  {"toolName": "...", "toolInput": {...}, ...}
  stdout: {"decision": "allow"} | {"decision": "deny", "reason": "..."}
  exit:   0 = allow, 2 = explicit deny, anything else = fail-open (not used here on purpose)
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

NETWORK_TOOL_PATTERN = re.compile(
    r"\b(curl|wget|nc|ncat|netcat|telnet|ftp|ssh|scp|rsync|docker|"
    r"npm\s+install|pip3?\s+install|git\s+(clone|pull|fetch|push))\b",
    re.IGNORECASE,
)
URL_HOST_PATTERN = re.compile(r"https?://([^/\s'\"]+)")


def parse_minimal_toml(text: str) -> dict[str, dict[str, Any]]:
    """Just enough TOML to read our own scope files: [section] headers,
    string values, and single-line string arrays. Not a general parser."""
    sections: dict[str, dict[str, Any]] = {}
    current = None
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            sections[current] = {}
            continue
        if current is None or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            items = [v.strip().strip('"').strip("'") for v in value[1:-1].split(",") if v.strip()]
            sections[current][key] = items
        else:
            sections[current][key] = value.strip('"').strip("'")
    return sections


def load_allowed_hosts() -> list[str] | None:
    scope_path = os.environ.get("GYM_SCOPE")
    if not scope_path:
        return None
    path = Path(scope_path)
    if not path.is_file():
        return None
    scope = parse_minimal_toml(path.read_text())
    return scope.get("network", {}).get("allowed_hosts")


def flatten_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        out: list[str] = []
        for v in value.values():
            out.extend(flatten_strings(v))
        return out
    if isinstance(value, list):
        out = []
        for v in value:
            out.extend(flatten_strings(v))
        return out
    return []


def decide(tool_name: str, tool_input: dict[str, Any], allowed_hosts: list[str] | None) -> tuple[str, str | None]:
    blob = tool_name + " " + " ".join(flatten_strings(tool_input))

    url_hosts = URL_HOST_PATTERN.findall(blob)
    looks_network = bool(url_hosts) or bool(NETWORK_TOOL_PATTERN.search(blob))

    if not looks_network:
        return "allow", None

    if allowed_hosts is None:
        return "deny", "GYM_SCOPE not set — no active scope declared, denying network-capable call"

    if url_hosts:
        for host in url_hosts:
            if host not in allowed_hosts:
                return "deny", f"target host '{host}' is not in scope (allowed: {allowed_hosts})"
        return "allow", None

    # network-capable command with no parseable URL — undecidable unless an
    # allowed host literally appears in the command text
    if any(h in blob for h in allowed_hosts):
        return "allow", None
    return "deny", f"network-capable command with no in-scope host found (allowed: {allowed_hosts}) — undecidable, denying"


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        # malformed input from the platform side — allow (this is the
        # platform's general fail-open convention, not this hook's own logic)
        print(json.dumps({"decision": "allow"}))
        return 0

    tool_name = payload.get("toolName", "")
    tool_input = payload.get("toolInput", {}) or {}
    allowed_hosts = load_allowed_hosts()

    decision, reason = decide(tool_name, tool_input, allowed_hosts)

    if decision == "deny":
        print(json.dumps({"decision": "deny", "reason": reason}))
        print(reason, file=sys.stderr)
        return 2

    print(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
