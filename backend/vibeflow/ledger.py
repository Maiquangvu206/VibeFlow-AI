"""Project-scoped decisions. No prompts, arbitrary labels or request bodies."""
import hashlib
import json
import time
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.engine import Connection

from .policy import Action, Decision, Intent, PermissionEvaluator, PolicyVersioning
from .storage import Scope, Store


def _hash(previous: str, fields: dict[str, object]) -> str:
    raw = previous + json.dumps(fields, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


class Audit:
    def __init__(self, db: Store):
        self.db = db

    @staticmethod
    def _append(c: Connection, scope: Scope, intent: Intent, version: str,
                decision: Decision, result: str, approval: str | None = None,
                error: str | None = None) -> str:
        previous = c.exec_driver_sql(
            "SELECT digest FROM audit WHERE project_id=? ORDER BY seq DESC LIMIT 1",
            (scope.key,),
        ).scalar() or ""
        correlation = str(uuid4())
        fields: dict[str, object] = dict(
            id=correlation, project_id=scope.key, actor=str(intent.actor),
            agent=str(intent.agent) if intent.agent else None, action=intent.action.value,
            policy=version, approval=approval, decision=decision.value, result=result,
            error=error, created=datetime.now(UTC).isoformat(),
        )
        c.exec_driver_sql(
            "INSERT INTO audit(id,project_id,actor,agent,action,policy,approval,decision,"
            "result,error,created,digest) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (*fields.values(), _hash(previous, fields)),
        )
        return correlation

    def verify(self, scope: Scope) -> bool:
        previous = ""
        with self.db.scoped(scope) as c:
            for row in c.exec_driver_sql(
                "SELECT * FROM audit WHERE project_id=? ORDER BY seq", (scope.key,)
            ).mappings():
                values = {k: v for k, v in row.items() if k not in ("seq", "digest")}
                previous = _hash(previous, values)
                if previous != row["digest"]:
                    return False
        return True

    def search(self, scope: Scope, *, action: Action | None = None, after: int = 0,
               limit: int = 50, correlation: UUID | None = None) -> list[dict[str, object]]:
        if not 1 <= limit <= 100 or after < 0:
            raise ValueError("page")
        key = str(correlation) if correlation else None
        with self.db.scoped(scope) as c:
            rows = c.exec_driver_sql(
                "SELECT * FROM audit WHERE project_id=? AND seq>? AND (? IS NULL OR action=?) "
                "AND (? IS NULL OR id=?) ORDER BY seq LIMIT ?",
                (scope.key, after, action, action, key, key, limit),
            ).mappings()
            return [dict(row) for row in rows]


class Approvals:
    def __init__(self, db: Store):
        self.db = db

    def request(self, scope: Scope, intent: Intent, ttl: int = 300) -> UUID:
        if type(ttl) is not int or not 1 <= ttl <= 900:
            raise ValueError("ttl")
        if scope.owner in (intent.actor, intent.agent):
            raise PermissionError("self approval")
        key = uuid4()
        with self.db.scoped(scope) as c:
            version, config = PolicyVersioning.current(c, scope)
            decision = PermissionEvaluator.evaluate(config, intent.action)
            if decision != Decision.REQUIRE_APPROVAL:
                raise PermissionError("not approvable")
            c.exec_driver_sql(
                "INSERT INTO approvals(project_id,id,policy,actor,action,digest,expires) "
                "VALUES (?,?,?,?,?,?,?)",
                (scope.key, str(key), version, str(intent.actor), intent.action.value,
                 intent.digest(scope, version), time.time() + ttl),
            )
            Audit._append(c, scope, intent, version, decision, "pending", str(key))
        return key

    def approve(self, scope: Scope, key: UUID, human: UUID) -> None:
        if human != scope.owner:
            raise PermissionError("owner only")
        with self.db.scoped(scope) as c:
            version, _ = PolicyVersioning.current(c, scope)
            row = c.exec_driver_sql(
                "UPDATE approvals SET approver=? WHERE project_id=? AND id=? AND policy=? "
                "AND actor<>? AND approver IS NULL AND expires>? AND used=0 RETURNING action",
                (str(human), scope.key, str(key), version, str(human), time.time()),
            ).first()
            if not row:
                raise PermissionError("invalid approval")
            Audit._append(c, scope, Intent.from_bytes(human, Action(row[0]), key, b""), version,
                          Decision.REQUIRE_APPROVAL, "approved", str(key))

    @staticmethod
    def consume(c: Connection, scope: Scope, intent: Intent, version: str, key: UUID) -> bool:
        if scope.owner in (intent.actor, intent.agent):
            return False
        return c.exec_driver_sql(
            "UPDATE approvals SET used=1 WHERE project_id=? AND id=? AND policy=? AND digest=? "
            "AND approver=? AND actor<>approver AND expires>? AND used=0 AND actor=? AND action=? "
            "AND EXISTS (SELECT 1 FROM projects JOIN control ON control.id=1 "
            "WHERE projects.id=? AND owner=? AND paused=0 AND stopped=0) "
            "AND policy=(SELECT id FROM policies WHERE project_id=? ORDER BY rowid DESC LIMIT 1)",
            (scope.key, str(key), version, intent.digest(scope, version), str(scope.owner),
             time.time(), str(intent.actor), intent.action.value, scope.key, str(scope.owner), scope.key),
        ).rowcount == 1
