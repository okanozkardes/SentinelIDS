"""Offline preflight and inventory checks used before and after installation."""

import hashlib
import importlib.metadata as md
import json
import platform
import re
import sys
import tomllib
from pathlib import Path

import policy

ROOT = policy.ROOT
DIGESTS = {
    "requirements.txt": "610f23615f216568571cfccb14202f679cbb814625c8e83c199781049f423402",
    "pyproject.toml": "39461a40e98e61ccae9bb0de297e6c60241806b0834416f2a9871dccbbb26b65",
    "docker/runtime.lock": "295d3f3064f8019f0a71c2d8d3bf463e994df70eb93e9addc17ede3bd40257a7",
    "docker/verification.lock": "f19b62cfc40159e370d3231273e41b01e3dda5230adecc2a6d491138956fddcb",
    "docker/compose.yaml": "e7de294d5b39bbe5c340dea8e8d25a8bb42606aaea5d4981304acfd1a23facf4",
    "docker/base.json": "e1e0d0feed813a6fd23f0a47c2c6b36fbc57347550558c17643aa856657b53b3",
    "ci/bootstrap.lock": "d3c3efd36b9f80db857a6446756f918b9b6207888fa30ad5b86ddd795788a0aa",
    "ci/build.lock": "83bc8993442b0b11bfd4ecfe040ad7e073183876fd2c95126eab1901db46ddfa",
    "ci/windows.lock": "af8dafdce9d534319aaaaa7369aaaabdcc6e8713e7aa594daddcf0310f5c5153",
    "ci/audit.lock": "d7bfc68541145877f4d54c75250aa0e08ddc94acba6b4bc6b4b681a990c92fae",
    "ci/windows.ps1": "eade797c98f15ec61529f7a720efbca2020402e16d30452b240e37a2f0e839c3",
    "ci/collection.json": "c0c9efb0060ef1989e879d11acebc2732f64414d7f256c90be768a1ad22acf61",
    "docs/block28_proposal.json": "804717799a85478d76d24c7e6ef6a98cd13221174d95c01a2a0e5cb4b014a0a6",
    "docs/block30_statistics_summary.json": "1ccd39a8bd5d1ecf4fa9853d1c9a05346a7e31a48549d65a7ad742e72aa845a5",
    "docs/block31_chart_data.json": "d3131f25ea51a5445b9f7fa597adae152eebb225a7398f98d27e710c3dcdc8cb",
}
CONTEXT = "9153fe8abd0404ccdde795d14fc0e4640812c500e64e2e653a4c982b6a3fe70a"
LINUX = ["docker/runtime.lock", "docker/verification.lock"]
PIP = {"pip": "26.3.1"}


def need(condition, label):
    if not condition:
        raise ValueError(label)


def runtime():
    print(
        platform.system(),
        platform.release(),
        platform.machine(),
        sys.version,
        flush=True,
    )
    need(
        sys.implementation.name == "cpython"
        and sys.version_info[:3] == (3, 12, 16)
        and platform.python_version() == policy.VERSION
        and sys.version_info.releaselevel == "final"
        and sys.platform in ("win32", "linux")
        and sys.maxsize == 2**63 - 1
        and platform.machine().lower() in ("amd64", "x86_64"),
        "CPython 3.12.16 x64 required",
    )


def name(s):
    need(
        isinstance(s, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", s),
        "invalid name",
    )
    return re.sub(r"[-_.]+", "-", s).lower()


def unique(rows):
    out = {}
    for key, v in rows:
        key = name(key)
        need(
            key not in out and isinstance(v, str) and v,
            "duplicate or empty distribution",
        )
        out[key] = v
    return out


def parse(lines, hashed=False):
    def rows():
        for line in lines:
            if hashed and re.fullmatch(r"# [A-Za-z0-9._+-]+\.whl", line):
                continue
            suffix = r" --hash=sha256:[0-9a-f]{64}" if hashed else ""
            match = re.fullmatch(
                r"([A-Za-z0-9._-]+)==([0-9]+(?:\.[0-9]+)+)" + suffix, line
            )
            need(match, "invalid pin")
            yield match.groups()

    return unique(rows())


def lock(*paths):
    return parse(
        [
            line
            for path in paths
            for line in (ROOT / path).read_text("ascii").splitlines()
        ],
        True,
    )


def preflight():
    runtime()
    policy.check()
    need((ROOT / ".python-version").read_text("ascii") == "3.12.16\n", "version file")
    for path, digest in DIGESTS.items():
        file = ROOT / path
        need(
            file.is_file() and not file.is_symlink() and file.stat().st_nlink == 1,
            "file type " + path,
        )
        raw = file.read_bytes().replace(b"\r\n", b"\n")
        need(hashlib.sha256(raw).hexdigest() == digest, "digest " + path)
    expected = parse((ROOT / "requirements.txt").read_text("ascii").splitlines())
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
    direct = parse(project["dependencies"] + project["optional-dependencies"]["dev"])
    need(
        len(expected) == 73
        and direct.items() <= expected.items()
        and lock(*LINUX) == expected == lock("ci/windows.lock"),
        "pin mismatch",
    )
    scanner = lock("ci/audit.lock")
    need(
        len(scanner) == 28
        and scanner.items() <= expected.items()
        and scanner["pip-audit"] == "2.10.1"
        and lock("ci/bootstrap.lock") == PIP
        and lock("ci/build.lock") == {"setuptools": "84.2.1"},
        "tool mismatch",
    )
    print(
        "PASS workflow, frozen evidence digests and 73 pins",
        DIGESTS["requirements.txt"],
        flush=True,
    )
    return expected


def installed(expected):
    need(sys.prefix != sys.base_prefix, "venv required")
    prefix = Path(sys.prefix).resolve()
    need(
        "include-system-site-packages = false"
        in (prefix / "pyvenv.cfg").read_text("utf8").lower().splitlines(),
        "system site enabled",
    )
    rows = []
    for dist in md.distributions():
        need(
            Path(dist.locate_file("")).resolve().is_relative_to(prefix),
            "foreign distribution",
        )
        rows.append((dist.metadata["Name"], dist.version))
    actual = unique(rows)
    need(actual == expected | PIP, "missing, extra or wrong installed distribution")
    print("PASS installed", json.dumps(actual, sort_keys=True), flush=True)


def docker():
    # Import the existing pure context builder only. Never run the Desktop verifier.
    sys.path.insert(0, str(ROOT / "docker"))
    try:
        import context
    finally:
        sys.path.pop(0)
    need(
        Path(context.__file__).resolve() == ROOT / "docker/context.py", "wrong builder"
    )
    data = context.collect()
    need(
        len(data) == 28 and context.sha(context.archive(data)) == CONTEXT,
        "Docker context drift",
    )
    print("PASS Block 33 static context 28", CONTEXT, flush=True)
