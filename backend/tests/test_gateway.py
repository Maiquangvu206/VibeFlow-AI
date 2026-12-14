from pathlib import Path
from typing import Literal
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest

from vibeflow.gateway import Job, Limits, SandboxGateway, Usage, VMProvider
from vibeflow.ledger import Approvals, Audit
from vibeflow.policy import Action, Intent, PolicyManager, PolicyValidator, Rule
from vibeflow.storage import Store


class Fake:
    def __init__(self) -> None:
        self.active: dict[UUID, Job] = {}

    def capability(self) -> Literal["simulation"]:
        return "simulation"

    def start(self, job: Job) -> None:
        assert not (job.privileged or job.network or job.host_mounts)
        self.active[job.lease] = job

    def cancel_tree(self, lease: UUID) -> None:
        del self.active[lease]


def test_global_resume_requires_installation_owner_and_invalidates_grants(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    a, b = db.create(uuid4()), db.create(uuid4())
    gate = SandboxGateway(db, Fake(), admin=a.owner)
    intent = Intent.from_bytes(uuid4(), Action.PUSH, uuid4(), b"fixture")
    version = PolicyManager(db).publish(a, PolicyValidator(company={Action.PUSH: Rule.PREFERRED}))
    approvals = Approvals(db)
    key = approvals.request(a, intent)
    approvals.approve(a, key, a.owner)
    gate.emergency_stop()
    with pytest.raises(PermissionError):
        gate.resume(b, confirmed=True)
    assert gate.stopped()
    gate.resume(a, confirmed=True)
    with db.scoped(a) as c:
        assert not approvals.consume(c, a, intent, str(version), key)


def test_blocked_and_stop(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    a, b = db.create(uuid4()), db.create(uuid4())
    cmd = Intent.from_bytes(uuid4(), Action.EXECUTE, uuid4(), b"abc")
    for scope in (a, b):
        PolicyManager(db).publish(scope, PolicyValidator(company={cmd.action: Rule.FLEXIBLE}))
    for gateway in (SandboxGateway(db), SandboxGateway(db, VMProvider())):
        assert gateway.dispatch(a, cmd) == "BLOCKED"
    fake = Fake()
    gate = SandboxGateway(db, fake)
    with patch.object(gate.resources, "sample", return_value=Usage(0, 4096, 4096, 5, 0)):
        assert gate.dispatch(a, cmd) == "SIMULATED"
        with pytest.raises(PermissionError):
            gate.cancel(b, next(iter(fake.active)))
        assert gate.dispatch(a, cmd) == "LIMIT"
        assert gate.dispatch(b, cmd) == "SIMULATED"
        gate.pause(a)
        assert gate.dispatch(a, cmd) == "STOPPED"
        assert len(fake.active) == 1
        gate.emergency_stop()
        assert not fake.active
        restarted = SandboxGateway(Store(db.path), fake)
        assert restarted.stopped() and restarted.dispatch(b, cmd) == "STOPPED"
        assert Audit(db).verify(a)


def test_probe_and_cancellation_failure(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    scope = db.create(uuid4())
    fake = Fake()
    gate = SandboxGateway(db, fake, admin=scope.owner)
    cmd = Intent.from_bytes(uuid4(), Action.EXECUTE, uuid4(), b"fixture")
    PolicyManager(db).publish(scope, PolicyValidator(company={cmd.action: Rule.FLEXIBLE}))
    with patch.object(fake, "capability", side_effect=OSError("private-diagnostic")):
        assert gate.dispatch(scope, cmd) == "BLOCKED"
        assert not fake.active
        assert "private-diagnostic" not in str(Audit(db).search(scope))
    with patch.object(gate.resources, "sample", return_value=Usage(0, 4096, 4096, 5, 0)):
        assert gate.dispatch(scope, cmd) == "SIMULATED"
    with patch.object(fake, "cancel_tree", side_effect=OSError("fixture")):
        with pytest.raises(RuntimeError, match="cancellation incomplete"):
            gate.emergency_stop()
    assert gate.stopped() and gate.dispatch(scope, cmd) == "STOPPED"
    with pytest.raises(PermissionError):
        gate.resume(scope, confirmed=True)
    gate.emergency_stop()
    assert not fake.active and gate.stopped()


def test_audit_corruption_blocks_resume_and_dispatch(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    scope = db.create(uuid4())
    gate = SandboxGateway(db, Fake(), admin=scope.owner)
    cmd = Intent.from_bytes(uuid4(), Action.EXECUTE, uuid4(), b"fixture")
    PolicyManager(db).publish(scope, PolicyValidator(company={cmd.action: Rule.FLEXIBLE}))
    gate.pause(scope)
    assert gate.dispatch(scope, cmd) == "STOPPED"
    with db.scoped(scope) as c:
        c.exec_driver_sql("UPDATE audit SET result='changed' WHERE project_id=?", (scope.key,))
    gate.emergency_stop()
    with pytest.raises(PermissionError, match="audit integrity"):
        gate.resume(scope, confirmed=True)
    assert gate.stopped() and gate.dispatch(scope, cmd) == "BLOCKED"


def test_limits_expiry_and_crash(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    a = db.create(uuid4())
    fake = Fake()
    gate = SandboxGateway(db, fake)
    gate.resources.configure(a, Limits(seconds=1))
    cmd = Intent.from_bytes(uuid4(), Action.INSTALL, uuid4(), b"a")
    config = PolicyValidator(company={cmd.action: Rule.FLEXIBLE})
    PolicyManager(db).publish(a, config)
    approvals = Approvals(db)
    with patch.object(gate.resources, "sample", return_value=Usage(98, 0, 0, 4, 0)):
        assert gate.dispatch(a, cmd) == "LIMIT"
    with patch.object(gate.resources, "sample", return_value=Usage(0, 4096, 4096, 4, 0)):
        key = approvals.request(a, cmd)
        approvals.approve(a, key, a.owner)
        with patch("time.time", return_value=9999999999):
            assert gate.dispatch(a, cmd, key) == "APPROVAL"
        PolicyManager(db).publish(a, config)
        assert gate.dispatch(a, cmd, key) == "APPROVAL"
        for crash in (False, True):
            key = approvals.request(a, cmd)
            approvals.approve(a, key, a.owner)
            assert gate.dispatch(a, cmd, key) == "SIMULATED"
            if crash:
                fresh = SandboxGateway(Store(db.path))
                fresh.recover(a)
                with db.scoped(a) as c:
                    assert c.exec_driver_sql(
                        "SELECT state FROM leases WHERE project_id=? ORDER BY rowid DESC LIMIT 1",
                        (a.key,),
                    ).scalar_one() == "interrupted"
            else:
                with patch("time.time", return_value=9999999999):
                    gate.expire(a)
                assert not fake.active
