"""Produce a deterministic in-memory BuildKit context using only reviewed files."""

import hashlib
import io
import json
import stat
import tarfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
RECIPE = (
    "Dockerfile",
    "runtime.lock",
    "verification.lock",
    "pins.py",
    "serve.py",
    "guard.py",
    "smoke.py",
    "trim.py",
)
SOURCES = {"requirements.txt", ".streamlit/config.toml", "src/sentinelids/__init__.py"}
for package, stems in {
    "app": "__init__ alerts artifacts audit dashboard session ui",
    "core": "__init__ bundles contracts explanations integrity metrics preprocessing scoring validation",
}.items():
    SOURCES.update(f"src/sentinelids/{package}/{stem}.py" for stem in stems.split())


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def plain(path):
    st = path.lstat()
    require(
        not stat.S_ISLNK(st.st_mode)
        and not (getattr(st, "st_file_attributes", 0) & 0x400),
        "linked path",
    )
    return st


def read(root, rel):
    require(
        not PurePosixPath(rel).is_absolute()
        and ".." not in rel
        and ":" not in rel
        and "\\" not in rel
        and "//" not in rel,
        "unsafe path",
    )
    cur = root
    plain(cur)
    for part in PurePosixPath(rel).parts:
        cur = cur / part
        st = plain(cur)
    require(
        stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= 16 * 1024**2,
        "unsafe file " + rel,
    )
    return cur.read_bytes()


def canonical(data):
    return data.replace(b"\r\n", b"\n")


def collect(root=ROOT):
    reviewed = json.loads(read(root, "docker/inputs.json"))
    require(set(reviewed) == SOURCES, "review inventory")
    out = {}
    for rel, expected in reviewed.items():
        raw = canonical(read(root, rel))
        require(sha(raw) == expected, "source drift " + rel)
        out[rel] = raw
    for rel in RECIPE:
        out[rel] = canonical(read(root, "docker/" + rel))
    # Only the generated ignore file travels. No repo directory ever reaches Docker.
    out[".dockerignore"] = (
        "**\n" + "".join("!" + p + "\n" for p in sorted(out))
    ).encode()
    return out


def archive(files):
    require(
        set(files) == SOURCES | set(RECIPE) | {".dockerignore"}, "context inventory"
    )
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for rel, content in sorted(files.items()):
            info = tarfile.TarInfo(rel)
            info.size = len(content)
            info.mode = 0o444
            info.mtime = 0
            tar.addfile(info, io.BytesIO(content))
    return stream.getvalue()


def expected_app(files):
    return {
        "opt/ui/" + p: sha(content)
        for p, content in files.items()
        if p
        not in {
            ".dockerignore",
            "Dockerfile",
            "verification.lock",
            "requirements.txt",
            "trim.py",
        }
    }


if __name__ == "__main__":
    data = collect()
    print("B33_CONTEXT", len(data), sha(archive(data)))
