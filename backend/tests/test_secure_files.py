import importlib
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from vibeflow import secure_files as files


def redirect(link: Path, destination: Path) -> None:
    if os.name == "nt":
        getattr(importlib.import_module("_winapi"), "CreateJunction")(str(destination), str(link))
    else:
        link.symlink_to(destination, target_is_directory=True)


def test_changed_parent_after_validation(tmp_path: Path) -> None:
    root = tmp_path / "workspace"
    inner = root / "folder"
    inner.mkdir(parents=True)
    (inner / "file").write_bytes(b"project")
    other = tmp_path / "other"
    other.mkdir()
    (other / "file").write_bytes(b"outside")
    validate = files.checked

    def change(base: Path, name: str) -> Path:
        path = validate(base, name)
        inner.rename(root / "old")
        redirect(inner, other)
        return path

    with patch.object(files, "checked", side_effect=change), pytest.raises(PermissionError):
        files.read_regular(root, "folder/file")
    with pytest.raises(PermissionError):
        files.create_regular(root, "folder/output", b"test")
    assert not (other / "output").exists()


def test_exclusive_and_private_paths(tmp_path: Path) -> None:
    for name in ("a/../x", "a/.env.test", "a/.npmrc", "a/key.pem", "aux .txt",
                 "COM¹.txt", "bad\x00", "id_ed25519", "X:/test", "..", "x/./y"):
        with pytest.raises(PermissionError):
            files.create_regular(tmp_path, name, b"fixture")
    files.create_regular(tmp_path, "nested/file", b"test")
    assert files.read_regular(tmp_path, "nested/file") == b"test"
    with pytest.raises(FileExistsError):
        files.create_regular(tmp_path, "nested/file", b"replace")
