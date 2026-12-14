"""RF command with a temporary synthetic training file and real pinned preflight."""

import csv
import hashlib
import json
import warnings
from dataclasses import replace
from pathlib import Path

import pytest
import test_development_cli as shared
from sklearn.pipeline import Pipeline

from sentinelids.research import cli, dataset, protocol, results, training

synthetic_checkout = shared.checkout


@pytest.fixture
def rf_root(synthetic_checkout, monkeypatch):
    monkeypatch.setattr(cli, "_GROUPS", (12, 12, 12, 12))
    monkeypatch.setattr(
        dataset, "verify_dataset", lambda *a, **k: pytest.fail("test access")
    )
    return synthetic_checkout


def test_complete_rf_run(rf_root, monkeypatch, capsys):
    opened = []
    original = Path.open

    def watch(self, *args, **kw):
        if self.is_relative_to(rf_root / "data"):
            opened.append(self.relative_to(rf_root).as_posix())
            assert opened[-1] in (dataset._MANIFEST, dataset._FILES["training"])
        return original(self, *args, **kw)

    monkeypatch.setattr(Path, "open", watch)
    assert cli.main(["develop-rf"]) == 0
    assert opened == [dataset._MANIFEST, dataset._FILES["training"]]
    out = capsys.readouterr().out
    assert out.count("OK 5/5") == out.count("trees across successful folds") == 6
    assert out.count("min/max/total") == 18 and "exit=0" in out
    run = shared._directory(rf_root)
    manifest = shared._read(run / "manifest.json")
    assert run.name == manifest["run_id"] and run.name in out
    assert manifest["attempts"] == 30 and manifest["measurements"] == 150
    assert (run / "COMPLETE").read_bytes() == (
        hashlib.sha256((run / "manifest.json").read_bytes()).hexdigest() + "\n"
    ).encode()
    design = shared._read(run / "design.json")
    assert (
        design["family"] == "rf" and design["threads"] == design["parallel_fits"] == 1
    )
    assert design["membership_sha256"] == protocol.MEMBERSHIP_SHA
    assert design["training_sha256"] == protocol.TRAINING_SHA
    assert (
        design["environment"]["baseline"] == "0b0ab84a8dde622bad0749c0efc6ee11075e91df"
    )
    assert design["environment"]["versions"] == cli._VERSIONS
    assert design["parameters"] == {
        c.code: dict(c.settings) for c in protocol.RF.candidates
    }
    names = {f"RF0{i}-fold{j}.json" for i in range(1, 7) for j in range(1, 6)}
    expected = names | {"metrics.csv", "summary.json", "design.json"}
    assert set(manifest["members"]) == expected
    assert {f.name for f in run.iterdir()} == expected | {"manifest.json", "COMPLETE"}
    for name, digest in manifest["members"].items():
        raw = (run / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        assert not any(
            s in raw
            for s in (
                b"PrivateValue",
                b"p__",
                b"group_ids",
                b"indices",
                b"probabilities",
                b"children_left",
                b"estimators_",
                b"classes_",
            )
        )
        if name in names:
            a = json.loads(raw, parse_constant=pytest.fail)
            assert a["status"] == "ok" and a["iterations"] is None and "tree" not in a
            assert a["undefined"]["iterations"] == a["convergence"] == "not_applicable"
            assert len(a["measurements"]) == 5
            c = protocol.RF.candidates[int(a["code"][-1]) - 1]
            assert a["params"] == dict(c.settings)
            f = design["folds"][a["fold_id"] - 1]
            protocol.validate_forest(
                protocol.ForestDiagnostics(**a["forest"]), c, f["train_rows"]
            )
            assert (
                a["validation_rows_per_second"]
                == f["validation_rows"] / a["score_seconds"]
            )
    with (run / "metrics.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    assert (
        len(rows)
        == len({(r["code"], r["fold_id"], r["threshold"]) for r in rows})
        == 150
    )
    summary = shared._read(run / "summary.json")
    assert len(summary["comparisons"]) == 30
    chosen = summary["provisional"]
    assert chosen in summary["comparisons"]
    code = chosen["code"]
    settings = design["parameters"][code]
    assert (
        f"{code} n_estimators={settings['n_estimators']} max_depth={settings['max_depth']} class_weight={settings['class_weight']} threshold={chosen['threshold']}"
        in out
    )


@pytest.mark.parametrize(
    "args", [["--seed", "42"], ["--n-jobs", "2"], ["develop-lr"], ["--test"]]
)
def test_reject_overrides(args, monkeypatch):
    monkeypatch.setattr(cli, "_root", lambda: pytest.fail("root"))
    assert cli.main(["develop-rf", *args]) == 2


@pytest.mark.parametrize(
    "case,stage",
    [
        ("version", "environment"),
        ("api", "environment"),
        ("groups", "training"),
        ("sha", "training"),
        ("folds", "folds"),
    ],
)
def test_preflight(rf_root, monkeypatch, case, stage, capsys):
    if stage == "environment":
        monkeypatch.setattr(
            dataset, "load_training_data", lambda *a: pytest.fail("early read")
        )
    if case == "version":
        monkeypatch.setitem(cli._VERSIONS, "joblib", "invalid")
    elif case == "api":
        monkeypatch.setattr(training, "RandomForestClassifier", lambda **kw: None)
    elif case == "groups":
        monkeypatch.setattr(cli, "_GROUPS", (12, 12, 12, 11))
    elif case == "sha":
        monkeypatch.setattr(protocol, "TRAINING_SHA", "0" * 64)
    else:
        monkeypatch.setattr(protocol, "MEMBERSHIP_SHA", "0" * 64)
    monkeypatch.setattr(Pipeline, "fit", lambda *a: pytest.fail("fit"))
    assert cli.main(["develop-rf"]) == 1
    run = shared._directory(rf_root)
    assert list(run.iterdir()) == [run / "failure.json"]
    assert shared._read(run / "failure.json")["stage"] == stage
    assert "PROVISIONAL" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "case", ["interrupted", "corrupt", "metadata", "duplicate", "failed", "marker"]
)
def test_preserve_incomplete(rf_root, monkeypatch, case, capsys):
    evaluate, fit, write = training.evaluate_folds, Pipeline.fit, results._write
    calls = []

    def inject(*args, **kw):
        for i, a in enumerate(evaluate(*args, **kw)):
            if i == 0 and case == "metadata":
                a = replace(a, forest=replace(a.forest, total_nodes=1))
            yield a
            if i == 0:
                if case == "interrupted":
                    raise KeyboardInterrupt
                if case == "corrupt":
                    (shared._directory(rf_root) / "RF01-fold1.json").write_bytes(b"bad")
                if case == "duplicate":
                    yield a

    def fail(self, x, y):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("SECRET")
        fit(self, x, y)
        if len(calls) == 2:
            self[1].estimators_.pop()
        if len(calls) == 3:
            warnings.warn("SECRET", UserWarning)
        return self

    if case == "failed":
        monkeypatch.setattr(Pipeline, "fit", fail)
    if case == "marker":
        monkeypatch.setattr(
            results,
            "_write",
            lambda path, data: write(path, b"bad" if path.name == "COMPLETE" else data),
        )
    else:
        monkeypatch.setattr(protocol, "select", lambda *a: pytest.fail("ranked"))
    monkeypatch.setattr(training, "evaluate_folds", inject)
    assert cli.main(["develop-rf"]) == 1
    run = shared._directory(rf_root)
    failure = shared._read(run / "failure.json")
    out = capsys.readouterr().out
    assert "SECRET" not in out and "PROVISIONAL" not in out
    assert not (run / "COMPLETE").exists()
    if case != "marker":
        assert not (run / "summary.json").exists()
    if case == "interrupted":
        assert failure["stage"] == "interrupted" and failure["attempts"] == 1
        assert (run / "RF01-fold1.json").is_file()
    if case == "failed":
        assert len(calls) == 30
        assert failure["failures"] == [["RF01", 1, "fit"], ["RF01", 2, "forest"]]
        for j in (1, 2):
            a = shared._read(run / f"RF01-fold{j}.json")
            assert "forest" not in a and not a["measurements"]
        assert shared._read(run / "RF01-fold3.json")["warnings"] == [
            ["UserWarning", training.WARNING_TEXT["UserWarning"]]
        ]
        assert not any(b"SECRET" in file.read_bytes() for file in run.iterdir())
