"""Static checks for the intentionally narrow M0 desktop boundary."""

import json
import tomllib
import unittest
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1] / "apps/desktop/src-tauri"
CONFIG = json.loads((DESKTOP / "tauri.conf.json").read_text(encoding="utf-8"))
SECURITY = CONFIG["app"]["security"]


class DesktopPolicy(unittest.TestCase):
    def test_no_execution_grants(self) -> None:
        self.assertFalse(SECURITY.get("capabilities"))
        self.assertFalse(any((DESKTOP / "capabilities").rglob("*")))
        self.assertFalse(CONFIG["bundle"].get("externalBin"))
        manifest = tomllib.loads((DESKTOP / "Cargo.toml").read_text(encoding="utf-8"))
        self.assertNotIn("tauri-plugin-shell", manifest["dependencies"])
        self.assertNotIn("smoke", manifest["features"].get("default", []))

    def test_content_policy(self) -> None:
        directives = [part.split() for part in SECURITY["csp"].split(";") if part.strip()]
        self.assertCountEqual(directives, [
            ["default-src", "'self'"],
            ["connect-src", "'self'", "ipc:", "http://ipc.localhost", "http://127.0.0.1:8765"],
            ["frame-src", "'none'"],
            ["object-src", "'none'"],
            ["base-uri", "'none'"],
        ])
        self.assertFalse(SECURITY.get("dangerousDisableAssetCspModification"))


if __name__ == "__main__":
    unittest.main()
