import os
from pathlib import Path
from uuid import uuid4

import pytest

from vibeflow.storage import Store
from vibeflow.workspace import WorkspaceManager


def test_paths_and_checkpoint(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    a, b = db.create(uuid4()), db.create(uuid4())
    ws = WorkspaceManager(db, tmp_path / "data")
    root = ws.directory(a)
    (root / "file").write_bytes(b"first")
    cid = ws.checkpoint(a)
    (root / "file").write_bytes(b"second")
    assert (ws.restore_copy(a, cid) / "file").read_bytes() == b"first"
    assert ws.read(a, "file") == b"second"
    with pytest.raises(PermissionError):
        ws.restore_copy(b, cid)
    for path in ("../file", "/etc", "C:/file", "file:ads", r"..\file", ".env", "CON"):
        with pytest.raises(PermissionError):
            ws.read(a, path)
    next((ws.root / str(cid)).iterdir()).write_bytes(b"modified")
    with pytest.raises(ValueError):
        ws.restore_copy(a, cid)
    (root / "hard").hardlink_to(root / "file")
    with pytest.raises(PermissionError):
        ws.read(a, "hard")
    other = ws.directory(b)
    if os.name == "nt":
        import importlib
        _winapi = importlib.import_module("_winapi")
        getattr(_winapi, "CreateJunction")(str(other), str(root / "link"))
    else:
        (root / "link").symlink_to(other, target_is_directory=True)
    with pytest.raises(PermissionError):
        ws.read(a, "link/file")


def test_replaced_storage_root(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    scope = db.create(uuid4())
    root = tmp_path / "data"
    ws = WorkspaceManager(db, root)
    root.rename(tmp_path / "old")
    root.mkdir()
    with pytest.raises(PermissionError):
        ws.directory(scope)
    assert not list(root.iterdir())
