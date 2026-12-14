"""Private, size-rotated Block 22 event journal. No fallback destination."""

import json
import os
import re
import stat
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from uuid import UUID

CAP = 5 * 1024 * 1024
_NAMES = ("events.jsonl", "events.jsonl.1", "events.jsonl.2", "events.jsonl.3")
_WRITER = Lock()
ACTIONS = ("analysis", "evaluation", "local", "global")
ERRORS = (
    "input",
    "limit",
    "busy",
    "stale",
    "blocked",
    "integrity",
    "compatibility",
    "computation",
    "labels",
    "unsupported",
    "audit",
)


class AuditError(RuntimeError):
    """The event could not be recorded privately."""


@dataclass(frozen=True, slots=True, repr=False)
class Event:
    action: str
    attempt: UUID
    run: UUID
    outcome: str
    error: str | None = None
    digest: str | None = None
    version: UUID | None = None


def _require(ok):
    if not ok:
        raise AuditError("audit")


def _uuid(value):
    _require(type(value) is UUID and value.version == 4)
    return value.hex


def _encode(event: Event) -> bytes:
    _require(type(event) is Event)
    _require(type(event.action) is str and event.action in ACTIONS)
    _require(type(event.outcome) is str and event.outcome in ("start", "ok", "failed"))
    if event.outcome == "failed":
        _require(type(event.error) is str and event.error in ERRORS)
    else:
        _require(event.error is None)
    if event.digest is None:
        _require(event.version is None and event.run == event.attempt)
    else:
        _require(
            type(event.digest) is str and re.fullmatch("[0-9a-f]{64}", event.digest)
        )
    if event.outcome == "ok":
        _require(event.version is not None and event.digest is not None)
    record = dict(
        schema=1,
        utc=datetime.now(UTC).isoformat(timespec="milliseconds"),
        action=event.action,
        attempt=_uuid(event.attempt),
        run=_uuid(event.run),
        outcome=event.outcome,
        error=event.error,
        digest=event.digest,
        version=None if event.version is None else _uuid(event.version),
    )
    data = json.dumps(record, separators=(",", ":")).encode("ascii") + b"\n"
    _require(len(data) <= 512)
    return data


def _private(info, directory=False):
    _require(info.st_uid == os.geteuid())
    if directory:
        _require(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700)
    else:
        _require(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600)
        _require(info.st_nlink == 1 and info.st_size <= CAP)


def _local(fd, *, temporary):
    # Reject unknown storage and remote mounts, including redirected home directories.
    with open(f"/proc/self/fdinfo/{fd}", encoding="ascii") as info:
        mount = next(line.split()[1] for line in info if line.startswith("mnt_id:"))
    with open("/proc/self/mountinfo", "rb") as mounts:
        row = next(line for line in mounts if line.startswith(mount.encode() + b" "))
    allowed = {b"ext4", b"xfs", b"btrfs"}
    if temporary:
        allowed.update((b"tmpfs", b"overlay"))
    _require(row.split(b" - ", 1)[1].split()[0] in allowed)


def _directory(test_root):
    import pwd

    uid = os.geteuid()
    _require(uid != 0 and uid == os.getuid())
    home = Path(pwd.getpwuid(uid).pw_dir) if test_root is None else test_root
    _require(home.is_absolute() and ".." not in home.parts and home != Path("/"))
    checkout = Path(__file__).resolve().parents[3]
    root = home / ".sentinelids" / "audit"
    _require(not root.is_relative_to(checkout) and not checkout.is_relative_to(root))
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open("/", flags)
    try:
        for part in home.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
            info = os.fstat(fd)
            if test_root is None:
                _require(info.st_uid in (0, uid) and not info.st_mode & 0o022)
        _require(info.st_uid == uid and not info.st_mode & 0o022)
        _local(fd, temporary=test_root is not None)
        for part in (".sentinelids", "audit"):
            try:
                os.mkdir(part, 0o700, dir_fd=fd)
            except FileExistsError:
                pass
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
            _private(os.fstat(fd), directory=True)
            _local(fd, temporary=test_root is not None)
        return fd
    except BaseException:
        os.close(fd)
        raise


def _append(folder, data):
    import fcntl

    fcntl.flock(folder, fcntl.LOCK_EX | fcntl.LOCK_NB)
    present = {}
    with os.scandir(folder) as files:
        for entry in files:
            _require(entry.name in _NAMES)
            info = entry.stat(follow_symlinks=False)
            _private(info)
            present[entry.name] = info
    current = _NAMES[0]
    if current in present and present[current].st_size + len(data) > CAP:
        for i in (2, 1, 0):
            if _NAMES[i] in present:
                os.replace(
                    _NAMES[i], _NAMES[i + 1], src_dir_fd=folder, dst_dir_fd=folder
                )
        del present[current]
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_APPEND
    if current not in present:
        flags |= os.O_CREAT | os.O_EXCL
    fd = os.open(current, flags, 0o600, dir_fd=folder)
    try:
        info = os.fstat(fd)
        _private(info)
        if current in present:
            _require(os.path.samestat(info, present[current]))
        _require(info.st_size + len(data) <= CAP)
        if info.st_size:
            _require(os.pread(fd, 1, info.st_size - 1) == b"\n")
        _require(os.write(fd, data) == len(data))
        os.fsync(fd)
        os.fsync(folder)
    finally:
        os.close(fd)


class Journal:
    """Internal test injection accepts an isolated home only. No UI/config override."""

    def __init__(self, *, _test_root: Path | None = None):
        self._test_root = _test_root

    def __call__(self, event: Event) -> None:
        try:
            data = _encode(event)
            _require(sys.platform == "linux")
            with _WRITER:
                folder = _directory(self._test_root)
                try:
                    _append(folder, data)
                finally:
                    os.close(folder)
            return
        except Exception:
            pass
        raise AuditError("audit")
