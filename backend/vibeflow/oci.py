"""Opt-in Linux supervisor. Only the reviewed M1 workload is executable."""
import hashlib
from pathlib import Path
import re
import subprocess
from typing import TYPE_CHECKING, Literal
from uuid import UUID

from .policy import Action

if TYPE_CHECKING:
    from .gateway import Job

IMAGE = "python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7"
WORKER = """
import os, signal, subprocess, sys, time
from pathlib import Path
mode, seconds, memory, pids, cpu = sys.argv[1:]
signal.signal(signal.SIGALRM, lambda *_: os._exit(124))
signal.alarm(int(seconds))
cg = Path('/sys/fs/cgroup')
assert os.getuid() == 1000 and os.statvfs('/').f_flag & os.ST_RDONLY
assert {p.name for p in Path('/sys/class/net').iterdir()} == {'lo'}
assert not any(Path(x).exists() for x in ['/var/run/docker.sock','/run/secrets','/repo'])
assert not any(k in os.environ for k in ['GITHUB_TOKEN','API_KEY','HOME_SECRET'])
status = dict(s.split(':',1) for s in Path('/proc/self/status').read_text().splitlines() if ':' in s)
assert int(status['CapEff'],16) == 0 and int(status['NoNewPrivs']) == 1
assert int((cg/'memory.max').read_text()) == int(memory)*1048576
assert int((cg/'pids.max').read_text()) == int(pids)
q, period = map(int,(cg/'cpu.max').read_text().split())
assert q*100 == int(cpu)*period
with open('private','x') as file:
    file.write('fixture')
if mode == 'pressure':
    assert (memory,pids,cpu) == ('128','8','50')
    begin = time.monotonic()
    while time.monotonic()-begin < 1.2:
        pass
    assert int(dict(line.split() for line in (cg/'cpu.stat').read_text().splitlines())['nr_throttled']) > 0
    children = []
    for i in range(8):
        try:
            children.append(subprocess.Popen([sys.executable,'-I','-c','import time; time.sleep(5)']))
        except BlockingIOError:
            break
    assert len(children) == 7
    for child in children:
        child.kill()
        child.wait()
    print('CPU_PID_OK',flush=True)
    data = bytearray(144*1048576)
    raise RuntimeError('memory limit missing')
child = subprocess.Popen([sys.executable,'-I','-c','import time; time.sleep(610)'])
print('READY',flush=True)
child.wait()
"""


def payload(mode: str) -> bytes:
    return (mode + "\n" + WORKER).encode()


class DockerProvider:
    """Trusted Linux supervisor only. No user-controlled command, image or mounts."""
    def _cli(self, *args: str) -> str:
        proc = subprocess.run(
            ["/usr/bin/docker", "--host=unix:///var/run/docker.sock", *args],
            env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent"},
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=10, check=False, text=True,
        )
        if proc.returncode:
            raise RuntimeError("Docker unavailable")
        return proc.stdout.strip()

    def capability(self) -> Literal["blocked", "docker"]:
        if not Path("/var/run/docker.sock").is_socket():
            return "blocked"
        try:
            self._cli("image", "inspect", IMAGE, "--format", "{{.Id}}")
            return "docker" if self._cli("info", "--format", "{{.CgroupVersion}}") == "2" else "blocked"
        except (OSError, RuntimeError, subprocess.SubprocessError):
            return "blocked"

    def start(self, job: "Job") -> None:
        b = job.budget
        mode = next((m for m in ("hold", "pressure")
                     if hashlib.sha256(payload(m)).hexdigest() == job.intent.payload_hash), None)
        if (not mode or job.intent.action != Action.EXECUTE or job.intent.target != job.project
                or job.network or job.privileged or job.host_mounts
                or (mode == "pressure" and (b.ram_mib, b.pids, b.cpu_percent) != (128, 8, 50))):
            raise PermissionError("unsupported workload")
        self._cli("run", "--detach", "--pull=never", "--name", f"vf-{job.lease}",
                  "--label", f"vf.lease={job.lease}", "--network=none", "--read-only",
                  "--user=1000:1000", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                  f"--memory={b.ram_mib}m", f"--memory-swap={b.ram_mib}m",
                  f"--cpus={b.cpu_percent / 100}", f"--pids-limit={b.pids}",
                  "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={b.disk_mib}m", "-w", "/tmp",
                  IMAGE, "python", "-I", "-c", WORKER, mode, str(b.seconds),
                  str(b.ram_mib), str(b.pids), str(b.cpu_percent))

    def container(self, lease: UUID) -> str:
        result = self._cli("ps", "-aq", "--no-trunc", "--filter", f"label=vf.lease={lease}",
                           "--filter", f"name=^/vf-{lease}$")
        if result and not re.fullmatch("[a-f0-9]{64}", result):
            raise RuntimeError("ambiguous worker")
        return result

    def finished(self, lease: UUID) -> bool:
        cid = self.container(lease)
        return not cid or self._cli("inspect", "--format", "{{.State.Running}}", cid) == "false"

    def cancel_tree(self, lease: UUID) -> None:
        cid = self.container(lease)
        if cid:
            self._cli("rm", "--force", cid)
            if self.container(lease):
                raise RuntimeError("worker still present")
