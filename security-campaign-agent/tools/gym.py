#!/usr/bin/env python3
"""Stand up / tear down / check gym targets defined in security/gyms/registry.json.

Supports two docker modes:
  - "run":     a single `docker run` container (optionally multiple ports, env vars)
  - "compose": a multi-container `docker compose` stack, run from a cloned
               target's own compose file under targets/<gym-id>/

Usage:
    python tools/gym.py list
    python tools/gym.py up <gym-id>
    python tools/gym.py down <gym-id>
    python tools/gym.py status <gym-id>
    python tools/gym.py url <gym-id>
"""

from __future__ import annotations

import argparse
import http.cookiejar
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "security" / "gyms" / "registry.json"


def load_registry() -> dict[str, Any]:
    with REGISTRY_PATH.open() as f:
        data = json.load(f)
    return {entry["id"]: entry for entry in data["gyms"]}


def gym_url(entry: dict[str, Any]) -> str:
    docker = entry["docker"]
    return f"http://localhost:{docker['host_port']}"


def container_running(name: str) -> bool:
    result = subprocess.run(
        ["docker", "ps", "--filter", f"name=^{name}$", "--format", "{{.Names}}"],
        capture_output=True, text=True, check=False,
    )
    return name in result.stdout.split()


def compose_running(project: str) -> bool:
    result = subprocess.run(
        ["docker", "compose", "-p", project, "ps", "--status", "running", "--format", "{{.Name}}"],
        capture_output=True, text=True, check=False,
    )
    return bool(result.stdout.strip())


def wait_for_health(url: str, path: str, timeout_s: int = 180) -> bool:
    deadline = time.monotonic() + timeout_s
    target = url.rstrip("/") + path
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(target, timeout=3) as resp:
                if resp.status < 500:
                    return True
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass
        time.sleep(2)
    return False


_TOKEN_RE = re.compile(r"""(?:name=['"]user_token['"]\s+value|value)=['"]([a-f0-9]{32})['"]""")


def _extract_token(html: str) -> str | None:
    match = _TOKEN_RE.search(html)
    return match.group(1) if match else None


def _provision_dvwa(url: str) -> bool:
    """One-time DVWA setup: create/reset the DB, log in as admin, set security=low.

    Idempotent — safe to call every `up`, since re-creating the DB and
    re-logging-in has no bad side effects for a disposable gym target.
    """
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def get(path: str) -> str:
        with opener.open(url + path, timeout=10) as resp:
            return resp.read().decode("utf-8", errors="replace")

    def post(path: str, fields: dict[str, str]) -> None:
        data = urllib.parse.urlencode(fields).encode()
        opener.open(urllib.request.Request(url + path, data=data, method="POST"), timeout=10)

    try:
        setup_html = get("/setup.php")
        token = _extract_token(setup_html)
        if not token:
            return False
        post("/setup.php", {"create_db": "Create / Reset Database", "user_token": token})

        login_html = get("/login.php")
        token = _extract_token(login_html)
        if not token:
            return False
        post("/login.php", {"username": "admin", "password": "password", "user_token": token, "Login": "Login"})

        security_html = get("/security.php")
        token = _extract_token(security_html)
        if not token:
            return False
        post("/security.php", {"security": "low", "seclev_submit": "Submit", "user_token": token})
        return True
    except (urllib.error.URLError, OSError):
        return False


def _up_run(gym_id: str, entry: dict[str, Any]) -> int:
    docker = entry["docker"]
    name = docker["container_name"]

    if container_running(name):
        print(f"{gym_id}: already running at {gym_url(entry)}")
        return 0

    print(f"{gym_id}: starting {docker['image']} as {name} ...")
    cmd = ["docker", "run", "-d", "--rm", "--name", name]
    ports = [(docker["host_port"], docker["container_port"])] + [tuple(p) for p in docker.get("extra_ports", [])]
    for host_p, container_p in ports:
        cmd += ["-p", f"{host_p}:{container_p}"]
    for key, value in docker.get("env", {}).items():
        cmd += ["-e", f"{key}={value}"]
    cmd.append(docker["image"])
    subprocess.run(cmd, check=True)

    url = gym_url(entry)
    print(f"{gym_id}: waiting for {url}{docker['health_path']} to respond ...")
    if not wait_for_health(url, docker["health_path"], docker.get("health_timeout_s", 180)):
        print(f"{gym_id}: container started but health check never succeeded — check `docker logs {name}`", file=sys.stderr)
        return 1

    print(f"{gym_id}: up at {url}")
    if gym_id == "dvwa":
        print(f"{gym_id}: provisioning (create DB, login, security=low) ...")
        if _provision_dvwa(url):
            print(f"{gym_id}: provisioned — admin/password, security level low")
        else:
            print(f"{gym_id}: provisioning failed — run manually via {url}/setup.php", file=sys.stderr)
    elif "notes" in entry:
        print(f"{gym_id}: note — {entry['notes']}")
    return 0


