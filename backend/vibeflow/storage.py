from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from threading import RLock
from uuid import UUID, uuid4

from sqlalchemy import create_engine
from sqlalchemy.engine import Connection, URL
from sqlalchemy.pool import NullPool

from .migration_001 import TABLES, definition, revision, upgrade
from . import migration_002


@dataclass(frozen=True)
class Scope:
    project: UUID
    owner: UUID

    @property
    def key(self) -> str:
        return str(self.project)


def validate(path: Path) -> None:
    if not path.is_file() or path.is_symlink() or path.stat().st_nlink != 1:
        raise ValueError("invalid database")
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        schema = dict(db.execute(
            "SELECT name,sql FROM sqlite_master WHERE type IN ('table','view','trigger')"
        ))
        versions = db.execute("SELECT version_num FROM alembic_version").fetchall() if "alembic_version" in schema else []
        extra = migration_002.schema if versions == [(migration_002.revision,)] else {}
        if set(schema) != {*TABLES, *extra, "alembic_version", "sqlite_sequence"}:
            raise ValueError("foreign database")
        if any(schema[key] != definition(key) for key in TABLES):
            raise ValueError("schema mismatch")
        if any(schema[k] != v for k, v in extra.items()) or (not extra and versions != [(revision,)]):
            raise ValueError("unsupported revision")
        if db.execute("SELECT stopped FROM control WHERE id=1").fetchone() not in ((0,), (1,)):
            raise ValueError("invalid control state")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute(
            "PRAGMA foreign_key_check"
        ).fetchone():
            raise ValueError("integrity")
    finally:
        db.close()


def snapshot(source: Path, target: Path) -> None:
    validate(source)
    target.touch(mode=0o600, exist_ok=False)
    src = sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(target)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    validate(target)


class Store:
    """One trusted control plane per private application directory."""

    def __init__(self, path: Path):
        path = path.absolute()
        self.path = path
        self.lock = RLock()
        fresh = not path.exists()
        if fresh:
            path.touch(mode=0o600, exist_ok=False)
        else:
            validate(path)
        self._identity = path.stat()
        self._engine = create_engine(
            URL.create("sqlite", database=str(path)), poolclass=NullPool,
            hide_parameters=True, connect_args={"timeout": 5},
        )
        with self._engine.connect() as c:
            c.exec_driver_sql("PRAGMA journal_mode=WAL")
        with self._transaction() as c:
            if fresh:
                upgrade(c)
            migration_002.migrate(c)

    @contextmanager
    def _transaction(self) -> Iterator[Connection]:
        with self.lock:
            current = self.path.lstat()
            if (self.path.is_symlink() or current.st_nlink != 1
                    or current.st_ino != self._identity.st_ino
                    or current.st_dev != self._identity.st_dev):
                raise PermissionError("database replaced")
            with self._engine.connect() as c:
                c.exec_driver_sql("PRAGMA trusted_schema=OFF")
                c.exec_driver_sql("PRAGMA foreign_keys=ON")
                c.exec_driver_sql("BEGIN IMMEDIATE")
                try:
                    yield c
                    c.commit()
                except BaseException:
                    c.rollback()
                    raise

    @contextmanager
    def scoped(self, scope: Scope) -> Iterator[Connection]:
        with self._transaction() as c:
            if not c.exec_driver_sql("SELECT 1 FROM projects WHERE id=? AND owner=?",
                                     (scope.key, str(scope.owner))).scalar():
                raise PermissionError("scope")
            yield c

    def create(self, owner: UUID) -> Scope:
        scope = Scope(uuid4(), owner)
        with self._transaction() as c:
            c.exec_driver_sql("INSERT INTO projects(id,owner) VALUES (?,?)", (scope.key, str(owner)))
            c.exec_driver_sql("INSERT INTO workspaces(id,project_id) VALUES (?,?)",
                              (str(uuid4()), scope.key))
            c.exec_driver_sql("INSERT INTO profiles(project_id,settings) VALUES (?,?)",
                              (scope.key, "{}"))
        return scope

    def workspace(self, scope: Scope) -> UUID:
        with self.scoped(scope) as c:
            return UUID(c.exec_driver_sql("SELECT id FROM workspaces WHERE project_id=?",
                                         (scope.key,)).scalar_one())

    def remember(self, scope: Scope, content: str) -> UUID:
        item = uuid4()
        with self.scoped(scope) as c:
            c.exec_driver_sql("INSERT INTO memory(project_id,id,content) VALUES (?,?,?)",
                              (scope.key, str(item), content))
        return item

    def recall(self, scope: Scope, item: UUID) -> str:
        with self.scoped(scope) as c:
            value = c.exec_driver_sql("SELECT content FROM memory WHERE project_id=? AND id=?",
                                       (scope.key, str(item))).scalar()
            if value is None:
                raise PermissionError("scope")
            return str(value)

    def backup(self, target: Path) -> None:
        with self.lock:
            snapshot(self.path, target)
