#!/usr/bin/env python3
import os
import sys
import json
import sqlite3
import shutil
import subprocess
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home() / "PERFECT-OS"
BASE = ROOT / "PKG"
DATA = BASE / "DATA"
DB = DATA / "packages.db"
REPO = BASE / "REPOSITORIES" / "official.json"
LOG = BASE / "LOGS" / "pkg.log"

PREFIX = Path(os.environ.get(
    "PREFIX", "/data/data/com.termux/files/usr"
))
NATIVE_PKG = PREFIX / "bin/pkg"

CATALOG = {
    "perfect-os": {
        "type": "local", "version": "2.0.0",
        "path": str(ROOT),
        "description": "PERFECT-OS platform",
        "dependencies": []
    },
    "n7": {
        "type": "local", "version": "1.0.0",
        "path": str(Path.home() / "N7"),
        "description": "N7 intelligence system",
        "dependencies": []
    },
    "lux": {
        "type": "local", "version": "0.1.0",
        "path": str(ROOT / "lux"),
        "description": "LUX operating system",
        "dependencies": []
    },
    "ballerina": {
        "type": "local", "version": "1.0.0",
        "path": str(ROOT / "languages/ballerina"),
        "description": "Ballerina language integration",
        "dependencies": []
    },
    "hg002": {
        "type": "local", "version": "2.0.0",
        "path": str(ROOT / "INTEGRATIONS/HG002-CASE-STUDY"),
        "description": "HG002 genomics module",
        "dependencies": []
    }
}

NATIVE_PACKAGES = {
    "git": "git",
    "curl": "curl",
    "jq": "jq",
    "clang": "clang",
    "make": "make",
    "cmake": "cmake",
    "python": "python",
    "sqlite": "sqlite",
    "rust": "rust",
    "nodejs": "nodejs",
    "wget": "wget",
    "nano": "nano",
    "ninja": "ninja",
    "openssl": "openssl"
}


def now():
    return datetime.now(timezone.utc).isoformat()


def log(message):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{now()} | {message}\n")


def database():
    DATA.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute("""
        CREATE TABLE IF NOT EXISTS installed (
            name TEXT PRIMARY KEY,
            version TEXT,
            type TEXT,
            source TEXT,
            installed_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY,
            timestamp TEXT,
            action TEXT,
            package TEXT,
            result TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS package_metadata (
            name TEXT PRIMARY KEY,
            version TEXT,
            description TEXT,
            dependencies TEXT,
            package_type TEXT
        )
    """)
    db.commit()
    return db


def record(db, action, name, result):
    db.execute(
        "INSERT INTO events(timestamp,action,package,result) "
        "VALUES(?,?,?,?)",
        (now(), action, name, result)
    )
    db.commit()
    log(f"{action} {name}: {result}")


def native_command():
    if NATIVE_PKG.is_file():
        return [str(NATIVE_PKG)]

    apt = shutil.which("apt-get")
    if apt:
        return [apt]

    return None


def native(args):
    command = native_command()
    if not command:
        print("No supported native package backend found.")
        return False

    print("+ Native backend:", " ".join(command + args))
    try:
        return subprocess.run(command + args, check=False).returncode == 0
    except OSError as exc:
        print("Backend error:", exc)
        return False


def update():
    BASE.joinpath("REPOSITORIES").mkdir(parents=True, exist_ok=True)

    for name, item in CATALOG.items():
        item.setdefault("dependencies", [])

    REPO.write_text(json.dumps({
        "name": "PERFECT-OS Official Repository",
        "version": "2",
        "updated": now(),
        "packages": CATALOG
    }, indent=2) + "\n", encoding="utf-8")

    db = database()
    for name, item in CATALOG.items():
        db.execute("""
            INSERT OR REPLACE INTO package_metadata
            VALUES(?,?,?,?,?)
        """, (
            name, item["version"], item["description"],
            json.dumps(item["dependencies"]), item["type"]
        ))
    db.commit()
    db.close()

    print("PERFECT-OS package metadata updated.")
    return native(["update"])


def install(names):
    db = database()
    success = True
    native_names = []

    for name in names:
        item = CATALOG.get(name)

        if item and item["type"] == "local":
            path = Path(item["path"]).expanduser()

            if not path.exists():
                print(f"Package unavailable: {name} ({path})")
                record(db, "install", name, "unavailable")
                success = False
                continue

            for dependency in item.get("dependencies", []):
                if dependency not in CATALOG and dependency not in NATIVE_PACKAGES:
                    print(f"Unknown dependency: {dependency}")
                    success = False
                    break
            else:
                db.execute("""
                    INSERT OR REPLACE INTO installed
                    VALUES(?,?,?,?,?)
                """, (
                    name, item["version"], "local",
                    str(path), now()
                ))
                record(db, "install", name, "registered")
                print("PERFECT-OS package registered:", name)
        else:
            native_names.append(NATIVE_PACKAGES.get(name, name))

    db.commit()
    db.close()

    if native_names:
        ok = native(["install"] + native_names)
        db = database()
        for name in names:
            if name in native_names or NATIVE_PACKAGES.get(name) in native_names:
                if ok:
                    db.execute("""
                        INSERT OR REPLACE INTO installed
                        VALUES(?,?,?,?,?)
                    """, (
                        name, "native", "native",
                        "system package backend", now()
                    ))
                    record(db, "install", name, "installed")
                else:
                    record(db, "install", name, "failed")
        db.commit()
        db.close()
        success = success and ok

    return success


