from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest

from vibeflow.ledger import Approvals, Audit
from vibeflow.policy import (
    Action, Decision, Intent, PermissionEvaluator, PolicyManager, PolicyResolver,
    PolicyValidator, Rule,
)
from vibeflow.storage import Store


def test_policy_layers() -> None:
    cfg = PolicyValidator(company={a: Rule.FLEXIBLE for a in Action},
                          user={Action.WRITE: Rule.REQUIRED},
                          project={Action.WRITE: Rule.FORBIDDEN},
                          agent={Action.NETWORK: Rule.PREFERRED},
                          task={Action.SECRET: Rule.REQUIRED})
    assert PolicyResolver.resolve(cfg, Action.WRITE).conflict
    for name in ("other", "secret", "write"):
        assert PermissionEvaluator.evaluate(cfg, name) == Decision.DENY
    assert PermissionEvaluator.evaluate(cfg, "network") == Decision.REQUIRE_APPROVAL
    assert PermissionEvaluator.evaluate(cfg, "read") == Decision.ALLOW
    assert PermissionEvaluator.evaluate(PolicyValidator(), "read") == Decision.DENY


def test_approval_and_audit(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    a, b = db.create(uuid4()), db.create(uuid4())
    cfg = PolicyValidator(company={Action.PUSH: Rule.PREFERRED})
    version = str(PolicyManager(db).publish(a, cfg))
    PolicyManager(db).publish(b, cfg)
    intent = Intent.from_bytes(uuid4(), Action.PUSH, uuid4(), b"private")
    approvals = Approvals(db)
    key = approvals.request(a, intent)
    for scope, actor in [(a, intent.actor), (b, b.owner)]:
        with pytest.raises(PermissionError):
            approvals.approve(scope, key, actor)
    approvals.approve(a, key, a.owner)
    with db.scoped(a) as c:
        assert not approvals.consume(c, a, replace(intent, target=uuid4()), version, key)
        assert approvals.consume(c, a, intent, version, key)
        assert not approvals.consume(c, a, intent, version, key)
    audit = Audit(db)
    assert audit.verify(a) and not audit.search(b)
    assert "private" not in str(audit.search(a))
    assert len(audit.search(a, action=Action.PUSH, limit=1)) == 1
    with db.scoped(a) as c:
        c.exec_driver_sql("UPDATE audit SET result='changed' WHERE project_id=?", (a.key,))
    assert not audit.verify(a)


def test_cannot_reuse_old_policy_or_approve_own_agent(tmp_path: Path) -> None:
    db = Store(tmp_path / "db")
    scope = db.create(uuid4())
    config = PolicyValidator(company={Action.INSTALL: Rule.PREFERRED})
    version = str(PolicyManager(db).publish(scope, config))
    approvals = Approvals(db)
    intent = Intent.from_bytes(uuid4(), Action.INSTALL, uuid4(), b"fixture")
    with pytest.raises(ValueError, match="SHA-256"):
        replace(intent, payload_hash="plaintext")
    for own in (replace(intent, actor=scope.owner), replace(intent, agent=scope.owner)):
        with pytest.raises(PermissionError):
            approvals.request(scope, own)
    key = approvals.request(scope, intent)
    approvals.approve(scope, key, scope.owner)
    PolicyManager(db).publish(scope, PolicyValidator())
    with db.scoped(scope) as c:
        assert not approvals.consume(c, scope, intent, version, key)
