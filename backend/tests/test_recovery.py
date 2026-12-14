from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest

from vibeflow.control import Control
from vibeflow.recovery import backup, recover
from vibeflow.storage import Scope, Store
from vibeflow.workspace import WorkspaceManager, digest


def test_reject_changed_files_during_backup(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    scope = db.create(uuid4())
    ws = WorkspaceManager(db, tmp_path / "storage")
    file = ws.directory(scope) / "fixture"
    file.write_bytes(b"before")
    snapshot = db.backup

    def change(path: Path) -> None:
        snapshot(path)
        file.write_bytes(b"after")

    with patch.object(db, "backup", side_effect=change), pytest.raises(PermissionError):
        backup(ws, scope, tmp_path / "incomplete")
    assert not (tmp_path / "incomplete" / "receipt").exists()


def test_offline_restore(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    scope = db.create(uuid4())
    ws = WorkspaceManager(db, tmp_path / "storage")
    item = db.remember(scope, "fixture")
    file = ws.directory(scope) / "a"
    file.write_bytes(b"before")
    old = ws.checkpoint(scope)
    file.write_bytes(b"after")
    bundle = tmp_path / "bundle"
    receipt = backup(ws, scope, bundle)
    file.write_bytes(b"later")
    target = tmp_path / "restored"
    recover(bundle, target, scope, receipt)
    app = Control(target)
    assert app.scope == scope and app.gate.stopped()
    assert app.db.recall(scope, item) == "fixture"
    assert app.ws.read(scope, "a") == b"after"
    assert (app.ws.restore_copy(scope, old) / "a").read_bytes() == b"before"
    with pytest.raises(FileExistsError):
        recover(bundle, target, scope, receipt)
    with pytest.raises(PermissionError):
        recover(bundle, tmp_path / "wrong", Scope(scope.project, uuid4()), receipt)
    (bundle / str(old) / digest(b"before")).write_bytes(b"changed")
    with pytest.raises(ValueError, match="invalid blob"):
        recover(bundle, tmp_path / "bad", scope, receipt)
    assert not (tmp_path / "bad" / "active").exists()
    (bundle / "state.db").write_bytes(b"changed")
    with pytest.raises(ValueError, match="database checksum"):
        recover(bundle, tmp_path / "invalid", scope, receipt)
    db.create(uuid4())
    with pytest.raises(PermissionError, match="single project"):
        backup(ws, scope, tmp_path / "multiple")
    assert not (tmp_path / "multiple" / "state.db").exists()
