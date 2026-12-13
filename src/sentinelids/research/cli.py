"""Sole research composition entry point for Block 16 development."""

import os
import platform
import sys
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import joblib
import numpy
import pandas
import scipy
import sklearn
import threadpoolctl

from sentinelids.core.contracts import SCHEMA_VERSION

from . import dataset, protocol, results, training

_VERSIONS = {
    "python": "3.12.16",
    "numpy": "2.5.5",
    "pandas": "3.1.2",
    "scipy": "1.18.1",
    "scikit-learn": "1.10.0",
    "threadpoolctl": "3.8.0",
    "joblib": "1.6.0",
}
_SHAPE = (175341, 42)
_ATTACKS = 119341


def _root():
    root = Path.cwd()
    if (
        Path(__file__).resolve() != root / "src" / "sentinelids" / "research" / "cli.py"
        or not (root / "pyproject.toml").is_file()
    ):
        raise ValueError("Run from the authorized project checkout.")
    return root


def _preflight():
    versions = {
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "pandas": pandas.__version__,
        "scipy": scipy.__version__,
        "scikit-learn": sklearn.__version__,
        "threadpoolctl": threadpoolctl.__version__,
        "joblib": joblib.__version__,
    }
    if versions != _VERSIONS:
        raise protocol.ProtocolError("Incompatible development environment.")
    training.registered_parameters(training.LR_FAMILY)
    package = Path(__file__).resolve().parents[1]
    sources = {
        file.relative_to(package).as_posix(): sha256(file.read_bytes()).hexdigest()
        for layer in ("research", "core")
        for file in (package / layer).glob("*.py")
    }
    return dict(
        versions=versions,
        os=platform.system(),
        release=platform.release(),
        architecture=platform.machine(),
        logical_processors=os.cpu_count(),
        reviewed_windows_profile=dict(
            cpu="Ryzen 5 7520U",
            physical_cores=4,
            ram_gib_approx=7.24,
            source="Block 15 operator report, not measured here",
        ),
        baseline="d9894c12c661e930340cc67187819f07b6e3c253",
        source_sha256=sources,
        schema_version=SCHEMA_VERSION,
        lr_random_state_used_by_lbfgs=False,
    )


def _report(attempts, choice):
    for c in protocol.LR.candidates:
        rows = [a for a in attempts if a.code == c.code]
        good = sum(a.failure is None for a in rows)
        fit = sum(a.fit_seconds or 0 for a in rows)
        score = sum(a.score_seconds or 0 for a in rows)
        status = "OK" if good == protocol.N_FOLDS else "INCOMPLETE"
        print(
            f"{c.code} {status} {good}/{protocol.N_FOLDS} fit={fit:.3f}s predict={score:.3f}s"
        )
    if choice is not None:
        code = choice["code"]
        values = dict(next(a.params for a in attempts if a.code == code))
        print(
            f"PROVISIONAL training validation {code} alpha={values['alpha']} "
            f"class_weight={values['class_weight']} threshold={choice['threshold']}"
        )
        print(
            "Pooled",
            choice["counts"],
            choice["pooled"],
            "undefined",
            choice["undefined"],
        )
        print("Fold ROC-AUC", choice["fold_statistics"]["roc_auc"])


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args != ["develop-lr"]:
        print("Usage: python -m sentinelids.research.cli develop-lr\nexit=2")
        return 2
    start = perf_counter()
    run = choice = None
    attempts = []
    stage = "environment"
    code = 1
    try:
        root = _root()
        run = results.Run(root)
        print("Run", run.path.name, flush=True)
        environment = _preflight()
        print("API OK", environment["versions"], flush=True)
        stage = "training"
        d = dataset.load_training_data(root)
        if (
            d.dataset_sha256 != protocol.TRAINING_SHA
            or d.schema_version != "1.0"
            or d.predictors.shape != _SHAPE
            or int(d.target.sum()) != _ATTACKS
        ):
            raise protocol.ProtocolError("Unexpected training identity.")
        stage = "folds"
        folds = protocol.build_validation_folds(
            d, n_splits=protocol.N_FOLDS, random_state=protocol.FOLD_SEED
        )
        summaries, membership = protocol.summarize_folds(d, folds)
        if membership != protocol.MEMBERSHIP_SHA:
            raise protocol.ProtocolError("Unexpected fold digest.")
        print("Training and folds OK", d.dataset_sha256, membership, flush=True)
        stage = "design"
        run.begin(
            training.LR_FAMILY, summaries, d.dataset_sha256, membership, environment
        )
        stage = "evaluation"
        for a in training.evaluate_folds(
            d, folds, training.LR_FAMILY, membership_sha256=membership
        ):
            run.append(a)
            attempts.append(a)
            for category, message in a.warnings:
                print(a.code, a.fold_id, category, message, flush=True)
            if a.failure:
                print(a.code, a.fold_id, "FAILED", a.failure, flush=True)
            if a.fold_id == protocol.N_FOLDS:
                print(a.code, "attempts recorded", flush=True)
        if len(attempts) != len(protocol.LR.candidates) * protocol.N_FOLDS or any(
            a.failure for a in attempts
        ):
            stage = "incomplete"
            raise protocol.ProtocolError("Incomplete development.")
        stage = "reporting"
        choice = run.finish()
        code = 0
    except (Exception, KeyboardInterrupt) as exc:
        if isinstance(exc, KeyboardInterrupt):
            stage = "interrupted"
        print("STOP", stage, "No usable selection. Retain evidence for review.")
        if run is not None:
            try:
                run.fail(stage)
            except (OSError, ValueError):
                print("Failure ledger unavailable. Preserve the incomplete directory.")
    _report(attempts, choice)
    if run is not None:
        print("Results", run.path)
    print(f"elapsed={perf_counter() - start:.3f}s exit={code}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
