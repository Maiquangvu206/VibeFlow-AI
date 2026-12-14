import io
from pathlib import Path
from unittest.mock import patch

from pydantic import SecretStr
import pytest

from vibeflow.control import Command, Control, Request, serve


def test_owner_session_and_recovery(tmp_path: Path) -> None:
    with patch("vibeflow.control.CredentialStore.available", return_value=False):
        admin = Control(tmp_path)
        token = SecretStr(admin.session.issue())

        def run(op: Command) -> dict[str, object]:
            return admin.handle(Request(operation=op, token=token))

        with pytest.raises(PermissionError):
            admin.handle(Request(operation=Command.STOP, token=SecretStr("invalid")))
        assert run(Command.STATUS)["project"] is None
        first = run(Command.INITIALIZE)
        assert first["sandbox"] == "blocked" and first["vault"] is False
        assert run(Command.CHECKPOINT)["checkpoints"] == 1
        run(Command.RESTORE)
        run(Command.BACKUP)
        assert len(list(tmp_path.glob("*.backup/receipt"))) == 1
        assert run(Command.PAUSE)["paused"]
        assert run(Command.STOP)["stopped"]
        assert run(Command.STATUS)["integrity"]
        run(Command.REVOKE)
        with pytest.raises(PermissionError):
            run(Command.STATUS)
        reopened = Control(tmp_path)
        assert reopened.status()["project"] == first["project"]
        assert reopened.gate.stopped()
        assert reopened.scope is not None
        with pytest.raises(PermissionError):
            reopened.gate.resume(reopened.scope, confirmed=False)
        assert reopened.gate.stopped()
        response = reopened.handle(Request(operation=Command.RESUME,
                                            token=SecretStr(reopened.session.issue())))
        assert not response["stopped"] and not response["paused"]
        assert response["running"] == 0
        assert token.get_secret_value().encode() not in admin.db.path.read_bytes()


def test_pipe_does_not_echo_rejected_input(tmp_path: Path) -> None:
    control = Control(tmp_path)
    output = io.StringIO()
    serve(control, io.StringIO("not-a-token stop\n"), output)
    handshake, response = output.getvalue().splitlines()
    assert response == '{"error": "denied"}'
    assert not control.gate.stopped()
    with pytest.raises(PermissionError):
        control.session.require(handshake)
