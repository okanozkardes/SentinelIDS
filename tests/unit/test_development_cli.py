"""Exercise the production composition with a private temporary synthetic inventory."""

import csv
import hashlib
import json
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from sklearn.exceptions import ConvergenceWarning
from sklearn.pipeline import Pipeline

from sentinelids.core.contracts import RAW_COLUMNS
from sentinelids.research import cli, dataset, protocol, results, training


@pytest.fixture
def checkout(tmp_path, monkeypatch, development):
    path = tmp_path / dataset._FILES["training"]
    path.parent.mkdir(parents=True)
    with path.open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(RAW_COLUMNS)
        for i, row in enumerate(
            development.predictors.itertuples(index=False, name=None)
        ):
            w.writerow([i, *row, "PrivateValue", i % 2])
    manifest = tmp_path / dataset._MANIFEST
    manifest.parent.mkdir()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with manifest.open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(dataset._MANIFEST_HEADER)
        w.writerow(
            [
                dataset._FILES["training"],
                path.stat().st_size,
                "SHA256",
                digest,
                "2026-12-13T00:00:00Z",
            ]
        )
        w.writerow(
            [dataset._FILES["testing"], 1, "SHA256", "a" * 64, "2026-12-13T00:00:00Z"]
        )
    monkeypatch.setitem(dataset._EXPECTED_ROWS, "training", 24)
    d = dataset.load_training_data(tmp_path)
    folds = protocol.build_validation_folds(d)
    monkeypatch.setattr(cli, "_root", lambda: tmp_path)
    monkeypatch.setattr(cli, "_SHAPE", (24, 42))
    monkeypatch.setattr(cli, "_ATTACKS", 12)
    monkeypatch.setattr(protocol, "TRAINING_SHA", digest)
    monkeypatch.setattr(
        protocol, "MEMBERSHIP_SHA", protocol.summarize_folds(d, folds)[1]
    )
    monkeypatch.setattr(
        dataset, "verify_dataset", lambda *a, **kw: pytest.fail("Forbidden verifier")
    )
    return tmp_path


def _directory(root):
    paths = list((root / "benchmarks/work/development").iterdir())
    assert len(paths) == 1
    return paths[0]


def _read(path):
    return json.loads(path.read_bytes(), parse_constant=pytest.fail)


