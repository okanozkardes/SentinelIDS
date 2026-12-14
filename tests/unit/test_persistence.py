"""Benign synthetic TB2 fixtures only. No test partition, network or active reference."""

import json
import os
import shutil
import socket
import stat
import subprocess
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import joblib
import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from sklearn.pipeline import Pipeline

from sentinelids.app import artifacts as app
from sentinelids.core import bundles as b
from sentinelids.core import contracts as c
from sentinelids.core import integrity as io
from sentinelids.research import cli, dataset, protocol, publish

TRAIN = 160
WIDTH = 46


def synthetic():
    g = np.arange(TRAIN + 101)
    x = pd.DataFrame(
        {
            **{k: (g * (i + 1)) % 17 for i, k in enumerate(c.NUMERICAL_COLUMNS)},
            "proto": np.where(
                g >= TRAIN, "validation_only", np.where(g % 2, "udp", "tcp")
            ),
            "service": np.where(g % 2, "-", "http"),
            "state": np.take(["a", "b", "c"], g % 3),
        },
        columns=c.PREDICTOR_COLUMNS,
    )
    y = pd.Series((g % 7 < 3).astype(int), name="label")
    fold = protocol.ValidationFold(1, g[:TRAIN], g[TRAIN:])
    return SimpleNamespace(predictors=x, target=y), fold


def patch_profile(mp):
    mp.setattr(b, "FIT_ROWS", TRAIN)
    mp.setattr(b, "WIDTH", WIDTH)
    mp.setattr(b, "PURPOSE", "synthetic-test-only")
    mp.setattr(c, "TRAINING_DIGEST", "a" * 64)
    mp.setattr(c, "FOLD_DIGEST", "b" * 64)


@pytest.fixture(scope="module")
def original(tmp_path_factory):
    with pytest.MonkeyPatch.context() as mp:
        patch_profile(mp)
        mp.setattr(socket.socket, "connect", lambda *a: pytest.fail("network"))
        mp.setattr(dataset, "verify_dataset", lambda *a: pytest.fail("test access"))
        folder = publish.reserve(tmp_path_factory.mktemp("private"))
        return folder, publish.prepare(folder, *synthetic())


def approve(rig):
    path = rig.trust / rig.folder.name / "approval.json"
    path.parent.mkdir(parents=True)
    io.write_new(
        path,
        io.canonical(
            dict(
                format="sentinel-approval-v1",
                session=rig.folder.name,
                mode="fixture",
                reviewer="S-1-5-21-1234",
                request_sha256=rig.sha,
            )
        ),
    )
    path.chmod(stat.S_IREAD)
    return path


@pytest.fixture
def rig(original, tmp_path, monkeypatch):
    patch_profile(monkeypatch)
    source, (sha, cohort, batch, probs, times) = original
    checkout = tmp_path / "checkout"
    folder = checkout / "models" / "work" / source.name
    shutil.copytree(source, folder)
    trust = tmp_path / "outside"
    monkeypatch.setattr(app, "_trust", lambda mode: trust)
    monkeypatch.setattr(app, "_checkout", lambda: checkout)
    r = SimpleNamespace(
        folder=folder,
        trust=trust,
        sha=sha,
        cohort=cohort,
        batch=batch,
        probs=probs,
        times=times,
    )
    yield r
    for path in trust.glob("*/approval.json"):
        path.chmod(0o600)


def load(rig):
    return app.engineering_check(rig.folder.name, rig.sha, rig.cohort, mode="fixture")


def deny(rig, mp):
    spy = Mock(side_effect=AssertionError("deserialization attempted"))
    mp.setattr(joblib, "load", spy)
    with pytest.raises(io.Rejected) as err:
        load(rig)
    spy.assert_not_called()
    assert str(rig.folder) not in str(err.value)


