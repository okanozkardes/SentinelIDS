"""Private development ledger. Only a verified set receives COMPLETE."""

import csv
import hashlib
import io
import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from . import protocol, training


def _json(value):
    return (
        json.dumps(value, allow_nan=False, sort_keys=True, indent=2) + "\n"
    ).encode()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _directory(path):
    if path.is_symlink() or path.is_junction() or not path.is_dir():
        raise OSError("Unsafe result directory.")


def _write(path: Path, data: bytes):
    """Stage on the same volume. Link a closed file exclusively, never replace."""
    tmp = path.with_name("." + uuid4().hex + ".tmp")
    with tmp.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        if tmp.read_bytes() != data:
            raise OSError("Staging verification failed.")
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _measurements(attempts):
    output = io.StringIO(newline="")
    fields = [
        "code",
        "fold_id",
        "threshold",
        "tp",
        "tn",
        "fp",
        "fn",
        "accuracy",
        "precision",
        "recall",
        "f1",
        "fpr",
        "fnr",
        "roc_auc",
        "undefined",
    ]
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for a in attempts:
        for m in a.measures:
            writer.writerow(
                dict(
                    code=a.code,
                    fold_id=a.fold_id,
                    threshold=m.threshold,
                    **asdict(m.counts),
                    **m.values(),
                    undefined=json.dumps(m.reasons(), sort_keys=True),
                )
            )
    return output.getvalue().encode()


def _record(a, fold):
    reason = {}
    for k in ("iterations", "fit_seconds", "score_seconds"):
        if getattr(a, k) is None:
            reason[k] = a.failure or "not_applicable"
    speed = None
    if a.failure or not a.score_seconds:
        reason["validation_rows_per_second"] = a.failure or "zero_duration"
    else:
        speed = fold.validation_rows / a.score_seconds
    return dict(
        code=a.code,
        fold_id=a.fold_id,
        **({"tree": asdict(a.tree)} if a.tree is not None else {}),
        **({"forest": asdict(a.forest)} if a.forest is not None else {}),
        params=dict(a.params),
        fit_seconds=a.fit_seconds,
        score_seconds=a.score_seconds,
        validation_rows_per_second=speed,
        iterations=a.iterations,
        convergence=(
            "failed"
            if a.failure in ("convergence", "budget")
            else "unknown"
            if a.failure
            else "passed"
            if a.iterations is not None
            else "not_applicable"
        ),
        status=a.failure or "ok",
        warnings=a.warnings,
        undefined=reason,
        measurements=[
            dict(
                threshold=m.threshold,
                counts=asdict(m.counts),
                values=m.values(),
                undefined=m.reasons(),
            )
            for m in a.measures
        ],
    )