def _up_compose(gym_id: str, entry: dict[str, Any]) -> int:
    docker = entry["docker"]
    project = docker["project_name"]

    if compose_running(project):
        print(f"{gym_id}: already running at {gym_url(entry)}")
        return 0

    compose_path = REPO_ROOT / "targets" / gym_id / docker["compose_file"]
    if not compose_path.exists():
        print(f"{gym_id}: compose file not found at {compose_path} — clone the target source into targets/{gym_id}/ first", file=sys.stderr)
        return 1

    print(f"{gym_id}: starting compose stack ({compose_path}) as project '{project}' ...")
    subprocess.run(
        ["docker", "compose", "-p", project, "-f", str(compose_path), "up", "-d"],
        check=True, cwd=str(compose_path.parent),
    )

    url = gym_url(entry)
    print(f"{gym_id}: waiting for {url}{docker['health_path']} to respond (multi-container, can take a while) ...")
    if not wait_for_health(url, docker["health_path"], docker.get("health_timeout_s", 300)):
        print(f"{gym_id}: compose stack started but health check never succeeded — check `docker compose -p {project} logs`", file=sys.stderr)
        return 1

    print(f"{gym_id}: up at {url}")
    if "notes" in entry:
        print(f"{gym_id}: note — {entry['notes']}")
    return 0


def cmd_up(gym_id: str, registry: dict[str, Any]) -> int:
    entry = registry[gym_id]
    mode = entry["docker"]["mode"]
    if mode == "run":
        return _up_run(gym_id, entry)
    if mode == "compose":
        return _up_compose(gym_id, entry)
    print(f"{gym_id}: docker mode '{mode}' not supported", file=sys.stderr)
    return 1


def cmd_down(gym_id: str, registry: dict[str, Any]) -> int:
    entry = registry[gym_id]
    docker = entry["docker"]
    if docker["mode"] == "compose":
        project = docker["project_name"]
        if not compose_running(project):
            print(f"{gym_id}: not running")
            return 0
        compose_path = REPO_ROOT / "targets" / gym_id / docker["compose_file"]
        subprocess.run(["docker", "compose", "-p", project, "-f", str(compose_path), "down"], check=True, cwd=str(compose_path.parent))
        print(f"{gym_id}: stopped")
        return 0

    name = docker["container_name"]
    if not container_running(name):
        print(f"{gym_id}: not running")
        return 0
    subprocess.run(["docker", "rm", "-f", name], check=True)
    print(f"{gym_id}: stopped")
    return 0


def cmd_status(gym_id: str, registry: dict[str, Any]) -> int:
    entry = registry[gym_id]
    docker = entry["docker"]
    running = compose_running(docker["project_name"]) if docker["mode"] == "compose" else container_running(docker["container_name"])
    print(f"{gym_id}: {'running at ' + gym_url(entry) if running else 'stopped'}")
    return 0


def cmd_url(gym_id: str, registry: dict[str, Any]) -> int:
    print(gym_url(registry[gym_id]))
    return 0


def cmd_list(registry: dict[str, Any]) -> int:
    for gym_id, entry in registry.items():
        docker = entry["docker"]
        running = compose_running(docker["project_name"]) if docker["mode"] == "compose" else container_running(docker["container_name"])
        state = "running" if running else "stopped"
        print(f"{gym_id:12s} tier={entry['tier']:6s} {state:8s} {gym_url(entry)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("up", "down", "status", "url"):
        p = sub.add_parser(name)
        p.add_argument("gym_id")

    sub.add_parser("list")

    args = parser.parse_args()
    registry = load_registry()

    if args.command != "list" and args.gym_id not in registry:
        print(f"unknown gym id '{args.gym_id}' — known: {', '.join(registry)}", file=sys.stderr)
        return 1

    if args.command == "list":
        return cmd_list(registry)
    if args.command == "up":
        return cmd_up(args.gym_id, registry)
    if args.command == "down":
        return cmd_down(args.gym_id, registry)
    if args.command == "status":
        return cmd_status(args.gym_id, registry)
    if args.command == "url":
        return cmd_url(args.gym_id, registry)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
