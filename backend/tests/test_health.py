from unittest.mock import patch

from fastapi.testclient import TestClient

import sidecar
from vibeflow.api import app


def test_contract() -> None:
    with TestClient(app) as client:
        path = "/api/v1/health"
        response = client.get(path, headers={"Origin": "https://example.invalid"})
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert "access-control-allow-origin" not in response.headers
        for origin in ("http://tauri.localhost", "tauri://localhost"):
            allowed = client.get(path, headers={"Origin": origin})
            assert allowed.headers["access-control-allow-origin"] == origin
        assert client.post(path).status_code == 405
        assert client.get("/docs").status_code == 404
        assert list(app.openapi()["paths"]) == [path]


def test_loopback() -> None:
    with patch("sys.argv", ["sidecar"]), patch("uvicorn.run") as run:
        sidecar.main()
        run.assert_called_once_with(
            app, host="127.0.0.1", port=8765, proxy_headers=False, access_log=False
        )
