"""Offline policy, negative supply-chain and execution-boundary fixtures."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ci"))
import advisories  # noqa: E402
import checks  # noqa: E402
import policy  # noqa: E402
import run  # noqa: E402
import suite  # noqa: E402

sys.path.pop(0)


def test_reviewed_contract():
    policy.check()
    w = policy.workflow()
    assert w["permissions"] == {"contents": "read"}
    assert w["on"] == {
        "push": {"branches": ["main"]},
        "pull_request": {"branches": ["main"]},
        "workflow_dispatch": {},
    }
    assert set(w["jobs"]) == {"linux", "windows", "audit"}
    for task, job in w["jobs"].items():
        assert set(job) == {"steps", "timeout-minutes", "runs-on"}
        assert job["runs-on"] == (
            "windows-2025" if task == "windows" else "ubuntu-24.04"
        )
        assert 0 < job["timeout-minutes"] <= 30
        checkout, *later = job["steps"]
        assert checkout == {
            "uses": "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            "with": {"persist-credentials": False, "fetch-depth": 1},
        }
        if task == "windows":
            assert len(later) == 1 and later[0]["run"] == "./ci/windows.ps1"
        else:
            setup, command = later
            assert setup == {
                "uses": "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0",
                "with": {
                    "python-version": "3.12.16",
                    "architecture": "x64",
                    "check-latest": False,
                },
            }
            assert command["run"] == "python -I -B -X utf8 ci/run.py " + (
                "audit" if task == "audit" else "verify"
            )


@pytest.fixture
def workflow_file(tmp_path):
    path = tmp_path / ".github/workflows/ci.yml"
    path.parent.mkdir(parents=True)
    path.write_text(policy.render(policy.workflow()), "ascii")
    policy.check(tmp_path)
    return path


@pytest.mark.parametrize(
    "change",
    [
        lambda w: w.update(permissions="write-all"),
        lambda w: w["on"].update(pull_request_target={}),
        lambda w: w["on"]["push"].update(tags=["*"]),
        lambda w: w["on"]["workflow_dispatch"].update(inputs={"cmd": {}}),
        lambda w: w["jobs"].update(
            deploy={"uses": "attacker/job@main", "secrets": "inherit"}
        ),
        lambda w: w["jobs"]["linux"].update({"runs-on": "self-hosted"}),
        lambda w: w["jobs"]["windows"].update({"timeout-minutes": 360}),
        lambda w: w["jobs"]["audit"].update({"continue-on-error": True}),
        lambda w: w["jobs"]["audit"].update({"if": "false"}),
        lambda w: w["jobs"]["audit"].update(permissions={"id-token": "write"}),
        lambda w: w["jobs"]["linux"]["steps"][0]["with"].update(
            {"persist-credentials": True}
        ),
        lambda w: w["jobs"]["windows"]["steps"][0].update(uses="actions/checkout@v7"),
        lambda w: w["jobs"]["audit"]["steps"][1].update(
            uses="actions/setup-python@" + "a" * 40
        ),
        lambda w: w["jobs"]["linux"]["steps"][1]["with"].update(
            {"python-version": "3.12"}
        ),
        lambda w: w["jobs"]["linux"]["steps"][1]["with"].update(cache="pip"),
        lambda w: w["jobs"]["linux"]["steps"].append(
            {"uses": "actions/upload-artifact@v4"}
        ),
        lambda w: w["jobs"]["linux"]["steps"].append(
            {"run": "echo ${{ github.event.pull_request.title }}"}
        ),
        lambda w: w["jobs"]["windows"]["steps"].append({"run": "git push --tags"}),
        lambda w: w["jobs"]["audit"]["steps"][-1].update(
            run="python ci/run.py audit || true"
        ),
        lambda w: w["jobs"]["linux"]["steps"][-1].update(run="python ci/run.py local"),
        lambda w: w.update(env={"INPUT": "${{ secrets.KEY }}"}),
        lambda w: w["jobs"].pop("audit"),
    ],
)
def test_structural_mutations(tmp_path, workflow_file, change):
    obj = policy.workflow()
    change(obj)
    workflow_file.write_text(policy.render(obj), "ascii")
    with pytest.raises(ValueError):
        policy.check(tmp_path)


@pytest.mark.parametrize("bad", ["duplicate", "extra", "alias"])
def test_ambiguous_or_extra_yaml(tmp_path, workflow_file, bad):
    if bad == "extra":
        workflow_file.with_name("different.yaml").write_text("jobs: {}")
    else:
        with workflow_file.open("a") as stream:
            stream.write(
                "permissions: write-all\n" if bad == "duplicate" else "env: &x {a: b}\n"
            )
    with pytest.raises(ValueError):
        policy.check(tmp_path)


def test_inputs():
    assert len(checks.preflight()) == 73
    checks.docker()


@pytest.mark.parametrize(
    "line",
    [
        "A_b==1.1",
        "a.b==2.2",
        "pkg>=1.1",
        "pkg==1.2; os_name=='nt'",
        "--extra-index-url example",
        "git+https://invalid/",
        "pkg==1.0 --hash=sha256:abc",
    ],
)
def test_strict_requirements(line):
    with pytest.raises(ValueError):
        checks.parse(["a-b==1.1", line])


@pytest.mark.parametrize("mode", ["missing", "extra", "wrong", "duplicate"])
def test_installed_inventory(monkeypatch, mode):
    rows = [("pip", "26.3.1"), ("a-b", "1.1")]
    if mode == "missing":
        rows.pop()
    elif mode == "extra":
        rows.append(("extra", "1"))
    elif mode == "wrong":
        rows[1] = ("a_b", "1.0")
    else:
        rows.append(("a.b", "1.1"))
    monkeypatch.setattr(
        checks.md,
        "distributions",
        lambda: [
            SimpleNamespace(
                metadata={"Name": k}, version=v, locate_file=lambda _: sys.prefix
            )
            for k, v in rows
        ],
    )
    with pytest.raises(ValueError, match="duplicate|installed distribution"):
        checks.installed({"a-b": "1.1"})


def test_hash_install_and_failure(monkeypatch):
    def fail(argv, **kw):
        assert kw["check"] and kw["timeout"] > 0 and not kw.get("shell")
        assert {
            "--require-hashes",
            "--only-binary=:all:",
            "--no-deps",
            "--no-cache-dir",
            "--isolated",
        } <= set(argv)
        assert argv[-4:] == [
            "-r",
            "docker/runtime.lock",
            "-r",
            "docker/verification.lock",
        ]
        raise subprocess.CalledProcessError(1, argv)

    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.raises(subprocess.CalledProcessError):
        run.install("python", checks.LINUX)


def test_wheel_rejects_unreviewed_file(tmp_path):
    path = tmp_path / "a.whl"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("models/unreviewed", b"fake")
    with pytest.raises(ValueError, match="wheel inventory"):
        run.verify_wheel(path, {})


GOOD = {"name": "a-b", "version": "1.1", "vulns": []}
BAD = GOOD | {"vulns": [{"id": "TEST-1"}]}
EXPECTED = {"a-b": "1.1"}


@pytest.mark.parametrize(
    "code,rows,state",
    [
        (0, [GOOD], "CLEAN"),
        (1, [BAD], "FINDINGS"),
        (1, [GOOD], "ERROR"),
        (0, [BAD], "ERROR"),
        (2, [BAD], "ERROR"),
        (0, [], "ERROR"),
        (0, [GOOD, GOOD], "ERROR"),
        (0, [GOOD | {"version": "1.0"}], "ERROR"),
        (0, [GOOD | {"skip_reason": "missing"}], "ERROR"),
        (0, [GOOD | {"vulns": None}], "ERROR"),
        (0, [GOOD | {"name": "foo"}], "ERROR"),
        (1, [GOOD | {"vulns": [{"id": "::unsafe"}]}], "ERROR"),
    ],
)
def test_audit_report(code, rows, state):
    raw = json.dumps({"dependencies": rows, "fixes": []}).encode()
    outcome, findings = advisories.classify(code, raw, b"", EXPECTED)
    assert outcome == state
    assert findings == ([("a-b", "1.1", "TEST-1")] if state == "FINDINGS" else [])


@pytest.mark.parametrize(
    "raw,stderr,state",
    [
        (b"", b"ConnectionError", "UNAVAILABLE"),
        (b"incomplete", b"unknown", "ERROR"),
        (b'{"fixes":[],"fixes":[],"dependencies":[]}', b"", "ERROR"),
    ],
)
def test_audit_invalid(raw, stderr, state):
    assert advisories.classify(1, raw, stderr, EXPECTED)[0] == state


@pytest.mark.parametrize(
    "failure,exit_code", [(OSError(), 3), (subprocess.TimeoutExpired("scan", 1), 2)]
)
def test_no_scan_bypass(monkeypatch, failure, exit_code):
    def fail(cmd, **kw):
        assert all(
            k in cmd
            for k in (
                "--strict",
                "--disable-pip",
                "--no-deps",
                "--cache-dir",
                "pypi",
                "requirements.txt",
            )
        )
        assert "--ignore-vuln" not in cmd and "--fix" not in cmd and kw["timeout"] > 0
        raise failure

    monkeypatch.setattr(subprocess, "run", fail)
    assert advisories.audit(EXPECTED) == exit_code


def test_exact_skip_contract():
    suite.check_skips(suite.LINUX, "linux", False)
    suite.check_skips(suite.WINDOWS, "win32", False)
    suite.check_skips(
        suite.WINDOWS | {suite.LINK: "No symlink privilege"}, "win32", False
    )
    for invalid in ({}, suite.LINUX, suite.WINDOWS | {suite.LINK: "unexpected"}):
        with pytest.raises(ValueError):
            suite.check_skips(invalid, "win32", False)


@pytest.mark.parametrize(
    "drift", ["deselected", "errors", "failed", "unexpected", "duplicate", "missing"]
)
def test_counts_fail_closed(drift):
    counter = suite.Accounting(True)
    counter.ids = [suite.CI_FILE + "::test_" + str(i) for i in range(suite.NEW_COUNT)]
    counter.passed = counter.ids.copy()
    if drift == "duplicate":
        counter.passed[-1] = counter.passed[0]
    elif drift == "missing":
        counter.passed.pop()
    else:
        setattr(counter, drift, 1)
    with pytest.raises(ValueError):
        counter.verify(0)
