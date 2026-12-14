from pathlib import Path
import time
from unittest.mock import patch
from uuid import uuid4

import pytest

from vibeflow.gateway import Limits, SandboxGateway, Usage
from vibeflow.oci import DockerProvider, payload
from vibeflow.policy import Action, Intent, PolicyManager, PolicyValidator, Rule
from vibeflow.storage import Store


def test_scheduler_and_recovery_guard(tmp_path: Path) -> None:
    db = Store(tmp_path / "state")
    scope = db.create(uuid4())
    PolicyManager(db).publish(scope, PolicyValidator(company={Action.EXECUTE: Rule.FLEXIBLE}))
    provider = DockerProvider()
    gate = SandboxGateway(db, provider)
    gate.resources.configure(scope, Limits(seconds=1))
    intent = Intent.from_bytes(uuid4(), Action.EXECUTE, scope.project, payload("hold"))
    with (patch.object(provider, "capability", return_value="docker"),
          patch.object(provider, "_cli", return_value="") as cli,
          patch.object(provider, "finished", return_value=False),
          patch.object(gate.resources, "sample", return_value=Usage(0, 4096, 4096, 1, 0))):
        bad = Intent.from_bytes(uuid4(), Action.EXECUTE, scope.project, b"unknown")
        assert gate.dispatch(scope, bad) == "BLOCKED"
        assert all(call.args[0] != "run" for call in cli.call_args_list)
        assert gate.dispatch(scope, intent) == "STARTED"
        args = cli.call_args.args
        assert "--network=none" in args and "--read-only" in args
        assert "--cap-drop=ALL" in args and "--privileged" not in args
        assert "-v" not in args and "--mount" not in args
        restarted = SandboxGateway(db, provider, admin=scope.owner)
        assert restarted.dispatch(scope, intent) == "BLOCKED"
        with pytest.raises(PermissionError, match="recovery required"):
            restarted.resume(scope, confirmed=True)
        with pytest.raises(RuntimeError, match="supervisor required"):
            SandboxGateway(db).recover(scope)
        for _ in range(50):
            if not gate.running:
                break
            time.sleep(0.1)
        assert not gate.running
