from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4
import sqlite3

import pytest
from sqlalchemy.exc import IntegrityError

from vibeflow.storage import Scope, Store, snapshot, validate


def test_migration_isolation_and_backup(tmp_path: Path) -> None:
    db = Store(tmp_path / "state.db")
    a, b = db.create(uuid4()), db.create(uuid4())
    assert db.workspace(a) != db.workspace(b)
    item = db.remember(a, "private")
    for wrong in (b, Scope(a.project, b.owner)):
        with pytest.raises(PermissionError):
            db.recall(wrong, item)
    with pytest.raises(IntegrityError), db.scoped(a) as c:
        c.exec_driver_sql("DELETE FROM memory WHERE project_id=?", (a.key,))
        c.exec_driver_sql("INSERT INTO profiles(project_id,settings) VALUES ('missing','{}')")
    assert db.recall(a, item) == "private"
    with ThreadPoolExecutor(3) as pool:
        ids = list(pool.map(lambda i: db.remember(a, str(i)), range(6)))
    backup = tmp_path / "backup.db"
    db.backup(backup)
    restored = tmp_path / "restored.db"
    snapshot(backup, restored)
    assert Store(restored).recall(a, ids[-1]) == "5"
    with pytest.raises(FileExistsError):
        snapshot(backup, db.path)
    validate(db.path)


def test_reject_unrelated_files(tmp_path: Path) -> None:
    path = tmp_path / "data"
    path.write_bytes(b"preserve")
    with pytest.raises(sqlite3.DatabaseError):
        Store(path)
    assert path.read_bytes() == b"preserve"
    with pytest.raises(FileExistsError):
        Store(tmp_path / "other").backup(path.with_name("other"))


def test_restore_rejects_schema_drift(tmp_path: Path) -> None:
    store = Store(tmp_path / "db")
    altered = tmp_path / "snapshot"
    store.backup(altered)
    db = sqlite3.connect(altered)
    try:
        db.execute("ALTER TABLE profiles ADD COLUMN unexpected TEXT")
        db.commit()
    finally:
        db.close()
    with pytest.raises(ValueError, match="schema"):
        snapshot(altered, tmp_path / "copy")
    assert not (tmp_path / "copy").exists()
