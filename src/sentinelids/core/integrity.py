"""Bounded canonical records and local snapshots. Roots must have stable parents."""

import hashlib
import json
import math
import os
import re
import stat
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

MODEL_LIMIT = 256 << 20
JSON_LIMIT = 1 << 20


class Rejected(ValueError):
    """Only constant public categories cross a boundary."""


def require(ok, category="compatibility"):
    if not ok:
        raise Rejected(category)


@contextmanager
def guard(category):
    try:
        yield
    except Rejected:
        raise
    except Warning:
        raise Rejected("warning") from None
    except Exception:
        raise Rejected(category) from None


def digest(data):
    return hashlib.sha256(data).hexdigest()


def token(value, length=64):
    require(
        type(value) is str
        and len(value) == length
        and re.fullmatch("[0-9a-f]+", value),
        "identifier",
    )
    return value


def _shape(x, depth=0):
    require(depth <= 8, "limit")
    if type(x) is dict:
        require(
            len(x) <= 64
            and all(type(k) is str and 0 < len(k) <= 80 and k.isprintable() for k in x),
            "format",
        )
        for value in x.values():
            _shape(value, depth + 1)
    elif type(x) is list:
        require(len(x) <= 1024, "limit")
        for value in x:
            _shape(value, depth + 1)
    elif type(x) is str:
        require(len(x) <= 256 and x.isprintable(), "format")
    elif type(x) is int:
        require(abs(x) < 2**63, "limit")
    elif type(x) is float:
        require(math.isfinite(x), "format")
    else:
        require(x is None or type(x) is bool, "format")


def canonical(record):
    with guard("format"):
        require(type(record) is dict, "format")
        _shape(record)
        raw = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
            ensure_ascii=False,
        ).encode("utf-8")
        require(0 < len(raw) <= JSON_LIMIT, "limit")
        return raw


def parse(raw):
    # Exact re-encoding rejects duplicate keys, alternate spellings and whitespace.
    with guard("format"):
        require(type(raw) is bytes and 0 < len(raw) <= JSON_LIMIT, "limit")
        record = json.loads(raw.decode("utf-8"))
        require(canonical(record) == raw, "format")
        return record


def _ordinary(info, directory=False):
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(
        kind(info.st_mode)
        and not (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        )
        and (directory or info.st_nlink == 1),
        "path",
    )


def directory(path: Path):
    with guard("path"):
        require(
            path.is_absolute()
            and ".." not in path.parts
            and not path.drive.startswith("\\\\"),
            "path",
        )
        for p in (*reversed(path.parents), path):
            _ordinary(p.lstat(), True)
        return path


def child(parent, name, *, create=False, exclusive=False):
    """Only canonical internal components, including on case-insensitive hosts."""
    with guard("path"):
        directory(parent)
        require(
            type(name) is str
            and re.fullmatch("[A-Za-z0-9_-]{1,80}", name)
            and not re.fullmatch("(?i)con|prn|aux|nul|com[0-9]|lpt[0-9]", name),
            "path",
        )
        path = parent / name
        if create:
            path.mkdir(mode=0o700, exist_ok=not exclusive)
        with os.scandir(parent) as entries:
            require(any(p.name == name for p in entries), "path")
        return directory(path)


def inventory(folder, expected):
    with guard("inventory"):
        names = set(expected)
        with os.scandir(directory(folder)) as items:
            for entry in items:
                require(entry.name in names, "inventory")
                names.remove(entry.name)
        require(not names, "inventory")


def snapshot(path, limit, *, size=None, sha=None, readonly=False):
    """Read a single local regular file. Never give a pathname to joblib."""
    with guard("integrity"):
        directory(path.parent)
        info = path.lstat()
        _ordinary(info)
        require(
            0 < info.st_size <= limit
            and (size is None or (type(size) is int and info.st_size == size)),
            "size",
        )
        if readonly:
            require(not info.st_mode & 0o222, "permissions")
        flags = (
            os.O_RDONLY
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0)
        )
        with os.fdopen(os.open(path, flags), "rb") as stream:
            for stage in ("before", "after"):
                current = os.fstat(stream.fileno())
                _ordinary(current)
                require(
                    os.path.samestat(info, current)
                    and current.st_size == info.st_size
                    and current.st_mtime_ns == info.st_mtime_ns,
                    "integrity",
                )
                if stage == "before":
                    raw = stream.read(info.st_size + 1)
        require(
            len(raw) == info.st_size and (sha is None or digest(raw) == token(sha)),
            "integrity",
        )
        return raw


def write_new(path, data):
    """Exclusive writes under a private writer-owned directory, with readback."""
    with guard("write"):
        directory(path.parent)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags, 0o600), "wb") as stream:
            require(stream.write(data) == len(data), "write")
            stream.flush()
            os.fsync(stream.fileno())
        snapshot(path, len(data), size=len(data), sha=digest(data))


def complete(folder, sha):
    """The last operation links closed, verified marker bytes without replacement."""
    tmp = folder / ("pending-" + uuid4().hex)
    marker = folder / "COMPLETE"
    with guard("write"):
        write_new(tmp, (token(sha) + "\n").encode("ascii"))
        try:
            os.link(tmp, marker)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
        try:
            tmp.unlink()
        except BaseException:
            marker.unlink(missing_ok=True)
            raise
