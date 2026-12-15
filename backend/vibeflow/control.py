"""Owner control over inherited pipes. No privileged HTTP endpoints."""
from dataclasses import asdict
from enum import StrEnum
import json
import os
from pathlib import Path
import sys
from typing import TextIO
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, SecretStr

from .gateway import SandboxGateway
from .identity import CredentialStore, Session
from .ledger import Audit
from .policy import (
    Action, Decision, Intent, PermissionEvaluator, PolicyManager, PolicyValidator,
    PolicyVersioning,
)
from .recovery import backup
from .portal import Input, Portal
from .pm import Manager, PMInput
from .secure_files import create_regular, read_regular
from .storage import Scope, Store
from .workspace import WorkspaceManager


class Command(StrEnum):
    STATUS = "status"
    INITIALIZE = "initialize"
    BACKUP = "backup"
    CHECKPOINT = "checkpoint"
    RESTORE = "restore"
    PAUSE = "pause"
    RESUME = "resume"
    STOP = "stop"
    REVOKE = "revoke"


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: Command
    token: SecretStr


def data_root() -> Path:
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ["LOCALAPPDATA"])
    elif sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = Path(os.getenv("XDG_DATA_HOME", home / ".local" / "share"))
    if not base.is_absolute():
        raise PermissionError("invalid data directory")
    return base / "VibeFlowAI"


class Control:
    def __init__(self, root: Path):
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.is_symlink() or root.is_junction():
            raise PermissionError("redirect")
        self.root = root.resolve()
        self.session = Session()
        self.db = Store(self.root / "state.db")
        self.ws = WorkspaceManager(self.db, self.root / "storage")
        self.gate = SandboxGateway(self.db)
        self.vault = CredentialStore(self.db)
        self.pointer = self.root / "active"
        self.scope: Scope | None = None
        self.pm: Manager | None = None
        if self.pointer.exists():
            if self.pointer.is_symlink():
                raise PermissionError("redirect")
            project, owner = read_regular(self.root, "active").decode("ascii").splitlines()
            self.scope = Scope(UUID(project), UUID(owner))
            self.gate = SandboxGateway(self.db, admin=self.scope.owner)
            self.gate.recover(self.scope)

    def _initialize(self) -> None:
        if self.scope is not None:
            raise PermissionError("already initialized")
        scope = self.db.create(uuid4())
        PolicyManager(self.db).publish(scope, PolicyValidator())
        self.ws.directory(scope)
        create_regular(self.root, "active", f"{scope.key}\n{scope.owner}".encode("ascii"))
        self.scope = scope
        self.gate = SandboxGateway(self.db, admin=scope.owner)

    def handle(self, request: Request) -> dict[str, object]:
        self.session.require(request.token.get_secret_value())
        op = request.operation
        if self.pm and op in (Command.STOP, Command.PAUSE, Command.REVOKE):
            self.pm.stop()
        if op == Command.REVOKE:
            self.session.revoke()
            return {"revoked": True}
        if op == Command.INITIALIZE:
            self._initialize()
        if op == Command.STOP:
            self.gate.emergency_stop()
        scope = self.scope
        if scope is None and op not in (Command.STATUS, Command.STOP):
            raise PermissionError("no project")
        if scope:
            if op == Command.PAUSE:
                self.gate.pause(scope)
            elif op == Command.RESUME:
                self.gate.resume(scope, confirmed=True)
            elif op == Command.BACKUP:
                backup(self.ws, scope, self.root / f"{uuid4()}.backup")
            elif op == Command.CHECKPOINT:
                self.ws.checkpoint(scope)
            elif op == Command.RESTORE:
                with self.db.scoped(scope) as c:
                    cid: str = c.exec_driver_sql(
                        "SELECT id FROM checkpoints WHERE project_id=? ORDER BY rowid DESC LIMIT 1",
                        (scope.key,),
                    ).scalar_one()
                self.ws.restore_copy(scope, UUID(cid))
            if op != Command.STATUS:
                with self.db.scoped(scope) as c:
                    version, _ = PolicyVersioning.current(c, scope)
                    event = Intent.from_bytes(scope.owner, Action.ADMIN, scope.project, op.value.encode())
                    Audit._append(c, scope, event, version, Decision.ALLOW, op.value)
        return self.status()

    def status(self) -> dict[str, object]:
        scope = self.scope
        state: dict[str, object] = {
            "project": scope.key if scope else None,
            "sandbox": self.gate.provider.capability(),
            "stopped": self.gate.stopped(),
            "vault": self.vault.available(),
            "usage": asdict(self.gate.resources.sample()),
        }
        if scope is None:
            return state
        self.gate.expire(scope)
        with self.db.scoped(scope) as c:
            version, config = PolicyVersioning.current(c, scope)
            state["limits"] = self.gate.resources.limits(c, scope).model_dump()
            state["policy"] = version
            state["permissions"] = {
                a.value: PermissionEvaluator.evaluate(config, a).value
                for a in Action if a != Action.ADMIN
            }
            state["paused"] = bool(c.exec_driver_sql(
                "SELECT paused FROM projects WHERE id=?", (scope.key,),
            ).scalar_one())
            state["pending"] = [dict(r) for r in c.exec_driver_sql(
                "SELECT id,action,actor,expires FROM approvals WHERE project_id=? "
                "AND policy=? AND used=0 AND approver IS NULL AND expires>unixepoch() LIMIT 50",
                (scope.key, version),
            ).mappings()]
            state["running"] = int(c.exec_driver_sql(
                "SELECT COUNT(*) FROM leases WHERE project_id=? AND state IN ('running','oci')",
                (scope.key,),
            ).scalar_one())
            state["checkpoints"] = int(c.exec_driver_sql(
                "SELECT COUNT(*) FROM checkpoints WHERE project_id=?", (scope.key,),
            ).scalar_one())
            state["events"] = [dict(r) for r in c.exec_driver_sql(
                "SELECT id,action,result,error,created FROM audit WHERE project_id=? "
                "ORDER BY seq DESC LIMIT 50", (scope.key,),
            ).mappings()]
        state["integrity"] = Audit(self.db).verify(scope)
        return state


def serve(control: Control, source: TextIO, sink: TextIO) -> None:
    # First line goes only to the native parent's anonymous pipe.
    try:
        print(control.session.issue(), file=sink, flush=True)
        while line := source.readline(1500101):
            if len(line) > 1500100 or not line.endswith("\n"):
                break
            try:
                token, operation = line.strip().split(" ", 1)
                if operation.startswith("portal "):
                    control.session.require(token)
                    if not control.scope:
                        raise PermissionError("initialize first")
                    portal = Portal(control.ws, control.scope)
                    if operation.startswith("portal pm "):
                        if control.pm is None:
                            control.pm = Manager(portal)
                        reply = control.pm.handle(PMInput.model_validate_json(operation[10:]))
                    else:
                        reply = portal.apply(Input.model_validate_json(operation[7:]))
                else:
                    request = Request(token=SecretStr(token), operation=Command(operation))
                    reply = control.handle(request)
            except Exception:
                reply = {"error": "denied"}
            print(json.dumps(reply), file=sink, flush=True)
    finally:
        if control.pm:
            control.pm.stop()
        control.session.revoke()
