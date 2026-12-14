"""Sole research composition entry point for LR, DT and RF development."""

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

from sentinelids.core import bundles, contracts, integrity
from sentinelids.core.contracts import SCHEMA_VERSION

from . import dataset, protocol, publish, results, training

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
_GROUPS = (101040, 74301, 9748, 229)
_BASELINES = {
    "lr": "d9894c12c661e930340cc67187819f07b6e3c253",
    "dt": "352d21e12ef8aadc7d3c5b8440cd553910991ffa",
    "rf": "0b0ab84a8dde622bad0749c0efc6ee11075e91df",
}


def _group_inventory(d):
    """Count distinct groups, repeat rows, repeated groups and label conflicts."""
    first = {}
    repeated = set()
    conflicting = set()
    for key, label in zip(d.group_ids, d.target, strict=True):
        if key in first:
            repeated.add(key)
            if first[key] != label:
                conflicting.add(key)
        else:
            first[key] = label
    return len(first), len(d.target) - len(first), len(repeated), len(conflicting)


def _root():
    root = Path.cwd()
    if (
        Path(__file__).resolve() != root / "src" / "sentinelids" / "research" / "cli.py"
        or not (root / "pyproject.toml").is_file()
    ):
        raise ValueError("Run from the authorized project checkout.")
    return root


def _preflight(registration):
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
    training.registered_parameters(registration)
    family = registration.plan.family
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
        baseline=_BASELINES[family],
        source_sha256=sources,
        schema_version=SCHEMA_VERSION,
        **({"lr_random_state_used_by_lbfgs": False} if family == "lr" else {}),
    )


def _report(plan, attempts, choice):
    for c in plan.candidates:
        rows = [a for a in attempts if a.code == c.code]
        good = sum(a.failure is None for a in rows)
        fit = sum(a.fit_seconds or 0 for a in rows)
        score = sum(a.score_seconds or 0 for a in rows)
        status = "OK" if good == protocol.N_FOLDS else "INCOMPLETE"
        print(
            f"{c.code} {status} {good}/{protocol.N_FOLDS} fit={fit:.3f}s predict={score:.3f}s"
        )
        trees = [a.tree for a in rows if a.tree is not None]
        if trees:
            print(
                c.code,
                "tree by successful fold (nodes, depth, leaves)",
                [(t.node_count, t.max_depth, t.n_leaves) for t in trees],
            )
        forests = [a.forest for a in rows if a.forest is not None]
        if forests:
            print(
                c.code,
                "trees across successful folds",
                sum(f.n_estimators for f in forests),
            )
            for key in ("nodes", "depth", "leaves"):
                print(
                    c.code,
                    key,
                    "min/max/total",
                    min(getattr(f, f"min_{key}") for f in forests),
                    max(getattr(f, f"max_{key}") for f in forests),
                    sum(getattr(f, f"total_{key}") for f in forests),
                )
    if choice is not None:
        code = choice["code"]
        values = dict(next(a.params for a in attempts if a.code == code))
        keys = {
            "dt": ("max_depth",),
            "rf": ("n_estimators", "max_depth"),
            "lr": ("alpha",),
        }
        settings = " ".join(f"{k}={values[k]}" for k in keys[plan.family])
        print(
            f"PROVISIONAL training validation {code} {settings} "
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


def persistence_preflight():
    """No data or fit. Reconcile the handoff with all three current registrations."""
    root = _root()
    bundles.environment()
    integrity.require(
        protocol.TRAINING_SHA == contracts.TRAINING_DIGEST
        and protocol.MEMBERSHIP_SHA == contracts.FOLD_DIGEST
        and protocol.N_FOLDS == 5
        and protocol.FOLD_SEED == 42
    )
    for reg in publish.REGISTRATIONS:
        _preflight(reg)
        key = reg.plan.family
        code = contracts.ENGINEERING_MODELS[key].code
        parameters = dict(training.registered_parameters(reg)[code])
        integrity.require(
            integrity.canonical(parameters)
            == integrity.canonical(bundles.parameters(key))
        )
    publish.ledgers(root)
    return root


def stage_engineering(root, folder):
    """Called by the offline verification harness after the evidence gate."""
    d = dataset.load_training_data(root)
    integrity.require(
        d.dataset_sha256 == contracts.TRAINING_DIGEST
        and d.schema_version == SCHEMA_VERSION
        and d.predictors.shape == _SHAPE
        and int(d.target.sum()) == _ATTACKS
        and _group_inventory(d) == _GROUPS,
        "training",
    )
    folds = protocol.build_validation_folds(d, n_splits=5, random_state=42)
    summaries, membership = protocol.summarize_folds(d, folds)
    integrity.require(
        membership == contracts.FOLD_DIGEST and summaries[0].fold_id == 1, "fold"
    )
    return publish.prepare(folder, d, folds[0])


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args and isinstance(args[0], str) and args[0].startswith("benchmark-"):
        try:
            from . import benchmark_ledger

            return benchmark_ledger.dispatch(_root(), args)
        except (Exception, KeyboardInterrupt):
            print("B28 STOP. Retain incomplete evidence. No final access.")
            return 1
    if args == ["persistence-preflight"]:
        try:
            persistence_preflight()
        except (Exception, KeyboardInterrupt):
            print("B19_PREFLIGHT=STOP exit=1")
            return 1
        print("B19_PREFLIGHT=PASS ledgers=3 exit=0")
        return 0
    if args == ["develop-lr"]:
        registration = training.LR_FAMILY
    elif args == ["develop-dt"]:
        registration = training.DT_FAMILY
    elif args == ["develop-rf"]:
        registration = training.RF_FAMILY
    else:
        print(
            "Usage: python -m sentinelids.research.cli {develop-lr|develop-dt|develop-rf}\nexit=2"
        )
        return 2
    plan = registration.plan
    start = perf_counter()
    run = choice = None
    attempts = []
    stage = "environment"
    code = 1
    try:
        root = _root()
        run = results.Run(root)
        print("Run", run.path.name, flush=True)
        environment = _preflight(registration)
        print("API OK", environment["versions"], flush=True)
        stage = "training"
        d = dataset.load_training_data(root)
        if (
            d.dataset_sha256 != protocol.TRAINING_SHA
            or d.schema_version != "1.0"
            or d.predictors.shape != _SHAPE
            or int(d.target.sum()) != _ATTACKS
            or (plan.family in ("dt", "rf") and _group_inventory(d) != _GROUPS)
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
        run.begin(registration, summaries, d.dataset_sha256, membership, environment)
        stage = "evaluation"
        for a in training.evaluate_folds(
            d, folds, registration, membership_sha256=membership
        ):
            run.append(a)
            attempts.append(a)
            for category, message in a.warnings:
                print(a.code, a.fold_id, category, message, flush=True)
            if a.failure:
                print(a.code, a.fold_id, "FAILED", a.failure, flush=True)
            if a.fold_id == protocol.N_FOLDS:
                print(a.code, "attempts recorded", flush=True)
        if len(attempts) != len(plan.candidates) * protocol.N_FOLDS or any(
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
    _report(plan, attempts, choice)
    if run is not None:
        print("Results", run.path)
    print(f"elapsed={perf_counter() - start:.3f}s exit={code}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
