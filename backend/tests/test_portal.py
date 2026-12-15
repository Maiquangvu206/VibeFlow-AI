from pathlib import Path
from uuid import UUID, uuid4
import json
import pytest
from sqlalchemy.exc import IntegrityError
from vibeflow.portal import Portal, Input
from vibeflow.storage import Store
from vibeflow.workspace import WorkspaceManager


def test_m1_upgrade(tmp_path: Path) -> None:
    from sqlalchemy import create_engine
    from vibeflow.migration_001 import upgrade
    path = tmp_path / "legacy.db"
    engine = create_engine("sqlite:///" + path.as_posix())
    with engine.begin() as c:
        upgrade(c)
        c.exec_driver_sql("UPDATE control SET stopped=1")
    engine.dispose()
    db = Store(path)
    scope = db.create(uuid4())
    with db.scoped(scope) as c:
        assert c.exec_driver_sql("SELECT stopped FROM control").scalar_one() == 1
        assert c.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == "002_client_portal"


def test_portal(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    ws = WorkspaceManager(db, tmp_path / "ws")
    scope = db.create(uuid4())
    portal = Portal(ws, scope)
    a, b = [UUID(str(portal.apply(Input(op="create", text=t))["project"])) for t in ("a","b")]
    portal.apply(Input(op="message", project=a, text="private"))
    portal.apply(Input(op="upload", project=a, text="notes.md", data="YWJj"))
    for name in ("../notes.md", "bad.pdf", "bad.docx", "file.exe", ".env.txt", "txt"):
        assert portal.apply(Input(op="upload", project=a, text=name, data="YWJj")) == {"error": "document"}
    assert "private" not in json.dumps(portal.apply(Input(op="read", project=b)))
    with pytest.raises(PermissionError):
        Portal(ws, db.create(uuid4())).apply(Input(op="read", project=a))
    for rev in (0, 1):
        result = portal.apply(Input(op="change" if rev else "proposal", text=f"spec{rev}",
                                    project=a, impact="scope", target=str(rev)))
        events = result["events"]
        assert isinstance(events, list)
        approval = Input(op="approve", project=a, target=events[-1]["hash"])
        with pytest.raises(PermissionError):
            portal.apply(approval.model_copy(update={"project": b}))
        portal.apply(approval)
        with pytest.raises(PermissionError):
            portal.apply(approval)
    with pytest.raises(IntegrityError), db.scoped(scope) as c:
        c.exec_driver_sql("DELETE FROM client_events WHERE project_id=?", (scope.key,))
    reopened = Portal(WorkspaceManager(Store(db.path), ws.root), scope)
    history = reopened.apply(Input(op="read", project=a))["events"]
    assert isinstance(history, list)
    assert [e["text"] for e in history if e["op"] == "approve"] == ["spec0", "spec1"]


def test_upload_rollback_keeps_prior_blob(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    ws = WorkspaceManager(db, tmp_path / "ws")
    scope = db.create(uuid4())
    portal = Portal(ws, scope)
    pid = UUID(str(portal.apply(Input(op="create", text="test"))["project"]))
    upload = Input(op="upload", project=pid, text="a.txt", data="YWJj")
    before = portal.apply(upload)
    folder = ws.directory(scope) / "documents" / str(pid)
    original, = folder.iterdir()
    with db.scoped(scope) as c:
        c.exec_driver_sql("CREATE TRIGGER fail_upload BEFORE INSERT ON client_events "
                          "BEGIN SELECT RAISE(ABORT,'fixture'); END")
    with pytest.raises(IntegrityError):
        portal.apply(upload)
    assert list(folder.iterdir()) == [original]
    assert original.read_bytes() == b"abc"
    assert portal.apply(Input(op="read", project=pid)) == before


def test_webview_persistence_checks(tmp_path: Path) -> None:
    from managed_smoke import verify_portal
    from vibeflow.control import Control
    app = Control(tmp_path / "VibeFlowAI")
    app._initialize()
    assert app.scope
    portal = Portal(app.ws, app.scope)
    pid = UUID(str(portal.apply(Input(op="create", text="Alpha"))["project"]))
    portal.apply(Input(op="message", project=pid, text="alpha-private"))
    portal.apply(Input(op="upload", project=pid, text="alpha.md", data="c2FmZSBmaXh0dXJl"))
    for rev, approve in ((0, True), (1, False), (1, True)):
        events = portal.apply(Input(op="change" if rev else "proposal", project=pid,
                                    target=str(rev), text="test", impact="test"))["events"]
        assert isinstance(events, list)
        portal.apply(Input(op="approve" if approve else "reject", project=pid,
                           target=events[-1]["hash"]))
    portal.apply(Input(op="create", text="Beta"))
    verify_portal(tmp_path)
    portal.apply(Input(op="message", project=pid, text="unexpected"))
    with pytest.raises(RuntimeError, match="unexpected portal history"):
        verify_portal(tmp_path)