def test_parity(rig, monkeypatch):
    assert not rig.trust.exists()
    approve(rig)
    monkeypatch.setattr(socket.socket, "connect", lambda *a: pytest.fail("network"))
    pipes = load(rig)
    results = publish.compare(rig.batch, rig.probs, pipes, rig.times)
    assert len(rig.batch) == 100 and rig.batch.index.tolist() == list(
        range(TRAIN, TRAIN + 100)
    )
    for key, pipe in pipes.items():
        assert results[key]["exact"] and results[key]["max_absolute_difference"] == 0
        assert results[key]["decision_matches"] == 100
        doc = io.parse((rig.folder / key / "manifest.json").read_bytes())
        assert doc["mapping"] == b.fitted(pipe, key)
        assert (
            doc["raw_schema"] == list(c.PREDICTOR_COLUMNS) and doc["release_id"] is None
        )
        assert doc["parameters"] == b.parameters(key)
        assert doc["threshold"] == c.ENGINEERING_MODELS[key].threshold
        matrix = pipe[0].transform(rig.batch)
        assert type(matrix) is csr_matrix and matrix[:, 39:41].nnz == 0
        raw = json.dumps(doc)
        assert all(
            s not in raw
            for s in (
                "validation_only",
                "predictions",
                "labels",
                "indices",
                str(rig.folder),
            )
        )
        print(key, results[key])


@pytest.mark.parametrize(
    "name",
    [
        "missing",
        "mutable",
        "self",
        "unknown",
        "truncated",
        "changed",
        "oversized",
        "wrong-pin",
        "marker",
        "incomplete",
        "extra",
        "nested-extra",
        "manifest",
        "request",
        "extra-ref",
        "hardlink",
        "dir",
        "cohort",
        "version",
        "reparse",
        "old-source",
        "writable-root-alias",
    ],
)
def test_preconditions(rig, name, monkeypatch):
    folder = rig.folder
    path = folder / "rf" / "pipeline.joblib"
    if name != "missing":
        approval = approve(rig)
    if name == "mutable":
        approval.chmod(0o600)
    if name == "self":
        shutil.move(str(approval), str(folder / "approval.json"))
    if name == "unknown":
        (folder / "lr").rename(folder / "other")
    if name == "truncated":
        path.write_bytes(path.read_bytes()[:-1])
    if name == "changed":
        data = bytearray(path.read_bytes())
        data[10] ^= 1
        path.write_bytes(data)
    if name == "oversized":
        monkeypatch.setattr(io, "MODEL_LIMIT", 100)
    if name == "wrong-pin":
        rig.sha = "0" * 64
    if name == "marker":
        (folder / "COMPLETE").write_bytes(b"0" * 64 + b"\n")
    if name == "incomplete":
        (folder / "COMPLETE").unlink()
    if name == "extra":
        (folder / "extra").touch()
    if name == "nested-extra":
        (folder / "dt" / "x").touch()
    if name == "manifest":
        (folder / "dt" / "manifest.json").write_bytes(b"{")
    if name == "request":
        (folder / "request.json").write_bytes(b"{}")
    if name == "extra-ref":
        (approval.parent / "other").touch()
    if name == "hardlink":
        os.link(path, rig.trust / "alias")
    if name == "dir":
        path.unlink()
        path.mkdir()
    if name == "cohort":
        rig.cohort = "f" * 64
    if name == "version":
        monkeypatch.setattr(joblib, "__version__", "0")
    if name == "reparse":
        real = Path.lstat

        def fake(p):
            if p == path.parent:
                return SimpleNamespace(
                    st_mode=stat.S_IFDIR,
                    st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                )
            return real(p)

        monkeypatch.setattr(Path, "lstat", fake)
    if name == "old-source":
        monkeypatch.setattr(b, "source_digest", lambda: "f" * 64)
    if name == "writable-root-alias":
        monkeypatch.setattr(app, "_trust", lambda mode: folder.parent)
    deny(rig, monkeypatch)


def test_symlink(rig, monkeypatch):
    approve(rig)
    p = rig.folder / "lr" / "pipeline.joblib"
    other = rig.trust / "model"
    p.rename(other)
    try:
        p.symlink_to(other)
    except OSError as error:
        if os.name == "nt" and error.winerror == 1314:
            pytest.skip("No symlink privilege")
        raise
    deny(rig, monkeypatch)


