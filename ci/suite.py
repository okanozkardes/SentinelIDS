"""Run pytest once, with independent collection and skip accounting."""

import json
import sys
from collections import Counter

from checks import ROOT, need

CI_FILE = "tests/ci/test_block34.py"
NEW_COUNT = 64
WINDOWS = {
    "tests/docker/test_block33.py::test_linked_parent": "do not request Windows symlink privilege",
    "tests/docker/test_block33.py::test_kernel_denials": "Linux kernel check runs in image",
}
LINK = "tests/unit/test_persistence.py::test_symlink"
LINUX = {
    "tests/unit/test_persistence.py::test_junction": "NTFS junction requires Windows"
}


def check_skips(skipped, platform, focused):
    allowed = {} if focused else (WINDOWS if platform == "win32" else LINUX)
    if not focused and platform == "win32" and LINK in skipped:
        allowed = allowed | {LINK: "No symlink privilege"}
    need(allowed == skipped, "unexpected platform skips")


class Accounting:
    def __init__(self, focused):
        self.focused = focused
        self.ids = []
        self.passed = []
        self.skipped = {}
        self.errors = 0
        self.failed = 0
        self.deselected = 0
        self.unexpected = False

    def pytest_collection_finish(self, session):
        self.ids = [item.nodeid for item in session.items]

    def pytest_deselected(self, items):
        self.deselected += len(items)

    def pytest_collectreport(self, report):
        if report.failed:
            self.errors += 1
        if report.skipped:
            self.unexpected = True

    def pytest_runtest_logreport(self, report):
        if hasattr(report, "wasxfail"):
            self.unexpected = True
        if report.failed:
            if report.when == "call":
                self.failed += 1
            else:
                self.errors += 1
        elif report.skipped:
            if report.nodeid in self.skipped or not isinstance(report.longrepr, tuple):
                self.unexpected = True
            else:
                self.skipped[report.nodeid] = report.longrepr[2].removeprefix(
                    "Skipped: "
                )
        elif report.passed and report.when == "call":
            self.passed.append(report.nodeid)

    def verify(self, status):
        print(
            "B34_TESTS",
            "CI-only" if self.focused else "full",
            "exit",
            int(status),
            "collected",
            len(self.ids),
            "passed",
            len(self.passed),
            "failed",
            self.failed,
            "errors",
            self.errors,
            "skipped",
            len(self.skipped),
            "deselected",
            self.deselected,
            flush=True,
        )
        need(
            status == 0
            and not (self.failed or self.errors or self.deselected or self.unexpected),
            "pytest unsuccessful",
        )
        wanted = (
            {}
            if self.focused
            else json.loads((ROOT / "ci/collection.json").read_bytes())
        )
        wanted[CI_FILE] = NEW_COUNT
        need(
            Counter(i.split("::")[0] for i in self.ids) == wanted,
            "module counts changed",
        )
        need(
            len(set(self.ids)) == len(self.ids)
            and Counter(self.ids) == Counter(self.passed + list(self.skipped)),
            "case coverage",
        )
        check_skips(self.skipped, sys.platform, self.focused)


def run(focused):
    import pytest

    monitor = Accounting(focused)
    try:
        status = pytest.main(
            [
                "-p",
                "no:cacheprovider",
                "-W",
                "error",
                "--strict-config",
                "--strict-markers",
                "-q",
                "-ra",
                "--show-capture=no",
                "--tb=short",
                CI_FILE if focused else "tests",
            ],
            plugins=[monitor],
        )
    finally:
        # Streamlit 1.68 creates this TemporaryDirectory on first AppTest import.
        app_test = sys.modules.get("streamlit.testing.v1.app_test")
        if app_test is not None:
            app_test.TMP_DIR.cleanup()
    monitor.verify(status)