def test_command_complete_training_only(checkout, monkeypatch, capsys):
    opened = []
    original = Path.open

    def watch(self, *args, **kwargs):
        if self.is_relative_to(checkout / "data"):
            opened.append(self.relative_to(checkout).as_posix())
            assert opened[-1] in (dataset._MANIFEST, dataset._FILES["training"])
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", watch)
    assert cli.main(["develop-lr"]) == 0
    assert opened == [dataset._MANIFEST, dataset._FILES["training"]]
    out = capsys.readouterr().out
    assert out.count("OK 5/5") == 6 and "PROVISIONAL" in out and "exit=0" in out
    run = _directory(checkout)
    manifest = _read(run / "manifest.json")
    assert (run / "COMPLETE").read_text().strip() == hashlib.sha256(
        (run / "manifest.json").read_bytes()
    ).hexdigest()
    assert manifest["attempts"] == 30 and manifest["measurements"] == 150
    assert set(manifest["members"]) == {p.name for p in run.iterdir()} - {
        "manifest.json",
        "COMPLETE",
    }
    assert len(list(run.glob("LR*-fold*.json"))) == 30
    for name, h in manifest["members"].items():
        raw = (run / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == h
        for secret in (
            b"PrivateValue",
            b"p__",
            b"validation_indices",
            b"group_ids",
            b"probabilities",
        ):
            assert secret not in raw
        if name.endswith(".json"):
            _read(run / name)
    design = _read(run / "design.json")
    assert design["parameters"]["LR04"]["class_weight"] == "balanced"
    assert (
        design["threads"] == 1
        and design["membership_sha256"] == protocol.MEMBERSHIP_SHA
    )
    assert design["environment"]["versions"] == cli._VERSIONS
    record = _read(run / "LR01-fold1.json")
    assert record["convergence"] == "passed"
    assert (
        record["validation_rows_per_second"]
        == design["folds"][0]["validation_rows"] / record["score_seconds"]
    )
    summary = _read(run / "summary.json")
    assert (
        len(summary["comparisons"]) == 30 and summary["provisional"]["code"] == "LR01"
    )
    assert summary["provisional"]["threshold"] == 0.5
    last = summary["comparisons"][-1]
    assert (
        last["pooled"]["precision"] is None
        and last["undefined"]["precision"] == "zero_denominator"
    )
    assert last["fold_statistics"]["precision"]["reason"] == "no_defined_folds"
    with (run / "metrics.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert (
        len(rows)
        == len({(r["code"], r["fold_id"], r["threshold"]) for r in rows})
        == 150
    )
    assert rows[-1]["precision"] == "" and "zero_denominator" in rows[-1]["undefined"]


@pytest.mark.parametrize(
    "args", [[], ["develop-dt"], ["test"], ["refit"], ["develop-lr", "--root", "other"]]
)
def test_no_other_entry_points(args, monkeypatch):
    monkeypatch.setattr(cli, "_root", lambda: pytest.fail("root"))
    assert cli.main(args) == 2


def test_wrong_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["develop-lr"]) == 1 and not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "case,stage",
    [
        ("api", "environment"),
        ("version", "environment"),
        ("sha", "training"),
        ("membership", "folds"),
        ("counts", "training"),
        ("shape", "training"),
        ("schema", "training"),
        ("alignment", "folds"),
        ("no_loader", "training"),
    ],
)
def test_gate_stops_before_fit(checkout, monkeypatch, case, stage, capsys):
    if case in ("api", "version"):
        monkeypatch.setattr(
            dataset, "load_training_data", lambda *a: pytest.fail("early data read")
        )
        if case == "version":
            monkeypatch.setitem(cli._VERSIONS, "numpy", "invalid")
        else:
            monkeypatch.setattr(training, "LogisticRegression", lambda **kw: None)
    elif case == "sha":
        monkeypatch.setattr(protocol, "TRAINING_SHA", "b" * 64)
    elif case == "membership":
        monkeypatch.setattr(protocol, "MEMBERSHIP_SHA", "b" * 64)
    elif case == "counts":
        monkeypatch.setattr(cli, "_ATTACKS", 11)
    elif case == "shape":
        monkeypatch.setattr(cli, "_SHAPE", (24, 41))
    elif case == "no_loader":

        def stop(root):
            raise ValueError("SECRET")

        monkeypatch.setattr(dataset, "load_training_data", stop)
    else:
        d = dataset.load_training_data(checkout)
        broken = (
            replace(d, target=d.target[::-1])
            if case == "alignment"
            else replace(d, schema_version="2")
        )
        monkeypatch.setattr(dataset, "load_training_data", lambda root: broken)
    monkeypatch.setattr(Pipeline, "fit", lambda *a: pytest.fail("fit"))
    assert cli.main(["develop-lr"]) == 1
    run = _directory(checkout)
    assert _read(run / "failure.json")["stage"] == stage
    assert list(run.iterdir()) == [run / "failure.json"]
    out = capsys.readouterr().out
    assert "SECRET" not in out and "PROVISIONAL" not in out and "exit=1" in out


