"""One isolated Python entry point for the three hosted jobs and offline integration."""

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import advisories  # noqa: E402
import checks  # noqa: E402
import suite  # noqa: E402

ROOT = checks.ROOT
FLAGS = ["-I", "-B", "-X", "utf8"]
PIP = ["-m", "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir"]
SOURCES = ["src", "tests", "tools", "docker", "ci"]


def call(python, *args, timeout=600):
    subprocess.run([str(python), *FLAGS, *args], check=True, cwd=ROOT, timeout=timeout)


def install(python, locks):
    args = [v for path in locks for v in ("-r", path)]
    call(
        python,
        *PIP,
        "install",
        "--index-url",
        "https://pypi.org/simple",
        "--no-input",
        "--only-binary=:all:",
        "--require-hashes",
        "--no-deps",
        "--no-compile",
        "-q",
        *args,
    )


def environment(folder, locks):
    call(sys.executable, "-m", "venv", str(folder))
    python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    install(python, ["ci/bootstrap.lock"])
    install(python, locks)
    call(python, *PIP, "check")
    return python


def verify_wheel(path, modules):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        metadata = "sentinelids-0.1.0.dev0.dist-info/"
        required = {
            metadata + k for k in ("METADATA", "WHEEL", "RECORD", "top_level.txt")
        }
        checks.need(
            len(names) == len(set(names)) and set(names) == set(modules) | required,
            "wheel inventory",
        )
        for key, source in modules.items():
            checks.need(
                archive.read(key) == source.read_bytes(), "wheel module differs"
            )
        checks.need(archive.testzip() is None, "wheel CRC")


def build(folder):
    python = environment(folder / "builder", ["ci/build.lock"])
    project = folder / "project"
    project.mkdir()
    shutil.copyfile(ROOT / "pyproject.toml", project / "pyproject.toml")
    src = ROOT / "src"
    modules = {
        p.relative_to(src).as_posix(): p for p in (src / "sentinelids").rglob("*.py")
    }
    checks.need(bool(modules), "empty package")
    for key, file in modules.items():
        target = project / "src" / key
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)
    output = folder / "wheels"
    call(
        python,
        *PIP,
        "wheel",
        "--no-index",
        "--no-build-isolation",
        "--no-deps",
        "-q",
        "--wheel-dir",
        str(output),
        str(project),
    )
    (wheel,) = output.iterdir()
    checks.need(
        wheel.name == "sentinelids-0.1.0.dev0-py3-none-any.whl", "unexpected wheel"
    )
    verify_wheel(wheel, modules)
    print(
        "PASS ephemeral wheel, setuptools 84.2.1,",
        len(modules),
        "source modules",
        flush=True,
    )


def verification(local):
    python = sys.executable
    if local:
        call(python, *PIP, "check")
    call(python, "-m", "ruff", "check", "--no-cache", *SOURCES)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        call(
            python,
            "-X",
            "pycache_prefix=" + str(folder / "bytecode"),
            "-W",
            "error",
            "-m",
            "compileall",
            "-q",
            "-f",
            *SOURCES,
        )
        print("PASS Ruff and compileall", flush=True)
        checks.docker()
        if not local:
            build(folder)
    suite.run(local)


def main(mode):
    os.chdir(ROOT)
    for key in list(os.environ):
        if key.upper().startswith(("PYTEST_", "PIP_", "PYTHON")):
            del os.environ[key]
    os.environ.update(
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        PIP_CONFIG_FILE=os.devnull,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        NUMEXPR_NUM_THREADS="1",
        MPLBACKEND="Agg",
        PYTHONDONTWRITEBYTECODE="1",
    )
    pins = checks.preflight()
    if mode in {"verify", "audit"}:
        scan = mode == "audit"
        locks = (
            ["ci/audit.lock"]
            if scan
            else (["ci/windows.lock"] if os.name == "nt" else checks.LINUX)
        )
        print("Provisioning", mode, "from", locks, flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            python = environment(Path(tmp) / "env", locks)
            call(
                python,
                str(HERE / "run.py"),
                "scan" if scan else "full",
                timeout=540 if scan else 1450,
            )
    elif mode == "scan":
        checks.installed(checks.lock("ci/audit.lock"))
        return advisories.audit(pins)
    elif mode in {"full", "local"}:
        checks.installed(pins)
        verification(mode == "local")
    else:
        raise ValueError("invalid mode")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected verify, audit or local")
    raise SystemExit(main(sys.argv[1]))
