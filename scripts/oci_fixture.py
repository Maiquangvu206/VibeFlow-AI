"""Only run via stdin in a disposable, restricted Linux container."""
from pathlib import Path
import os
import signal
import subprocess
import sys

cgroup = Path("/sys/fs/cgroup")
assert os.getuid() == 1000
assert not Path("/var/run/docker.sock").exists()
assert not Path("/run/secrets").exists()
assert not any(k in os.environ for k in ("API_KEY", "GITHUB_TOKEN", "HOME_SECRET"))
assert os.statvfs("/").f_flag & os.ST_RDONLY
assert {p.name for p in Path("/sys/class/net").iterdir()} == {"lo"}
fields = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines()
              if ":" in line)
assert int(fields["CapEff"], 16) == 0 and int(fields["NoNewPrivs"]) == 1
quota, period = (cgroup / "cpu.max").read_text().split()
assert int(quota) * 2 == int(period)
assert int((cgroup / "memory.max").read_text()) == 128 * 1024**2
assert int((cgroup / "pids.max").read_text()) == 16
disk = os.statvfs("/tmp")
assert 0 < disk.f_blocks * disk.f_frsize <= 8 * 1024**2
print("PASS uid caps read-only network cgroup CPU RAM PID tmpfs")

# A benign parent and grandchild wait at most 10 seconds even on harness failure.
child = subprocess.Popen(
    [sys.executable, "-I", "-c",
     "import subprocess,sys; p=subprocess.Popen([sys.executable,'-I','-c',"
     "'import time; time.sleep(10)']); print(p.pid,flush=True); p.wait()"],
    stdout=subprocess.PIPE, start_new_session=True,
)
try:
    assert child.stdout
    grandchild = int(child.stdout.readline())
    assert os.getpgid(grandchild) == child.pid
    try:
        child.wait(timeout=0.3)
        raise AssertionError("fixture exited before deadline")
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGTERM)
        assert child.wait(timeout=2) == -signal.SIGTERM
        status = Path(f"/proc/{grandchild}/stat")
        if status.exists():
            assert status.read_text().split()[2] == "Z"
        print("PASS timeout and process group shutdown")
finally:
    if child.poll() is None:
        os.killpg(child.pid, signal.SIGKILL)
        child.wait()
