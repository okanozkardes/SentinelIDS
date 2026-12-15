"""No resolver, fixes, persisted cache or raw scan output in hosted logs."""

import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import UTC, datetime

from checks import ROOT, name, need, unique


def distinct(items):
    obj = dict(items)
    need(len(obj) == len(items), "duplicate JSON key")
    return obj


def evaluate(code, raw, expected):
    report = json.loads(raw, object_pairs_hook=distinct)
    need(
        type(report) is dict
        and set(report) == {"dependencies", "fixes"}
        and report["fixes"] == [],
        "scan schema",
    )
    deps = report["dependencies"]
    need(type(deps) is list and len(deps) == len(expected), "coverage")
    findings = []
    pairs = []
    for item in deps:
        need(
            type(item) is dict
            and set(item) == {"name", "version", "vulns"}
            and type(item["vulns"]) is list,
            "missing or skipped dependency",
        )
        key = name(item["name"])
        pairs.append((key, item["version"]))
        for vuln in item["vulns"]:
            need(
                type(vuln) is dict
                and re.fullmatch(r"[A-Za-z0-9._-]{1,100}", vuln.get("id", "")),
                "advisory id",
            )
            findings.append((key, item["version"], vuln["id"]))
    need(unique(pairs) == expected, "scan inventory")
    need(code == (1 if findings else 0), "scan result inconsistent")
    return findings


def classify(code, raw, stderr, expected):
    try:
        findings = evaluate(code, raw, expected)
    except (ValueError, TypeError, RecursionError):
        service = any(
            marker in stderr.lower()
            for marker in (
                b"could not connect",
                b"connectionerror",
                b"serviceerror",
                b"timeout",
                b"sslerror",
                b"could not be audited",
                b"not found on pypi",
                b"httperror",
                b"failed to establish",
                b"too many redirects",
                b"pypi is not redirecting",
            )
        )
        return ("UNAVAILABLE" if code and service else "ERROR"), []
    return ("FINDINGS" if findings else "CLEAN"), findings


def audit(expected):
    print("PyPI pip-audit 2.10.1 UTC", datetime.now(UTC).isoformat(), flush=True)
    with tempfile.TemporaryDirectory() as cache:
        cmd = [
            sys.executable,
            "-I",
            "-m",
            "pip_audit",
            "--strict",
            "-r",
            "requirements.txt",
            "--no-deps",
            "--disable-pip",
            "--vulnerability-service",
            "pypi",
            "--cache-dir",
            cache,
            "--progress-spinner",
            "off",
            "--timeout",
            "20",
            "-f",
            "json",
            "--desc",
            "off",
            "--aliases",
            "on",
        ]
        try:
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, timeout=420)
        except subprocess.TimeoutExpired:
            print("AUDIT UNAVAILABLE timeout")
            return 2
        except OSError:
            print("AUDIT ERROR process launch")
            return 3
    state, findings = classify(
        result.returncode, result.stdout, result.stderr, expected
    )
    print(
        "AUDIT",
        state,
        "UTC",
        datetime.now(UTC).isoformat(),
        "exit",
        result.returncode,
        "report SHA256",
        hashlib.sha256(result.stdout).hexdigest(),
    )
    print(
        "PyPI coverage",
        len(expected) if state in {"CLEAN", "FINDINGS"} else "unverified",
        "of",
        len(expected),
        "advisories",
        len(findings) if state in {"CLEAN", "FINDINGS"} else "unknown",
    )
    print(
        "Exact listed pins only. No dependency resolution. Requirements lack inline hashes."
    )
    for package, version, identifier in findings:
        print("Advisory", package, version, identifier)
    return {"CLEAN": 0, "FINDINGS": 1, "UNAVAILABLE": 2, "ERROR": 3}[state]
