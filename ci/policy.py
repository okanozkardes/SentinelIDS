"""Closed workflow model. Render exactly one unambiguous subset of YAML."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
SETUP = "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0"
VERSION = "3.12.16"


def job(windows=False, audit=False):
    steps = [
        {"uses": CHECKOUT, "with": {"persist-credentials": False, "fetch-depth": 1}}
    ]
    if windows:
        steps.append(
            {
                "name": "Verify Windows CPython 3.12.16 archive and run full checks",
                "shell": "pwsh",
                "run": "./ci/windows.ps1",
            }
        )
    else:
        steps.append(
            {
                "uses": SETUP,
                "with": {
                    "python-version": VERSION,
                    "architecture": "x64",
                    "check-latest": False,
                },
            }
        )
        steps.append(
            {
                "name": "Audit all 73 pins against PyPI"
                if audit
                else "Verify, lint, build and test",
                "shell": "bash",
                "run": "python -I -B -X utf8 ci/run.py "
                + ("audit" if audit else "verify"),
            }
        )
    return {
        "runs-on": "windows-2025" if windows else "ubuntu-24.04",
        "timeout-minutes": 12 if audit else 30,
        "steps": steps,
    }


def workflow():
    return {
        "name": "SentinelIDS CI",
        "on": {
            "push": {"branches": ["main"]},
            "pull_request": {"branches": ["main"]},
            "workflow_dispatch": {},
        },
        "permissions": {"contents": "read"},
        "concurrency": {
            "group": "sentinelids-ci-${{ github.event_name }}-${{ github.ref }}",
            "cancel-in-progress": True,
        },
        "jobs": {
            "linux": job(),
            "windows": job(windows=True),
            "audit": job(audit=True),
        },
    }


def render(obj, indent=""):
    """Keys come only from the fixed schema. Quote scalar values, including expressions."""
    lines = []
    fields = obj.items() if isinstance(obj, dict) else [(None, item) for item in obj]
    for key, value in fields:
        label = "-" if key is None else ('"on":' if key == "on" else key + ":")
        if isinstance(value, (list, dict)) and value:
            lines.append(indent + label + "\n" + render(value, indent + "  "))
        else:
            lines.append(indent + label + " " + json.dumps(value) + "\n")
    return "".join(lines)


def check(root=ROOT):
    folder = root / ".github" / "workflows"
    file = folder / "ci.yml"
    if any(p.is_symlink() or p.is_junction() for p in [folder.parent, folder, file]):
        raise ValueError("workflow link")
    if (
        set(folder.iterdir()) != {file}
        or not file.is_file()
        or file.stat().st_nlink != 1
    ):
        raise ValueError("workflow inventory")
    if file.read_bytes().replace(b"\r\n", b"\n") != render(workflow()).encode("ascii"):
        raise ValueError("workflow differs from closed policy")


if __name__ == "__main__":
    check()
    print("PASS workflow policy")
