"""Trusted application storage. No user-selected roots or executable content."""
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import stat
from uuid import UUID, uuid4

from .storage import Scope, Store

MAX_BYTES = 16 * 1024 * 1024


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked(root: Path, name: str) -> Path:
    parts = name.split("/")
    if not name or "\\" in name or ":" in name or PureWindowsPath(name).anchor:
        raise PermissionError("relative path required")
    current = root
    for part in parts:
        if part in ("", ".", "..") or part.endswith((" ", ".")) or part.lower().startswith(".env"):
            raise PermissionError("invalid component")
        if part.upper().split(".")[0] in {"CON", "PRN", "AUX", "NUL", *(
            f"{p}{n}" for p in ("COM", "LPT") for n in range(1, 10)
        )}:
            raise PermissionError("reserved")
        current /= part
        info = current.lstat()
        if (stat.S_ISLNK(info.st_mode) or current.is_junction()
                or getattr(info, "st_file_attributes", 0) & 1024
                or info.st_dev != root.stat().st_dev):
            raise PermissionError("redirect")
    if not current.resolve(strict=True).is_relative_to(root):
        raise PermissionError("escape")
    return current


def read_regular(root: Path, name: str) -> bytes:
    path = checked(root, name)
    expected = path.lstat()
    if not stat.S_ISREG(expected.st_mode) or expected.st_nlink != 1:
        raise PermissionError("not a private regular file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as f:
        actual = os.fstat(f.fileno())
        if not os.path.samestat(expected, actual) or actual.st_nlink != 1:
            raise PermissionError("file replaced")
        data = f.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("checkpoint limit")
        return data


class WorkspaceManager:
    def __init__(self, db: Store, root: Path):
        root.mkdir(mode=0o700, exist_ok=True)
        if root.is_symlink() or root.is_junction():
            raise PermissionError("invalid root")
        self._root = root.resolve(strict=True)
        self._identity = self._root.stat()
        self.db = db

    @property
    def root(self) -> Path:
        if (self._root.is_symlink() or self._root.is_junction()
                or not os.path.samestat(self._root.stat(), self._identity)):
            raise PermissionError("workspace root replaced")
        return self._root

    def directory(self, scope: Scope) -> Path:
        name = str(self.db.workspace(scope))
        (self.root / name).mkdir(mode=0o700, exist_ok=True)
        return checked(self.root, name)

    def read(self, scope: Scope, name: str) -> bytes:
        return read_regular(self.directory(scope), name)

    def checkpoint(self, scope: Scope) -> UUID:
        with self.db.lock:
            source = self.directory(scope)
            cid = uuid4()
            archive = self.root / str(cid)
            archive.mkdir(mode=0o700)
            entries: dict[str, str] = {}
            size = 0
            def fail(exc: OSError) -> None:
                raise exc
            for folder, dirs, files in source.walk(on_error=fail):
                for entry in dirs + files:
                    name = (folder / entry).relative_to(source).as_posix()
                    checked(source, name)
                    if entry in dirs:
                        continue
                    data = read_regular(source, name)
                    size += len(data)
                    if size > MAX_BYTES or len(entries) >= 1000:
                        raise ValueError("checkpoint limit")
                    entries[name] = digest(data)
                    blob = archive / entries[name]
                    if not blob.exists():
                        with blob.open("xb") as output:
                            output.write(data)
            manifest = json.dumps(entries, sort_keys=True)
            with self.db.scoped(scope) as c:
                c.exec_driver_sql(
                    "INSERT INTO checkpoints(project_id,id,manifest,digest) VALUES (?,?,?,?)",
                    (scope.key, str(cid), manifest, digest(manifest.encode())),
                )
            return cid

    def restore_copy(self, scope: Scope, cid: UUID) -> Path:
        with self.db.scoped(scope) as c:
            row = c.exec_driver_sql(
                "SELECT manifest,digest FROM checkpoints WHERE project_id=? AND id=?",
                (scope.key, str(cid)),
            ).first()
        if not row or digest(row[0].encode()) != row[1]:
            raise PermissionError("invalid checkpoint")
        archive = checked(self.root, str(cid))
        target = self.root / str(uuid4())
        target.mkdir(mode=0o700)
        for name, checksum in json.loads(row[0]).items():
            if len(checksum) != 64 or any(c not in "0123456789abcdef" for c in checksum):
                raise ValueError("invalid checksum")
            data = read_regular(archive, checksum)
            if digest(data) != checksum:
                raise ValueError("corrupt blob")
            # Revalidate even if the manifest was modified outside the application.
            for part in name.split("/"):
                if not part or part in (".", "..") or any(x in part for x in ":\\"):
                    raise PermissionError("invalid manifest")
            dest = target / name
            if not dest.resolve().is_relative_to(target):
                raise PermissionError("escape")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as output:
                output.write(data)
        return target