@pytest.mark.skipif(os.name != "nt", reason="NTFS junction requires Windows")
def test_junction(rig, monkeypatch):
    approve(rig)
    folder = rig.folder / "rf"
    target = rig.trust / "model"
    folder.rename(target)
    subprocess.run(
        ["cmd.exe", "/d", "/c", "mklink", "/J", str(folder), str(target)], check=True
    )
    try:
        deny(rig, monkeypatch)
    finally:
        folder.rmdir()


@pytest.mark.parametrize(
    "field",
    [
        "extra",
        "params",
        "threshold",
        "map",
        "schema",
        "code",
        "family",
        "env",
        "classes",
        "release",
        "serializer",
        "version",
        "duplicate",
        "bad-json",
        "numeric",
        "shape",
        "wrong-type",
        "width",
        "different-valid-map",
        "provenance",
    ],
)
def test_invalid_even_with_matching_hashes(rig, field, monkeypatch):
    path = rig.folder / "dt" / "manifest.json"
    doc = io.parse(path.read_bytes())
    if field == "extra":
        doc["new"] = 1
    if field == "params":
        doc["parameters"]["max_depth"] = 24
    if field == "threshold":
        doc["threshold"] = 0.5
    if field == "map":
        doc["mapping"][0]["raw_feature"] = "proto"
    if field == "schema":
        doc["raw_schema"].reverse()
    if field == "code":
        doc["code"] = "DT01"
    if field == "family":
        doc["family"] = "rf"
    if field == "env":
        doc["environment"]["versions"]["python"] = "0"
    if field == "classes":
        doc["classes"] = [1, 0]
    if field == "release":
        doc["release_id"] = "release"
    if field == "serializer":
        doc["artifact"]["compression"] = 1
    if field == "version":
        doc["format"] = "sentinel-candidate-v2"
    if field == "wrong-type":
        doc["parameters"]["min_samples_leaf"] = True
    if field == "width":
        doc["mapping"].pop()
    if field == "different-valid-map":
        doc["mapping"][-1].update(category="z", transformed_name="categorical__state_z")
    if field == "provenance":
        doc["development"]["run"] = "0" * 32
    data = io.canonical(doc)
    if field == "duplicate":
        data = b'{"seed":42,' + data[1:]
    if field == "bad-json":
        data = b"{"
    if field == "numeric":
        data = b'{"n":NaN}'
    if field == "shape":
        data = b'{"n":' + b"[" * 40 + b"]" * 40 + b"}"
    path.write_bytes(data)
    req = rig.folder / "request.json"
    request = io.parse(req.read_bytes())
    request["models"]["dt"] = b.reference(data, doc)
    req.write_bytes(io.canonical(request))
    rig.sha = io.digest(req.read_bytes())
    (rig.folder / "COMPLETE").write_text(rig.sha + "\n", newline="")
    approve(rig)
    deny(rig, monkeypatch)


@pytest.mark.parametrize(
    "value",
    [
        "..",
        "../dt",
        "/tmp",
        "C:\\x",
        "a:b",
        "lr.",
        "RF ",
        "",
        "a" * 33,
        "a" * 31,
        "A" * 32,
        None,
        True,
    ],
)
def test_session_identifiers(value, monkeypatch):
    spy = Mock()
    monkeypatch.setattr(joblib, "load", spy)
    with pytest.raises(io.Rejected):
        app.engineering_check(value, "a" * 64, "b" * 64, mode="fixture")
    with pytest.raises(io.Rejected, match="release-disabled"):
        app.load_approved("v1", value)
    spy.assert_not_called()


def test_snapshot(rig, monkeypatch):
    approve(rig)
    real = joblib.load
    paths = [rig.folder / k / "pipeline.joblib" for k in b.TYPES]
    expected = [p.read_bytes() for p in paths]

    def read(stream, *, mmap_mode):
        assert type(stream) is BytesIO and mmap_mode is None
        for path in paths:
            path.write_bytes(b"changed")
        assert stream.getvalue() == expected.pop(0)
        return real(stream, mmap_mode=None)

    monkeypatch.setattr(joblib, "load", read)
    assert len(load(rig)) == 3 and not expected


