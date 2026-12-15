"""Read-only runtime probes with one synthetic record and no trusted fixture."""

import errno
import io
import os
import socket
import sys
import tempfile
from http.client import HTTPConnection
from pathlib import Path

from guard import check, restrict, status
from serve import HOST, PORT, identity, interface, transport_policy


def health():
    conn = HTTPConnection(HOST, PORT, timeout=3)
    try:
        conn.request("GET", "/_stcore/health")
        response = conn.getresponse()
        check(response.status == 200 and response.read(128).strip() == b"ok", "health")
    finally:
        conn.close()


def synthetic(container=False):
    import shap

    from sentinelids.app import artifacts, session, ui
    from sentinelids.core import contracts, validation
    from sentinelids.core.integrity import Rejected

    check(shap.__version__ == "0.54.1" and ui.st.__version__ == "1.68.0", "imports")
    check(
        not any(k.startswith("sentinelids.research") for k in sys.modules), "research"
    )
    columns = contracts.PREDICTOR_COLUMNS
    values = {"proto": "tcp", "service": "-", "state": "FIN"}
    raw = (
        ",".join(columns) + "\n" + ",".join(values.get(k, "0") for k in columns) + "\n"
    ).encode()
    check(tuple(validation.admit_csv(raw).row_keys) == (0,), "synthetic admission")
    for key in contracts.SUPPORTED_MODEL_FAMILIES:
        try:
            artifacts.load_approved(None, key)
        except Rejected as error:
            check(str(error) == "release-disabled", "release error")
        else:
            raise RuntimeError("release unexpectedly available")
    if container:

        class Upload(io.BytesIO):
            size = len(raw)
            file_id = "synthetic"

        s = session.Coordinator()
        s.select(session.Selection(Upload.file_id, "rf"))
        outcome = s.request(s.ticket, "analysis", upload=Upload(raw))
        check(outcome == "audit" and s.state.snapshot is None, "audit gate")
    print(
        "B33_SYNTHETIC 42 predictors, release denied",
        "audit denied" if container else "imports",
    )


def environment():
    import pwd
    import resource

    identity()
    check(
        pwd.getpwuid(os.getuid()).pw_dir == "/nonexistent"
        and not Path("/nonexistent").exists(),
        "audit home",
    )
    check(not Path("/var/run/docker.sock").exists(), "daemon mount")
    check(resource.getrlimit(resource.RLIMIT_CORE) == (0, 0), "core limit")
    mounts = [
        line.split() for line in Path("/proc/self/mountinfo").read_text().splitlines()
    ]
    (tmp,) = [r for r in mounts if r[4] == "/tmp"]
    check(
        tmp[tmp.index("-") + 1] == "tmpfs"
        and {"rw", "nosuid", "nodev", "noexec"} <= set(tmp[5].split(",")),
        "tmpfs options",
    )
    fs = os.statvfs("/tmp")
    check(0 < fs.f_blocks * fs.f_frsize <= 64 * 1024**2, "tmpfs size")
    with tempfile.TemporaryFile(dir="/tmp") as f:
        f.write(b"synthetic")
    for d in (
        "/",
        "/opt/ui",
        "/opt/ui/.streamlit",
        "/opt/ui/src/sentinelids/app",
        "/runtime",
        "/etc",
    ):
        try:
            with tempfile.TemporaryFile(dir=d):
                raise RuntimeError("unexpectedly writable")
        except OSError as e:
            check(e.errno in {errno.EROFS, errno.EACCES}, "write probe")
    for f in Path("/opt/ui").rglob("*"):
        check(
            not f.is_symlink() and f.stat().st_uid == 0 and not os.access(f, os.W_OK),
            "image permissions",
        )
    cg = Path("/sys/fs/cgroup")

    def field(name):
        return (cg / name).read_text().strip()

    quota, period = map(int, field("cpu.max").split())
    check(
        quota == 2 * period
        and field("memory.max") == "2147483648"
        and field("pids.max") == "128"
        and field("memory.swap.max") == "0",
        "cgroup v2",
    )
    sockets = set()
    for suffix in ("tcp", "tcp6"):
        for row in Path("/proc/net", suffix).read_text().splitlines()[1:]:
            cols = row.split()
            if cols[3] == "0A":
                host, port = cols[1].split(":")
                check(suffix == "tcp", "IPv6 listener")
                addr = socket.inet_ntoa(bytes.fromhex(host)[::-1])
                # Docker's embedded DNS has its own loopback listener.
                if addr != "127.0.0.11":
                    sockets.add((addr, int(port, 16)))
    check(sockets == {(HOST, PORT), (interface(), PORT)}, "listeners")
    (child,) = Path("/proc/1/task/1/children").read_text().split()
    for pid, extra in [("1", 1), (child, 2)]:
        s = status(pid)
        check(
            s["NoNewPrivs"] == "1"
            and int(s["CapEff"], 16) == 0
            and int(s["Seccomp_filters"]) >= int(status()["Seccomp_filters"]) + extra,
            "process filters",
        )
    print("B33_OS uid=gid=10001 read-only caps=0 NNP tmpfs cgroup2 listeners filters")
    # Probe in a fresh exec with the same two filters. The live app also
    # self-tests its own denial before importing Streamlit.
    transport_policy()
    restrict(application=True)
    synthetic(container=True)


if __name__ == "__main__":
    {"health": health, "imports": synthetic, "runtime": environment}[sys.argv[1]]()
