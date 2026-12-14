"""Packaged control-plane test using a disposable profile."""
import json
import os
import subprocess
import tempfile

from smoke import API, reachable, require_free_port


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
    check()