@pytest.mark.parametrize(
    "fault",
    [
        "type",
        "estimator",
        "classes",
        "features",
        "mapping",
        "scaler",
        "params",
        "encoder",
        "weights",
        "lr",
        "tree",
        "member",
        "count",
        "seed",
    ],
)
def test_postload(rig, monkeypatch, fault):
    approve(rig)
    real = joblib.load

    def altered(*args, **kw):
        p = real(*args, **kw)
        k = p[0].model_family
        if fault == "type":
            return {}
        if fault == "estimator":
            p.steps[1] = ("classifier", object())
        if fault == "classes":
            p[1].classes_ = np.array([0, 2])
        if fault == "features":
            p[1].n_features_in_ = 3
        if fault == "mapping":
            p[0].mapping_ = p[0].mapping_[::-1]
        if fault == "scaler":
            p[0].transformer_.named_transformers_["numerical"].scale_[0] = np.nan
        if fault == "params":
            p[1].random_state = 0
        if fault == "encoder":
            p[0].transformer_.named_transformers_[
                "categorical"
            ].handle_unknown = "error"
        if fault == "weights":
            p[1].coef_[0, 0] = np.inf
        if fault == "lr":
            p[1].n_iter_[0] = 2000
        if fault == "tree" and k == "dt":
            p[1].tree_ = None
        if fault == "member" and k == "rf":
            p[1].estimators_[0] = object()
        if fault == "count" and k == "rf":
            p[1].estimators_.pop()
        if fault == "seed" and k == "rf":
            p[1].estimators_[0].random_state = 0
        return p

    monkeypatch.setattr(joblib, "load", altered)
    with pytest.raises(io.Rejected):
        load(rig)


def test_redaction_and_benign_corruption(rig, monkeypatch):
    approve(rig)
    with pytest.raises(io.Rejected, match="deserialize"):
        app._deserialize({}, b"not a stream")
    monkeypatch.setattr(joblib, "load", Mock(side_effect=RuntimeError("private data")))
    with pytest.raises(io.Rejected, match="^deserialize$"):
        load(rig)


@pytest.mark.parametrize("threshold", [0.4, 0.5])
def test_threshold(threshold):
    def vector(s):
        return np.array([[1 - s, s]]), np.array([s])

    p = vector(threshold)
    assert not publish.parity(p, vector(threshold + 1e-13), threshold)["exact"]
    for s in (np.nextafter(threshold, 0), threshold + 1e-10, np.nan):
        with pytest.raises(io.Rejected):
            publish.parity(p, vector(s), threshold)


def test_collision(rig, monkeypatch):
    monkeypatch.setattr(publish, "uuid4", lambda: SimpleNamespace(hex=rig.folder.name))
    with pytest.raises(io.Rejected):
        publish.reserve(app._checkout())
    marker = rig.folder / "COMPLETE"
    content = marker.read_bytes()
    with pytest.raises(io.Rejected):
        io.complete(rig.folder, "0" * 64)
    with pytest.raises(io.Rejected):
        io.write_new(marker, b"bad")
    assert marker.read_bytes() == content


@pytest.mark.parametrize("action", ["write", "interrupt", "limit", "marker"])
def test_no_partial(tmp_path, monkeypatch, action):
    patch_profile(monkeypatch)
    folder = publish.reserve(tmp_path)
    if action == "limit":
        monkeypatch.setattr(io, "MODEL_LIMIT", 100)
    elif action == "marker":
        monkeypatch.setattr(os, "link", Mock(side_effect=OSError))
    else:
        monkeypatch.setattr(
            os,
            "fsync",
            Mock(side_effect=KeyboardInterrupt if action == "interrupt" else OSError),
        )
    with pytest.raises(KeyboardInterrupt if action == "interrupt" else io.Rejected):
        publish.prepare(folder, *synthetic())
    assert not (folder / "COMPLETE").exists()


def test_bad_preflight(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "_root", lambda: tmp_path)
    monkeypatch.setattr(Pipeline, "fit", lambda *a: pytest.fail("fit"))
    monkeypatch.setattr(dataset, "load_training_data", lambda *a: pytest.fail("data"))
    assert cli.main(["persistence-preflight"]) == 1
    assert cli.main(["persistence-preflight", "--root"]) == 2


