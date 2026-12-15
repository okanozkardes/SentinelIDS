"""Cross-check the full Windows baseline and both exact Linux dependency sets."""

import importlib.metadata as md
import platform
import re
import sys
from pathlib import Path


def require(value, label):
    if not value:
        raise RuntimeError(label)


def name(s):
    return re.sub(r"[-_.]+", "-", s.lower())


def pins(path):
    lines = Path(path).read_text(encoding="ascii").splitlines()
    hashed = str(path).endswith(".lock")
    out = {}
    for line in lines:
        if hashed and re.fullmatch(r"# [\w.+-]+\.whl", line):
            continue
        suffix = r" --hash=sha256:[0-9a-f]{64}" if hashed else ""
        m = re.fullmatch(r"([\w.-]+)==([0-9]+(?:\.[0-9]+)+)" + suffix, line)
        require(m and name(m[1]) not in out, "invalid or duplicate pin")
        out[name(m[1])] = m[2]
    return out


def verify(mode):
    require(
        sys.version_info[:3] == (3, 12, 16)
        and platform.machine() == "x86_64"
        and sys.platform == "linux",
        "Linux amd64 3.12.16 required",
    )
    wanted = pins("runtime.lock")
    require(len(wanted) == 48, "runtime count")
    if mode in {"input", "full"}:
        extra = pins("verification.lock")
        require(
            len(extra) == 25
            and len(wanted | extra) == 73
            and (wanted | extra) == pins("requirements.txt"),
            "73-pin mismatch",
        )
        wanted.update(extra)
    else:
        require(mode == "runtime", "mode")
    if mode != "input":
        rows = [(name(d.metadata["Name"]), d.version) for d in md.distributions()]
        require(
            len(rows) == len(dict(rows)) and dict(rows) == wanted | {"pip": "25.0.1"},
            "distribution inventory mismatch",
        )
    print("B33_PINS", mode, len(wanted), platform.python_version(), platform.machine())


if __name__ == "__main__":
    verify(sys.argv[1])
