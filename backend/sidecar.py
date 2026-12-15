import sys
import socket
import threading

import uvicorn

from vibeflow.api import app, health

HOST = "127.0.0.1"
PORT = 8765


def managed() -> None:
    from vibeflow.control import Control, data_root, serve

    if sys.stdin.isatty() or sys.stdout.isatty():
        raise SystemExit(2)
    from io import TextIOWrapper
    if isinstance(sys.stdin, TextIOWrapper):
        sys.stdin.reconfigure(encoding="utf-8")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        if sys.platform == "win32":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind((HOST, PORT))
        listener.listen()
        server = uvicorn.Server(uvicorn.Config(
            app, host=HOST, port=PORT, proxy_headers=False, access_log=False, log_level="error"
        ))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            serve(Control(data_root()), sys.stdin, sys.stdout)
        finally:
            server.should_exit = True
            thread.join(timeout=3)


def main() -> None:
    if sys.argv[1:] == ["--check"]:
        print(health().model_dump_json())
    elif sys.argv[1:] == ["--managed"]:
        managed()
    elif len(sys.argv) == 1:
        uvicorn.run(app, host=HOST, port=PORT, proxy_headers=False, access_log=False)
    else:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