def _fake_history(root, mp):
    """Minimal benign legacy records with test-local anchors for all three families."""
    from dataclasses import replace

    parent = root / "benchmarks" / "work" / "development"
    for reg in publish.REGISTRATIONS:
        k = reg.plan.family
        model = c.ENGINEERING_MODELS[k]
        folder = parent / model.run
        folder.mkdir(parents=True)
        payloads = {
            "metrics.csv": b"synthetic",
            "design.json": io.canonical(
                dict(
                    run_id=model.run,
                    family=k,
                    training_sha256=c.TRAINING_DIGEST,
                    membership_sha256=c.FOLD_DIGEST,
                    fold_seed=42,
                    environment={"versions": b.PINS},
                    parameters={model.code: b.parameters(k)},
                )
            ),
            "summary.json": io.canonical(
                dict(
                    comparisons=[{}] * 30,
                    provisional=dict(code=model.code, threshold=model.threshold),
                )
            ),
        }
        for candidate in reg.plan.candidates:
            for i in range(1, 6):
                payloads[f"{candidate.code}-fold{i}.json"] = io.canonical(
                    dict(
                        status="ok",
                        code=candidate.code,
                        fold_id=i,
                        measurements=[{}] * 5,
                    )
                )
        for name, raw in payloads.items():
            (folder / name).write_bytes(raw)
        manifest = io.canonical(
            dict(
                schema="development-v1",
                run_id=model.run,
                required_marker="COMPLETE",
                attempts=30,
                measurements=150,
                members={k: io.digest(v) for k, v in payloads.items()},
            )
        )
        (folder / "manifest.json").write_bytes(manifest)
        sha = io.digest(manifest)
        (folder / "COMPLETE").write_bytes((sha + "\n").encode())
        mp.setitem(c.ENGINEERING_MODELS, k, replace(model, ledger_sha256=sha))
    return parent


@pytest.mark.parametrize("family", ["lr", "dt", "rf"])
@pytest.mark.parametrize(
    "file", ["manifest.json", "COMPLETE", "summary.json", "metrics.csv"]
)
def test_ledger_gate(tmp_path, monkeypatch, family, file):
    parent = _fake_history(tmp_path, monkeypatch)
    monkeypatch.setattr(cli, "_root", lambda: tmp_path)
    monkeypatch.setattr(
        dataset, "load_training_data", lambda *a: pytest.fail("dataset")
    )
    assert cli.main(["persistence-preflight"]) == 0
    (parent / c.ENGINEERING_MODELS[family].run / file).write_bytes(b"changed")
    assert cli.main(["persistence-preflight"]) == 1


