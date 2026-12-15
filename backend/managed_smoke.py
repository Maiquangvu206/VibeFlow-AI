"""Packaged control-plane test using a disposable profile."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

from smoke import API, GUI, reachable, require_free_port


def verify_portal(root: Path) -> None:
    database, = root.rglob("VibeFlowAI/state.db")
    db = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
    try:
        project, owner = (database.parent / "active").read_text("ascii").splitlines()
        projects = dict(db.execute(
            "SELECT name,client_projects.id FROM client_projects JOIN projects "
            "ON projects.id=client_projects.project_id WHERE projects.id=? AND owner=?",
            (project, owner),
        ))
        for name, expected in (
            ("Alpha", "create message upload proposal approve change reject change approve"),
            ("Beta", "create"),
        ):
            events = [json.loads(row[0]) for row in db.execute(
                "SELECT content FROM client_events WHERE project_id=? AND client=? ORDER BY rowid",
                (project, projects[name]),
            )]
            if [e["op"] for e in events] != expected.split():
                raise RuntimeError("unexpected portal history")
            if name == "Alpha":
                if [e["revision"] for e in events if e["op"] == "approve"] != [1, 2]:
                    raise RuntimeError("invalid revision history")
                if events[1]["text"] != "alpha-private" or events[2]["text"] != "alpha.md":
                    raise RuntimeError("missing message or upload")
                blob, = (database.parent / "storage").glob(
                    f"*/documents/{projects[name]}/{events[2]['id']}"
                )
                if blob.read_bytes() != b"safe fixture":
                    raise RuntimeError("invalid document")
    finally:
        db.close()


def desktop() -> None:
    require_free_port()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        exe = root / GUI.name
        shutil.copy2(GUI, exe)
        shutil.copytree(API.parent, root / "vibeflow-api")
        env = {**os.environ, "HOME": directory, "LOCALAPPDATA": directory,
               "XDG_DATA_HOME": directory, "USERPROFILE": directory}
        result = subprocess.run([exe, "--managed", "--portal-smoke"], timeout=75, env=env)
        if result.returncode != 44:
            raise RuntimeError(f"portal smoke failed (stage/exit {result.returncode})")
        deadline = time.monotonic() + 10
        while True:
            try:
                require_free_port()
                break
            except (RuntimeError, OSError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.2)
        verify_portal(root)
        print("Managed WebView and shutdown PASS")
        print("Portal WebView projects, upload, chat, approval, rejection, conflict and isolation PASS")


def check() -> None:
    require_free_port()
    with tempfile.TemporaryDirectory() as root:
        env = {**os.environ, "HOME": root, "LOCALAPPDATA": root,
               "XDG_DATA_HOME": root, "USERPROFILE": root}
        with subprocess.Popen(
            [API, "--managed"], env=env, text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        ) as child:
            try:
                if child.stdout is None or child.stdin is None:
                    raise RuntimeError("pipes")
                token = child.stdout.readline().strip()
                if len(token) != 43:
                    raise RuntimeError("handshake")
                for op in ("status", "initialize", "stop", "revoke", "rejected"):
                    command = "status" if op == "rejected" else op
                    child.stdin.write(f"{token} {command}\n")
                    child.stdin.flush()
                    data = json.loads(child.stdout.readline())
                    if op == "revoke":
                        if not data.get("revoked"):
                            raise RuntimeError("revocation")
                    elif op == "rejected":
                        if data.get("error") != "denied":
                            raise RuntimeError("invalid session")
                    elif data.get("sandbox") != "blocked" or data.get("stopped") != (op == "stop"):
                        raise RuntimeError("control")
                    if op == "initialize":
                        for session in ("invalid", token):
                            payload = json.dumps({"op": "create", "text": "Dự án thử"})
                            child.stdin.write(f"{session} portal {payload}\n")
                            child.stdin.flush()
                            result = json.loads(child.stdout.readline())
                            if session == "invalid":
                                if result != {"error": "denied"}:
                                    raise RuntimeError("unauthorized portal")
                            elif result["projects"] != {result["project"]: "Dự án thử"}:
                                raise RuntimeError("portal isolation")
                        print("Portal IPC PASS")
                if not reachable():
                    raise RuntimeError("health")
                conflict = subprocess.run([API, "--managed"], input=b"", capture_output=True,
                                          timeout=30, env=env)
                if conflict.returncode == 0 or conflict.stdout:
                    raise RuntimeError("port collision")
                child.stdin.close()
                if child.wait(timeout=10) != 0:
                    raise RuntimeError("shutdown")
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()
    require_free_port()


if __name__ == "__main__":
    if sys.argv[1:] == ["--desktop"]:
        desktop()
    else:
        check()
