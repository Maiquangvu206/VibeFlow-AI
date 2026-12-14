"""Trusted single-writer control plane. No host executor."""
from dataclasses import dataclass
import shutil
from threading import Thread
import time
from typing import Literal, Protocol, Sequence
from uuid import UUID, uuid4

import psutil
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.engine import Connection

from .ledger import Approvals, Audit
from .oci import DockerProvider
from .policy import Decision, Intent, PermissionEvaluator, PolicyVersioning
from .storage import Scope, Store


class Limits(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    slots: int = Field(default=1, ge=1, le=4)
    seconds: int = Field(default=60, ge=1, le=600)
    cpu_percent: int = Field(default=90, ge=1, le=100)
    ram_mib: int = Field(default=256, ge=32, le=2048)
    disk_mib: int = Field(default=128, ge=1, le=2048)
    pids: int = Field(default=32, ge=1, le=128)


@dataclass(frozen=True)
class Usage:
    cpu_percent: float
    available_mib: int
    free_mib: int
    processes: int
    uptime_seconds: int


class ResourceManager:
    def __init__(self, db: Store):
        self.db = db

    def sample(self) -> Usage:
        return Usage(psutil.cpu_percent(interval=0.05),
                     psutil.virtual_memory().available >> 20,
                     shutil.disk_usage(self.db.path.parent).free >> 20,
                     len(psutil.pids()), int(time.time() - psutil.Process().create_time()))

    @staticmethod
    def limits(c: Connection, scope: Scope) -> Limits:
        raw: str = c.exec_driver_sql("SELECT settings FROM profiles WHERE project_id=?",
                                (scope.key,)).scalar_one()
        return Limits.model_validate_json(raw)

    def configure(self, scope: Scope, limits: Limits) -> None:
        with self.db.scoped(scope) as c:
            c.exec_driver_sql("UPDATE profiles SET settings=? WHERE project_id=?",
                              (limits.model_dump_json(), scope.key))

    def admits(self, limits: Limits, count: int) -> bool:
        usage = self.sample()
        return (count < limits.slots and usage.cpu_percent < limits.cpu_percent
                and usage.available_mib >= limits.ram_mib * (count + 1)
                and usage.free_mib >= limits.disk_mib * (count + 1))


@dataclass(frozen=True)
class Job:
    project: UUID
    lease: UUID
    intent: Intent
    budget: Limits
    network: Literal[False] = False
    privileged: Literal[False] = False
    host_mounts: tuple[()] = ()


class SandboxProvider(Protocol):
    def capability(self) -> Literal["blocked", "simulation", "docker"]: ...
    def start(self, job: Job) -> None: ...
    def cancel_tree(self, lease: UUID) -> None: ...


class BlockedProvider:
    def capability(self) -> Literal["blocked", "simulation"]:
        return "blocked"

    def start(self, job: Job) -> None:
        raise PermissionError("unverified sandbox")

    def cancel_tree(self, lease: UUID) -> None:
        raise PermissionError("no managed process")


class VMProvider(BlockedProvider):
    """Unverified until there is an independently tested VM implementation."""


class SandboxGateway:
    def __init__(self, db: Store, provider: SandboxProvider | None = None, *,
                 admin: UUID | None = None):
        self.db = db
        self._admin = admin
        self.provider = provider or BlockedProvider()
        self.resources = ResourceManager(db)
        self.running: dict[UUID, Scope] = {}

    def stopped(self) -> bool:
        with self.db._transaction() as c:
            return bool(c.exec_driver_sql("SELECT stopped FROM control WHERE id=1").scalar_one())

    def _mode(self) -> str:
        try:
            mode = self.provider.capability()
            if mode == "docker" and isinstance(self.provider, DockerProvider):
                return "docker"
            return "simulation" if mode == "simulation" else "blocked"
        except Exception:
            # Probe diagnostics can contain private paths or provider credentials.
            return "blocked"

    def dispatch(self, scope: Scope, intent: Intent, approval: UUID | None = None) -> str:
        with self.db.lock:
            if not Audit(self.db).verify(scope):
                return "BLOCKED"
            with self.db.scoped(scope) as c:
                version, policy = PolicyVersioning.current(c, scope)
                decision = PermissionEvaluator.evaluate(policy, intent.action)
                limits = self.resources.limits(c, scope)
                active: Sequence[str] = c.exec_driver_sql(
                    "SELECT id FROM leases WHERE project_id=? AND state IN ('running','oci')",
                    (scope.key,),
                ).scalars().all()
                paused: int = c.exec_driver_sql(
                    "SELECT paused OR stopped FROM projects CROSS JOIN control WHERE projects.id=?",
                    (scope.key,),
                ).scalar_one()
                used = None
                reason = None
                if paused:
                    reason = "STOPPED"
                elif any(self.running.get(UUID(key)) != scope for key in active):
                    reason = "BLOCKED"
                elif decision == Decision.DENY:
                    reason = "POLICY"
                elif (mode := self._mode()) == "blocked":
                    reason = "BLOCKED"
                elif not self.resources.admits(limits, len(active)):
                    reason = "LIMIT"
                elif decision == Decision.REQUIRE_APPROVAL:
                    if approval and Approvals.consume(c, scope, intent, version, approval):
                        decision, used = Decision.ALLOW, str(approval)
                    else:
                        reason = "APPROVAL"
                if reason:
                    Audit._append(c, scope, intent, version, decision, "rejected", error=reason)
                    return reason
                job = Job(scope.project, uuid4(), intent, limits)
                deadline = time.monotonic() + limits.seconds
                c.exec_driver_sql(
                    "INSERT INTO leases(project_id,id,policy,state,expires) VALUES (?,?,?,?,?)",
                    (scope.key, str(job.lease), version, "oci" if mode == "docker" else "running",
                     time.time() + limits.seconds),
                )
                Audit._append(c, scope, intent, version, decision, "leased", used)
            self.running[job.lease] = scope
            try:
                self.provider.start(job)
                if mode == "docker":
                    Thread(target=self._watch, args=(scope, job.lease, deadline),
                           daemon=True).start()
            except Exception:
                try:
                    self.cancel(scope, job.lease)
                except Exception:
                    self.emergency_stop()
                with self.db.scoped(scope) as c:
                    Audit._append(c, scope, intent, version, decision, "failed", used, "PROVIDER")
                return "BLOCKED"
            return "STARTED" if mode == "docker" else "SIMULATED"

    def _watch(self, scope: Scope, lease: UUID, deadline: float) -> None:
        while True:
            time.sleep(0.25)
            with self.db.lock:
                if self.running.get(lease) != scope:
                    return
                try:
                    if time.monotonic() >= deadline:
                        self.cancel(scope, lease)
                    elif isinstance(self.provider, DockerProvider) and self.provider.finished(lease):
                        self.cancel(scope, lease)
                    else:
                        self.expire(scope)
                except Exception:
                    try:
                        self.emergency_stop()
                    except Exception:
                        # Keep the persisted stop and retry cleanup while Docker recovers.
                        continue

    def cancel(self, scope: Scope, lease: UUID) -> None:
        with self.db.lock:
            if self.running.get(lease) != scope:
                raise PermissionError("lease scope")
            self.provider.cancel_tree(lease)
            with self.db.scoped(scope) as c:
                c.exec_driver_sql(
                    "UPDATE leases SET state='cancelled' WHERE project_id=? AND id=?",
                    (scope.key, str(lease)),
                )
            del self.running[lease]

    def _cancel_all(self, scope: Scope | None) -> None:
        failures = 0
        for lease, owner in list(self.running.items()):
            if scope is None or owner == scope:
                try:
                    self.cancel(owner, lease)
                except Exception:
                    failures += 1
        if failures:
            raise RuntimeError("cancellation incomplete")

    def pause(self, scope: Scope) -> None:
        with self.db.lock:
            with self.db.scoped(scope) as c:
                c.exec_driver_sql("UPDATE projects SET paused=1 WHERE id=?", (scope.key,))
            self._cancel_all(scope)

    def emergency_stop(self) -> None:
        with self.db.lock:
            with self.db._transaction() as c:
                c.exec_driver_sql("UPDATE control SET stopped=1 WHERE id=1")
            self._cancel_all(None)

    def resume(self, scope: Scope, *, confirmed: bool) -> None:
        """Owner-only admission reset. A stopped lease never becomes runnable."""
        with self.db.lock:
            if confirmed is not True or self.running or scope.owner != self._admin:
                raise PermissionError("confirmation and quiescence required")
            if not Audit(self.db).verify(scope):
                raise PermissionError("audit integrity")
            with self.db.scoped(scope) as c:
                if c.exec_driver_sql(
                    "SELECT 1 FROM leases WHERE project_id=? AND state IN ('running','oci')",
                    (scope.key,),
                ).first():
                    raise PermissionError("recovery required")
                c.exec_driver_sql(
                    "UPDATE approvals SET used=1 WHERE project_id=? AND used=0", (scope.key,)
                )
                c.exec_driver_sql("UPDATE control SET stopped=0 WHERE id=1")
                c.exec_driver_sql("UPDATE projects SET paused=0 WHERE id=?", (scope.key,))

    def recover(self, scope: Scope) -> None:
        # One supervisor per installation. Never replay an abandoned operation.
        with self.db.lock:
            self._cancel_all(scope)
            with self.db.scoped(scope) as c:
                abandoned: Sequence[str] = c.exec_driver_sql(
                    "SELECT id FROM leases WHERE project_id=? AND state='oci'", (scope.key,)
                ).scalars().all()
                for lease in abandoned:
                    if not isinstance(self.provider, DockerProvider):
                        raise RuntimeError("Docker supervisor required for recovery")
                    self.provider.cancel_tree(UUID(lease))
                c.exec_driver_sql(
                    "UPDATE leases SET state='interrupted' WHERE project_id=? "
                    "AND state IN ('running','oci')",
                    (scope.key,),
                )

    def expire(self, scope: Scope) -> None:
        with self.db.lock:
            with self.db.scoped(scope) as c:
                keys: Sequence[str] = c.exec_driver_sql(
                    "SELECT id FROM leases WHERE project_id=? "
                    "AND state IN ('running','oci') AND expires<=?",
                    (scope.key, time.time()),
                ).scalars().all()
            for key in keys:
                self.cancel(scope, UUID(key))
