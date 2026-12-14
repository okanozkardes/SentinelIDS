"""Write private engineering candidates. This module has no approval capability."""

import json
from io import BytesIO
from time import perf_counter
from uuid import uuid4

import joblib
import numpy as np

from sentinelids.core import bundles as b
from sentinelids.core import contracts as c
from sentinelids.core import integrity as io
from sentinelids.core.integrity import canonical, guard, require

from . import training

REGISTRATIONS = (training.LR_FAMILY, training.DT_FAMILY, training.RF_FAMILY)


class _Bounded(BytesIO):
    def write(self, data):
        require(self.tell() + memoryview(data).nbytes <= io.MODEL_LIMIT, "limit")
        return super().write(data)


def ledgers(root):
    """Authenticate legacy bytes against the handoff before interpreting any fields."""
    with guard("ledger"):
        parent = root
        for name in ("benchmarks", "work", "development"):
            parent = io.child(parent, name)
        for registration in REGISTRATIONS:
            key = registration.plan.family
            model = c.ENGINEERING_MODELS[key]
            folder = io.child(parent, model.run)
            names = {"metrics.csv", "summary.json", "design.json"} | {
                f"{candidate.code}-fold{fold}.json"
                for candidate in registration.plan.candidates
                for fold in range(1, 6)
            }
            io.inventory(folder, names | {"manifest.json", "COMPLETE"})
            require(
                io.snapshot(folder / "COMPLETE", 65)
                == (model.ledger_sha256 + "\n").encode(),
                "ledger",
            )
            manifest = json.loads(
                io.snapshot(
                    folder / "manifest.json", io.JSON_LIMIT, sha=model.ledger_sha256
                )
            )
            require(
                manifest["schema"] == "development-v1"
                and manifest["required_marker"] == "COMPLETE"
                and manifest["run_id"] == model.run
                and manifest["attempts"] == 30
                and manifest["measurements"] == 150
                and set(manifest["members"]) == names,
                "ledger",
            )
            for name, sha in manifest["members"].items():
                data = io.snapshot(folder / name, io.JSON_LIMIT, sha=io.token(sha))
                if name == "metrics.csv":
                    continue
                doc = json.loads(data)
                if name == "design.json":
                    require(
                        doc["family"] == key
                        and doc["run_id"] == model.run
                        and doc["training_sha256"] == c.TRAINING_DIGEST
                        and doc["membership_sha256"] == c.FOLD_DIGEST
                        and doc["fold_seed"] == 42
                        and doc["environment"]["versions"] == b.PINS
                        and canonical(doc["parameters"][model.code])
                        == canonical(b.parameters(key)),
                        "ledger",
                    )
                elif name == "summary.json":
                    choice = doc["provisional"]
                    require(
                        len(doc["comparisons"]) == 30
                        and choice["code"] == model.code
                        and choice["threshold"] == model.threshold,
                        "ledger",
                    )
                else:
                    require(
                        doc["status"] == "ok"
                        and len(doc["measurements"]) == 5
                        and name == f"{doc['code']}-fold{doc['fold_id']}.json",
                        "ledger",
                    )


def reserve(root):
    models = io.child(root, "models", create=True)
    work = io.child(models, "work", create=True)
    return io.child(work, uuid4().hex, create=True, exclusive=True)


def _stage(folder, key, cohort, pipe):
    with guard("serialize"):
        mapping = b.fitted(pipe, key)
        with _Bounded() as stream:
            joblib.dump(pipe, stream, compress=0, protocol=5)
            data = stream.getvalue()
        doc = b.manifest(
            key, folder.name, cohort, b.now(), mapping, len(data), io.digest(data)
        )
        raw = canonical(doc)
        target = io.child(folder, key, create=True, exclusive=True)
        io.write_new(target / "pipeline.joblib", data)
        io.write_new(target / "manifest.json", raw)
        return b.reference(raw, doc)


def _probabilities(pipe, batch):
    before = joblib.hash(pipe)
    p = pipe.predict_proba(batch)
    score = training.attack_scores(pipe[1].classes_, p, len(batch))
    require(before == joblib.hash(pipe), "state")
    return p, score


def parity(original, loaded, threshold):
    p, s = original
    q, t = loaded
    require(
        p.shape == q.shape
        and s.shape == t.shape
        and np.allclose(p, q, atol=1e-12, rtol=0)
        and np.allclose(s, t, atol=1e-12, rtol=0)
        and np.array_equal(s >= threshold, t >= threshold),
        "parity",
    )
    return dict(
        rows=len(p),
        max_absolute_difference=float(np.max(np.abs(p - q))),
        exact=bool(np.array_equal(p, q)),
        decision_matches=len(p),
    )


def prepare(folder, d, fold):
    """One fit per family. Only aggregate results leave the process."""
    train = fold.train_indices
    valid = fold.validation_indices
    require(
        fold.fold_id == 1
        and len(train) == b.FIT_ROWS
        and len(valid) >= 100
        and np.all(np.diff(train) > 0)
        and np.all(np.diff(valid) > 0)
        and not np.intersect1d(train, valid).size,
        "fold",
    )
    batch = d.predictors.iloc[valid[:100]]
    cohort = io.digest(train.astype(">u8").tobytes())
    refs, originals, times = {}, {}, {}
    for reg in REGISTRATIONS:
        key = reg.plan.family
        spec = c.ENGINEERING_MODELS[key]
        candidate = next(v for v in reg.plan.candidates if v.code == spec.code)
        params = dict(training.registered_parameters(reg)[spec.code])
        require(
            canonical(params) == canonical(b.parameters(key))
            and spec.threshold in reg.plan.thresholds
        )
        pipe = training.build_model_pipeline(key, reg.factory(candidate))
        require(canonical(pipe[1].get_params(deep=False)) == canonical(params))
        x, y = d.predictors.iloc[train], d.target.iloc[train]
        start = perf_counter()
        pipe.fit(x, y)
        del x, y
        fitted = perf_counter()
        b.fitted(pipe, key)
        originals[key] = _probabilities(pipe, batch)
        staged = perf_counter()
        refs[key] = _stage(folder, key, cohort, pipe)
        times[key] = dict(
            fit_seconds=fitted - start,
            stage_seconds=perf_counter() - staged,
            size=refs[key]["artifact"]["size"],
            code=spec.code,
            threshold=spec.threshold,
        )
        del pipe
    require(len({ref["mapping_sha256"] for ref in refs.values()}) == 1, "compatibility")
    raw = canonical(b.request(folder.name, cohort, refs))
    io.write_new(folder / "request.json", raw)
    sha = io.digest(raw)
    io.inventory(folder, b.MEMBERS)
    io.snapshot(folder / "request.json", io.JSON_LIMIT, sha=sha)
    for key, ref in refs.items():
        b.inspect_candidate(folder, key, folder.name, cohort, ref)
    io.complete(folder, sha)
    return sha, cohort, batch, originals, times


def compare(batch, originals, loaded, times):
    require(set(loaded) == set(originals) == set(times) == set(b.TYPES))
    results = {}
    for key, spec in c.ENGINEERING_MODELS.items():
        start = perf_counter()
        checked = parity(
            originals[key], _probabilities(loaded[key], batch), spec.threshold
        )
        results[key] = dict(
            **times[key], **checked, check_seconds=perf_counter() - start
        )
    return results
