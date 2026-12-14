"""Trusted application storage. No user-selected roots or executable content."""
import hashlib
import json
import os
from pathlib import Path
from uuid import UUID, uuid4

from .storage import Scope, Store

from .secure_files import MAX_BYTES, checked, create_regular, read_regular


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
                        create_regular(archive, entries[name], data)
            manifest = json.dumps(entries, sort_keys=True)
            with self.db.scoped(scope) as c:
                c.exec_driver_sql(
                    "INSERT INTO checkpoints(project_id,id,manifest,digest) VALUES (?,?,?,?)",
                    (scope.key, str(cid), manifest, digest(manifest.encode())),
                )
            return cid

    def verify_live(self, scope: Scope, expected: dict[str, str]) -> None:
        source = self.directory(scope)

        def fail(exc: OSError) -> None:
            raise exc

        seen = set()
        for folder, dirs, files in source.walk(on_error=fail):
            for entry in dirs + files:
                name = (folder / entry).relative_to(source).as_posix()
                checked(source, name)
                if entry in files:
                    if name not in expected or digest(read_regular(source, name)) != expected[name]:
                        raise PermissionError("workspace changed during backup")
                    seen.add(name)
        if seen != expected.keys():
            raise PermissionError("workspace changed during backup")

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
            create_regular(target, name, data)
        return target