def test_independent_failures_never_ranked(checkout, monkeypatch, capsys):
    original = Pipeline.fit
    calls = []

    def fail_some(self, x, y):
        calls.append((self[1].alpha, self[1].class_weight))
        if len(calls) == 1:
            raise RuntimeError("SECRET")
        original(self, x, y)
        if len(calls) == 2:
            warnings.warn("SECRET", ConvergenceWarning)
        if len(calls) == 3:
            self[1].n_iter_[0] = 2000
        return self

    monkeypatch.setattr(Pipeline, "fit", fail_some)
    monkeypatch.setattr(protocol, "select", lambda *a: pytest.fail("ranked"))
    assert cli.main(["develop-lr"]) == 1
    run = _directory(checkout)
    assert len(calls) == len(list(run.glob("LR*-fold*.json"))) == 30
    fail = _read(run / "failure.json")
    assert fail["failures"] == [
        ["LR01", 1, "fit"],
        ["LR01", 2, "convergence"],
        ["LR01", 3, "budget"],
    ]
    assert _read(run / "LR06-fold5.json")["status"] == "ok"
    assert not (run / "COMPLETE").exists() and not (run / "summary.json").exists()
    assert not any(b"SECRET" in p.read_bytes() for p in run.iterdir())
    out = capsys.readouterr().out
    assert "ConvergenceWarning" in out and "INCOMPLETE 2/5" in out
    assert "PROVISIONAL" not in out and "SECRET" not in out


def test_interrupted_keeps_attempt(checkout, monkeypatch):
    orig = training.evaluate_folds

    def stop(*args, **kw):
        it = orig(*args, **kw)
        try:
            yield next(it)
        finally:
            it.close()
        raise KeyboardInterrupt

    monkeypatch.setattr(training, "evaluate_folds", stop)
    assert cli.main(["develop-lr"]) == 1
    run = _directory(checkout)
    assert (run / "LR01-fold1.json").exists()
    assert _read(run / "failure.json")["stage"] == "interrupted"
    assert not (run / "COMPLETE").exists()


@pytest.mark.parametrize(
    "case", ["collision", "missing", "corrupt", "infinite", "warning", "io"]
)
def test_refuse_invalid_publication(checkout, monkeypatch, case):
    orig = training.evaluate_folds

    def inject(*args, **kw):
        for i, a in enumerate(orig(*args, **kw)):
            run = _directory(checkout)
            if case == "missing":
                return
            if i == 0:
                if case == "collision":
                    (run / "LR01-fold1.json").write_text("keep")
                if case == "infinite":
                    a = replace(a, fit_seconds=np.inf)
                if case == "warning":
                    a = replace(a, warnings=(("UserWarning", "SECRET"),))
            yield a
            if i == 0 and case == "corrupt":
                (run / "LR01-fold1.json").write_text("changed")

    if case == "io":
        write = results._write

        def reject(path, data):
            if path.name == "metrics.csv":
                raise OSError
            write(path, data)

        monkeypatch.setattr(results, "_write", reject)
    monkeypatch.setattr(training, "evaluate_folds", inject)
    assert cli.main(["develop-lr"]) == 1
    run = _directory(checkout)
    assert (run / "failure.json").exists() and not (run / "COMPLETE").exists()
    if case == "collision":
        assert (run / "LR01-fold1.json").read_text() == "keep"
    assert not any(b"SECRET" in p.read_bytes() for p in run.iterdir())


def test_run_collision(tmp_path, monkeypatch):
    run = results.Run(tmp_path)
    token = results.uuid4()
    run.path.rename(run.path.with_name(token.hex))
    monkeypatch.setattr(results, "uuid4", lambda: token)
    with pytest.raises(FileExistsError):
        results.Run(tmp_path)


@pytest.mark.parametrize("method", ["is_symlink", "is_junction"])
def test_refuse_links(tmp_path, monkeypatch, method):
    old = getattr(Path, method)
    monkeypatch.setattr(Path, method, lambda p: p == tmp_path / "benchmarks" or old(p))
    with pytest.raises(OSError):
        results.Run(tmp_path)


@pytest.mark.parametrize("bad", [np.inf, -np.inf, np.nan])
def test_strict_json(bad):
    with pytest.raises(ValueError):
        results._json({"nested": [bad]})
