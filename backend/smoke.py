"""Run only in an isolated test VM with fresh local build outputs."""

import json
import os
import socket
import subprocess
import sys
import time
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXT = ".exe" if os.name == "nt" else ""
API = ROOT / "dist" / "vibeflow-api" / ("vibeflow-api" + EXT)
GUI = ROOT.parent / "apps/desktop/src-tauri/target/debug" / ("vibeflow" + EXT)
ADDRESS = ("127.0.0.1", 8765)


def require_free_port() -> None:
    try:
        with socket.create_connection(ADDRESS, timeout=2):
            raise RuntimeError("Port already occupied")
    except ConnectionRefusedError:
        return
    except TimeoutError:
        # A TCP timeout alone cannot prove the port is free. Never reuse a listener.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if sys.platform == "win32":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(ADDRESS)


def reachable() -> bool:
    conn = HTTPConnection(*ADDRESS, timeout=2)
    try:
        try:
            conn.connect()
        except (ConnectionRefusedError, TimeoutError):
            return False
        conn.request("GET", "/api/v1/health")
        response = conn.getresponse()
        if response.status != 200 or json.loads(response.read(256)) != {"status": "ok"}:
            raise RuntimeError("Unexpected health response")
        return True
    finally:
        conn.close()


def desktop(expected: int) -> None:
    result = subprocess.run([GUI], timeout=45, check=False)
    if result.returncode != expected:
        raise RuntimeError(f"WebView expected {expected}, received {result.returncode}")
    print("WebView PASS", "online" if expected == 41 else "offline", flush=True)


def smoke(gui: bool) -> None:
    require_free_port()
    if json.loads(subprocess.check_output([API, "--check"], timeout=30)) != {"status": "ok"}:
        raise RuntimeError("Invalid executable response")
    with subprocess.Popen([API]) as child:
        try:
            deadline = time.monotonic() + 30
            while not reachable():
                if child.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("Sidecar did not start")
                time.sleep(0.2)
            print("Sidecar and HTTP health PASS", flush=True)
            if gui:
                desktop(41)
            if child.poll() is not None:
                raise RuntimeError("Sidecar exited early")
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                    raise
    require_free_port()
    print("Sidecar stop PASS", flush=True)
    if gui:
        desktop(42)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--desktop"]):
        raise SystemExit(2)
    smoke("--desktop" in sys.argv)