class Run:
    """One exclusive directory below a trusted, stable checkout. No resume."""

    def __init__(self, root: Path):
        _directory(root)
        parent = root
        for part in ("benchmarks", "work", "development"):
            parent = parent / part
            parent.mkdir(exist_ok=True)
            _directory(parent)
        self.path = parent / uuid4().hex
        self.path.mkdir()
        self.started = datetime.now(UTC).isoformat()
        self._files = {}
        self._attempts = []
        self._closed = False

    def _put(self, name, data):
        if self._closed:
            raise ValueError("Run already closed.")
        _directory(self.path)
        _write(self.path / name, data)
        self._files[name] = _sha(data)

    def begin(self, registration, folds, digest, membership, environment):
        if (
            digest != protocol.TRAINING_SHA
            or membership != protocol.MEMBERSHIP_SHA
            or len(folds) != protocol.N_FOLDS
        ):
            raise protocol.ProtocolError("Unverified development identity.")
        protocol.validate_design(registration.plan, folds)
        self._params = training.registered_parameters(registration)
        self._plan = registration.plan
        self._folds = folds
        self._put(
            "design.json",
            _json(
                dict(
                    schema="development-v1",
                    run_id=self.path.name,
                    started_utc=self.started,
                    split="training_grouped_validation",
                    training_sha256=digest,
                    membership_sha256=membership,
                    folds=[asdict(f) for f in folds],
                    splitter="StratifiedGroupKFold",
                    shuffle=True,
                    fold_seed=protocol.FOLD_SEED,
                    family=self._plan.family,
                    thresholds=self._plan.thresholds,
                    candidate_order=[c.code for c in self._plan.candidates],
                    parameters={
                        key: dict(value) for key, value in self._params.items()
                    },
                    environment=environment,
                    threads=1,
                    parallel_fits=1,
                    timing="perf_counter seconds, pipeline fit and validation predict_proba, no warm-up",
                    selection="pooled attack F1, FPR, recall, distance to 0.5, ID, lower threshold",
                )
            ),
        )

    def append(self, a):
        ci, fi = divmod(len(self._attempts), len(self._folds))
        if ci >= len(self._plan.candidates):
            raise protocol.ProtocolError("Extra development attempt.")
        c, f = self._plan.candidates[ci], self._folds[fi]
        protocol.validate_attempt(a, c, f, self._plan)
        if a.params != self._params[c.code] or any(
            name not in training.WARNING_TEXT or training.WARNING_TEXT[name] != message
            for name, message in a.warnings
        ):
            raise protocol.ProtocolError("Unapproved attempt metadata.")
        self._put(f"{c.code}-fold{fi + 1}.json", _json(_record(a, f)))
        self._attempts.append(a)

    def fail(self, stage):
        if stage not in {
            "environment",
            "training",
            "folds",
            "design",
            "evaluation",
            "incomplete",
            "reporting",
            "interrupted",
        }:
            raise ValueError("Unknown failure category.")
        self._put(
            "failure.json",
            _json(
                dict(
                    run_id=self.path.name,
                    status="failed",
                    stage=stage,
                    started_utc=self.started,
                    ended_utc=datetime.now(UTC).isoformat(),
                    members=self._files,
                    attempts=len(self._attempts),
                    failures=[
                        [a.code, a.fold_id, a.failure]
                        for a in self._attempts
                        if a.failure
                    ],
                )
            ),
        )
        self._closed = True

    def _verify(self):
        if {p.name for p in self.path.iterdir()} != set(self._files):
            raise OSError("Unexpected run contents.")
        for name, digest in self._files.items():
            path = self.path / name
            if (
                path.is_symlink()
                or not path.is_file()
                or path.stat().st_nlink != 1
                or _sha(path.read_bytes()) != digest
            ):
                raise OSError("Result verification failed.")

    def finish(self):
        """No selection until all registered attempts are present and successful."""
        if (
            self._closed
            or len(self._attempts) != len(self._plan.candidates) * len(self._folds)
            or any(a.failure for a in self._attempts)
        ):
            raise protocol.ProtocolError("Cannot complete development.")
        self._verify()
        summaries, choice = protocol.select(
            self._plan, self._folds, tuple(self._attempts)
        )
        self._put("metrics.csv", _measurements(self._attempts))
        self._put(
            "summary.json", _json(dict(comparisons=summaries, provisional=choice))
        )
        self._put(
            "manifest.json",
            _json(
                dict(
                    schema="development-v1",
                    run_id=self.path.name,
                    ended_utc=datetime.now(UTC).isoformat(),
                    attempts=len(self._attempts),
                    measurements=sum(len(a.measures) for a in self._attempts),
                    members=self._files,
                    required_marker="COMPLETE",
                )
            ),
        )
        self._verify()
        self._put("COMPLETE", (self._files["manifest.json"] + "\n").encode("ascii"))
        try:
            self._verify()
        except (OSError, KeyboardInterrupt):
            # Only withdraw the marker we just published in this exclusive run.
            (self.path / "COMPLETE").unlink(missing_ok=True)
            self._files.pop("COMPLETE")
            raise
        self._closed = True
        return choice
