#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home() / "PERFECT-OS"
AIX = ROOT / "aixgov"
POLICY = AIX / "policy" / "default.json"
LOG = AIX / "logs" / "install.log"
MANIFEST = AIX / "data" / "install-manifest.json"

PREFIX = Path(os.environ.get(
    "PREFIX", "/data/data/com.termux/files/usr"
))
TERMUX_PKG = PREFIX / "bin/pkg"


def load_policy():
    return json.loads(POLICY.read_text(encoding="utf-8"))


def log(message):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            f"{datetime.now(timezone.utc).isoformat()} | {message}\n"
        )


def detect():
    if TERMUX_PKG.is_file():
        return "pkg"
    if shutil.which("apt-get"):
        return "apt"
    return None


def command_for(manager):
    if manager == "pkg":
        return [str(TERMUX_PKG)]
    if manager == "apt":
        return [shutil.which("apt-get")]
    return None


def run(args):
    print("+", " ".join(args))
    try:
        return subprocess.run(args, check=False).returncode == 0
    except OSError as exc:
        print("Execution error:", exc)
        return False


def approve(kind, name, policy):
    if not policy.get("require_explicit_approval", True):
        return True

    if not sys.stdin.isatty():
        print("Approval required; refusing non-interactive installation.")
        log(f"DENIED | {kind} | {name} | non-interactive")
        return False

    answer = input(f"Approve installation of {kind}:{name}? [y/N] ")
    approved = answer.strip().lower() in ("y", "yes")

    log(f"APPROVAL | {kind} | {name} | {approved}")
    return approved


def install_pkg(name):
    manager = detect()
    command = command_for(manager)

    if not command:
        print("No supported native package backend.")
        return False

    if manager == "pkg":
        return run(command + ["install", name])

    return run(command + ["install", "-y", name])


def install_python(name):
    python = shutil.which("python3") or shutil.which("python")
    if not python:
        print("Python is not available.")
        return False

    return run([python, "-m", "pip", "install", name])


def verify_pkg(name):
    manager = detect()

    if manager == "pkg":
        result = subprocess.run(
            [str(TERMUX_PKG), "list-installed"],
            capture_output=True, text=True
        )
        return result.returncode == 0 and name in result.stdout

    if manager == "apt":
        return run(["dpkg-query", "-W", name])

    return False


def verify_python(name):
    python = shutil.which("python3") or shutil.which("python")
    if not python:
        return False

    try:
        result = subprocess.run(
            [python, "-m", "pip", "show", name],
            capture_output=True, text=True
        )
        return result.returncode == 0
    except OSError:
        return False


def install(kind, name):
    policy = load_policy()

    if not policy.get("automatic_installation", False):
        print("Installation disabled by policy.")
        return False

    if kind not in ("pkg", "pip"):
        print("Unsupported installer type:", kind)
        return False

    if not name or name.startswith("-") or any(
        c in name for c in "\n\r\t "
    ):
        print("Invalid package name.")
        return False

    manager = detect()
    approved_managers = policy.get("approved_package_managers", [])

    if kind == "pkg" and manager not in approved_managers:
        print("Native package backend is not authorized:", manager)
        return False

    if kind == "pip" and "pip" not in approved_managers:
        print("pip is not authorized.")
        return False

    log(f"REQUEST | {kind} | {name}")

    if not approve(kind, name, policy):
        return False

    if kind == "pkg":
        ok = install_pkg(name)
        verified = verify_pkg(name) if ok else False
    else:
        ok = install_python(name)
        verified = verify_python(name) if ok else False

    log(
        f"RESULT | {kind} | {name} | "
        f"install={ok} | verified={verified}"
    )

    print("Installed:", ok, "| Verified:", verified)
    return bool(ok and verified)


def manifest_install():
    if not MANIFEST.exists():
        print("Manifest missing:", MANIFEST)
        return False

    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    failed = []

    for item in data.get("packages", []):
        kind = item.get("type")
        name = item.get("name")

        if not kind or not name:
            failed.append(str(item))
            continue

        if not install(kind, name):
            failed.append(f"{kind}:{name}")

    print("Manifest installation finished.")

    if failed:
        print("Failed or unverified:")
        for item in failed:
            print("-", item)
        return False

    return True


def main():
    if len(sys.argv) < 2:
        print("Usage: installer.py managers|manifest|pkg NAME|pip NAME")
        return 1

    cmd = sys.argv[1]

    if cmd == "managers":
        print("Detected native manager:", detect())
        print("Native command:", command_for(detect()))
        print("Python:", shutil.which("python3") or shutil.which("python"))
        print("pip is invoked through Python.")
        return 0

    if cmd == "manifest":
        return 0 if manifest_install() else 1

    if cmd in ("pkg", "pip"):
        if len(sys.argv) < 3:
            print("Package name required.")
            return 1
        return 0 if install(cmd, sys.argv[2]) else 1

    print("Unknown command.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