def remove(names):
    db = database()
    success = True
    native_names = []

    for name in names:
        row = db.execute(
            "SELECT type FROM installed WHERE name=?", (name,)
        ).fetchone()

        if row and row[0] == "local":
            db.execute("DELETE FROM installed WHERE name=?", (name,))
            record(db, "remove", name, "unregistered")
            print("Unregistered PERFECT-OS package:", name)

        elif row and row[0] == "native":
            native_names.append((name, NATIVE_PACKAGES.get(name, name)))

        else:
            print("Package is not registered:", name)

    db.commit()
    db.close()

    if native_names:
        ok = native(["uninstall"] + [backend for _, backend in native_names])
        success = success and ok

        db = database()
        for name, _backend in native_names:
            if ok:
                db.execute("DELETE FROM installed WHERE name=?", (name,))
                record(db, "remove", name, "removed")
            else:
                record(db, "remove", name, "failed")
        db.commit()
        db.close()

    return success

def listing():
    db = database()
    rows = db.execute(
        "SELECT name,version,type,source FROM installed ORDER BY name"
    ).fetchall()

    print("PERFECT-OS INSTALLED PACKAGES")
    print("-" * 72)

    for name, version, kind, source in rows:
        print(f"{name:18} {version:12} {kind:10} {source}")

    print(f"\nTotal: {len(rows)}")
    db.close()


def search(term):
    term = term.lower()
    for name, item in sorted(CATALOG.items()):
        description = item.get("description", "")
        if term in name.lower() or term in description.lower():
            print(f"{name:20} {description}")

    for name in sorted(NATIVE_PACKAGES):
        if term in name.lower():
            print(f"{name:20} Native system package")


def info(name):
    item = CATALOG.get(name)

    if item:
        print(json.dumps({"name": name, **item}, indent=2))
        return 0

    if name in NATIVE_PACKAGES:
        print(json.dumps({
            "name": name,
            "type": "native",
            "backend": str(native_command())
        }, indent=2))
        return 0

    print("Package not found:", name)
    return 1


def doctor():
    print("PERFECT-OS PACKAGE SYSTEM")
    print("-------------------------")
    print("Project:", ROOT)
    print("Database:", DB)
    print("Repository:", REPO)
    print("Python:", sys.executable)
    print("Native backend:", native_command() or "unavailable")
    print("Database available:", DB.exists())
    print("Repository available:", REPO.exists())

    db = database()
    print("Registered packages:", db.execute(
        "SELECT COUNT(*) FROM installed"
    ).fetchone()[0])
    print("Recorded events:", db.execute(
        "SELECT COUNT(*) FROM events"
    ).fetchone()[0])
    print("Catalog packages:", len(CATALOG))
    db.close()

    return 0


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("help", "--help", "-h"):
        print("""
PERFECT-OS PKG

  pkg update
  pkg upgrade [-y]
  pkg install PACKAGE...
  pkg remove PACKAGE...
  pkg uninstall PACKAGE...
  pkg search TERM
  pkg list
  pkg list-installed
  pkg info PACKAGE
  pkg clean
  pkg doctor
  pkg repository list
  pkg version
""")
        return 0

    cmd, *rest = args

    if cmd == "update":
        return 0 if update() else 1
    if cmd == "upgrade":
        return 0 if native(["upgrade"] + rest) else 1
    if cmd == "install":
        return 0 if rest and install([x for x in rest if not x.startswith("-")]) else 1
    if cmd in ("remove", "uninstall"):
        return 0 if rest and remove([x for x in rest if not x.startswith("-")]) else 1
    if cmd in ("list", "list-installed"):
        listing()
        return 0
    if cmd == "search":
        search(" ".join(rest))
        return 0
    if cmd == "info" and rest:
        return info(rest[0])
    if cmd == "clean":
        return 0 if native(["clean"]) else 1
    if cmd == "doctor":
        return doctor()
    if cmd == "repository" and rest and rest[0] == "list":
        print("perfect-os-official:", REPO)
        print("native-backend:", native_command())
        return 0
    if cmd == "version":
        print("PERFECT-OS PKG 2.0.0")
        return 0

    print("Unknown command:", cmd)
    return 1


if __name__ == "__main__":
    sys.exit(main())
