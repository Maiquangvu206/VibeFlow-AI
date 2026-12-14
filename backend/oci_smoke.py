"""Run on a disposable Linux Docker runner, never on a developer workstation."""
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from uuid import UUID, uuid4

from vibeflow.gateway import Limits, SandboxGateway
from vibeflow.oci import DockerProvider, payload
from vibeflow.policy import Action, Intent, PolicyManager, PolicyValidator, Rule
from vibeflow.storage import Scope, Store


class Evidence(DockerProvider):
    pressure_ok = False

    def finished(self, lease: UUID) -> bool:
        if not super().finished(lease):
            return False
        cid = self.container(lease)
        if cid:
            state = self._cli("inspect", "--format", "{{.State.OOMKilled}} {{.State.ExitCode}}", cid)
            self.pressure_ok = state == "true 137" and self._cli("logs", cid) == "CPU_PID_OK"
        return True


def launch(gate: SandboxGateway, scope: Scope, mode: str, seconds: int) -> UUID:
    gate.resources.configure(scope, Limits(seconds=seconds, cpu_percent=50, ram_mib=128,
                                           disk_mib=8, pids=8))
    intent = Intent.from_bytes(uuid4(), Action.EXECUTE, scope.project, payload(mode))
    for _ in range(20):
        result = gate.dispatch(scope, intent)
        if result != "LIMIT":
            assert result == "STARTED", result
            return next(iter(gate.running))
        time.sleep(0.25)
    raise RuntimeError("insufficient resources")


def ready(provider: DockerProvider, lease: UUID) -> None:
    cid = provider.container(lease)
    assert cid
    for _ in range(30):
        if provider._cli("logs", cid) == "READY":
            assert len(provider._cli("top", cid).splitlines()) >= 3
            return
        time.sleep(0.1)
    raise RuntimeError("worker not ready")


def wait_removed(gate: SandboxGateway, provider: DockerProvider, lease: UUID) -> None:
    for _ in range(150):
        if lease not in gate.running:
            assert not provider.container(lease) and not gate.stopped()
            return
        time.sleep(0.1)
    raise RuntimeError("lease not reclaimed")


def smoke(path: Path) -> None:
    db = Store(path)
    scope = db.create(uuid4())
    PolicyManager(db).publish(scope, PolicyValidator(company={Action.EXECUTE: Rule.FLEXIBLE}))
    provider = Evidence()
    assert provider.capability() == "docker"
    gate = SandboxGateway(db, provider, admin=scope.owner)
    try:
        lease = launch(gate, scope, "pressure", 12)
        wait_removed(gate, provider, lease)
        assert provider.pressure_ok
        print("PASS throttling, PID ceiling and OOM")
        lease = launch(gate, scope, "hold", 5)
        ready(provider, lease)
        wait_removed(gate, provider, lease)
        print("PASS isolated worker, child and expiration")
        lease = launch(gate, scope, "hold", 30)
        ready(provider, lease)
        gate.emergency_stop()
        assert gate.stopped() and not provider.container(lease)
        gate.resume(scope, confirmed=True)
        print("PASS emergency stop")
        result = subprocess.run([sys.executable, __file__, str(path), scope.key, str(scope.owner)],
                                check=True, text=True, capture_output=True, timeout=45)
        lease = UUID(result.stdout.strip())
        ready(provider, lease)
        gate.recover(scope)
        assert not provider.container(lease)
        with db.scoped(scope) as c:
            assert c.exec_driver_sql("SELECT state FROM leases WHERE project_id=? AND id=?",
                                     (scope.key, str(lease))).scalar_one() == "interrupted"
        print("PASS recovery after supervisor exit")
    finally:
        gate.emergency_stop()
        gate.recover(scope)


if __name__ == "__main__":
    if len(sys.argv) == 4:
        parent = SandboxGateway(Store(Path(sys.argv[1])), DockerProvider())
        print(launch(parent, Scope(UUID(sys.argv[2]), UUID(sys.argv[3])), "hold", 60))
    else:
        with tempfile.TemporaryDirectory() as folder:
            smoke(Path(folder) / "state.db")
