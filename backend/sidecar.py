import sys

import uvicorn

from vibeflow.api import app, health

HOST = "127.0.0.1"
PORT = 8765


def main() -> None:
    if sys.argv[1:] == ["--check"]:
        print(health().model_dump_json())
    elif len(sys.argv) == 1:
        uvicorn.run(app, host=HOST, port=PORT, proxy_headers=False, access_log=False)
    else:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