@pytest.mark.parametrize(
    "scenario",
    ["pass", "warning", "convergence", "decline", "changed-fold", "changed-data"],
)
def test_driver(tmp_path, monkeypatch, scenario, capsys):
    import runpy
    import warnings

    from sklearn.exceptions import ConvergenceWarning

    script = Path(__file__).parents[2] / "tools/block19_smoke.py"
    main = runpy.run_path(str(script))["main"]
    patch_profile(monkeypatch)
    monkeypatch.setattr(protocol, "TRAINING_SHA", c.TRAINING_DIGEST)
    monkeypatch.setattr(protocol, "MEMBERSHIP_SHA", c.FOLD_DIGEST)
    root = tmp_path / "repo"
    _fake_history(root, monkeypatch)
    data, fold = synthetic()
    data.dataset_sha256 = "0" * 64 if scenario == "changed-data" else c.TRAINING_DIGEST
    data.schema_version = c.SCHEMA_VERSION
    monkeypatch.setattr(app, "_checkout", lambda: root)
    monkeypatch.setattr(cli, "_root", lambda: root)
    monkeypatch.setattr(cli, "_SHAPE", data.predictors.shape)
    monkeypatch.setattr(cli, "_ATTACKS", int(data.target.sum()))
    monkeypatch.setattr(cli, "_group_inventory", lambda d: cli._GROUPS)
    monkeypatch.setattr(dataset, "load_training_data", lambda p: data)
    monkeypatch.setattr(
        dataset, "verify_dataset", lambda *a: pytest.fail("test access")
    )
    monkeypatch.setattr(socket.socket, "connect", lambda *a: pytest.fail("network"))
    monkeypatch.setattr(protocol, "build_validation_folds", lambda *a, **kw: (fold,))
    digest = "f" * 64 if scenario == "changed-fold" else c.FOLD_DIGEST
    monkeypatch.setattr(protocol, "summarize_folds", lambda *a: ((fold,), digest))
    trust = tmp_path / "control"
    monkeypatch.setattr(app, "_trust", lambda mode: trust)
    fits = []
    real = Pipeline.fit

    def audit(pipe, x, y):
        fits.append(pipe[0].model_family)
        assert x.index.tolist() == y.index.tolist() == list(range(TRAIN))
        if scenario in {"warning", "convergence"}:
            warnings.warn(
                "private value",
                ConvergenceWarning if scenario == "convergence" else UserWarning,
                stacklevel=1,
            )
        return real(pipe, x, y)

    monkeypatch.setattr(Pipeline, "fit", audit)

    def review(session, sha, mode):
        assert not trust.exists()
        if scenario == "decline":
            raise io.Rejected("approval")
        approve(
            SimpleNamespace(folder=root / "models/work" / session, trust=trust, sha=sha)
        )

    monkeypatch.setitem(main.__globals__, "_review", review)
    assert main(["fixture"]) == int(scenario != "pass")
    out = capsys.readouterr().out
    assert "private value" not in out and "validation_only" not in out
    (result,) = (root / "benchmarks/work/persistence").iterdir()
    if scenario == "pass":
        assert fits == ["lr", "dt", "rf"]
        report = (result / "result.json").read_bytes()
        assert (result / "COMPLETE").read_bytes() == (io.digest(report) + "\n").encode()
        assert all(row["exact"] for row in io.parse(report)["models"].values())
        (trust / result.name / "approval.json").chmod(0o600)
    else:
        assert not (result / "COMPLETE").exists()
        failure = io.parse((result / "failure.json").read_bytes())
        assert failure["status"] == "failed"
        if scenario.startswith("changed"):
            assert not fits
        if scenario in {"warning", "convergence"}:
            assert fits == ["lr"] and failure["category"] == scenario


def test_independent_permissions_required(rig, monkeypatch):
    path = approve(rig)
    path.chmod(0o600)
    doc = io.parse(path.read_bytes())
    path.write_bytes(io.canonical(dict(doc, mode="independent")))
    path.chmod(stat.S_IREAD)
    spy = Mock()
    monkeypatch.setattr(joblib, "load", spy)
    monkeypatch.setattr(
        subprocess, "run", Mock(return_value=SimpleNamespace(returncode=1))
    )
    with pytest.raises(io.Rejected, match="permissions"):
        app.engineering_check(rig.folder.name, rig.sha, rig.cohort, mode="independent")
    spy.assert_not_called()


@pytest.mark.parametrize(
    "bad",
    [
        b'{"x":1,"x":1}',
        b'{"x":Infinity}',
        b'{"x":1e999}',
        b'{"x":true }',
        b'{"x":9223372036854775808}',
        b'{"x":"' + b"a" * 257 + b'"}',
        b"a" * (io.JSON_LIMIT + 1),
        b"\xff",
    ],
)
def test_strict_json(bad):
    with pytest.raises(io.Rejected):
        io.parse(bad)


def test_bounded_before_open(tmp_path, monkeypatch):
    file = tmp_path / "example"
    file.write_bytes(b"x" * 100)
    assert io.snapshot(file, 100) == b"x" * 100
    monkeypatch.setattr(os, "open", lambda *a: pytest.fail("oversized open"))
    with pytest.raises(io.Rejected, match="size"):
        io.snapshot(file, 99)


def test_no_automatic_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "_checkout", lambda: tmp_path)
    monkeypatch.setattr(app, "_trust", lambda mode: tmp_path / "models")
    with pytest.raises(io.Rejected):
        app.engineering_check("b" * 32, "a" * 64, "e" * 64, mode="fixture")
    assert not list(tmp_path.iterdir())
