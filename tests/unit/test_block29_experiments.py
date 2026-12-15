"""No official partition is opened by these tests."""

import csv
import importlib.util
import io
from pathlib import Path

import pytest
from threadpoolctl import threadpool_limits

from sentinelids.core import integrity as fs
from sentinelids.research import benchmark as b
from sentinelids.research import benchmark_plan as p
from sentinelids.research import dataset

spec = importlib.util.spec_from_file_location("b29", Path(__file__).resolve().parents[2] / "tools/block29_experiments.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def raw_csv(change=None):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(dataset._COLUMNS)
    for i in range(2):
        row = {name: "1" for name in dataset._COLUMNS}
        row.update(id=str(i + 1), proto="tcp", service="-", state="FIN", attack_cat="Normal", label=str(i))
        if change and i == 1:
            row.update(change)
        writer.writerow([row[k] for k in dataset._COLUMNS])
    return stream.getvalue().encode()


def ref(raw):
    return dataset._Reference(len(raw), fs.digest(raw))


def test_parser_order_and_allowlist():
    raw = raw_csv()
    frame, y = g.parse_testing(raw, ref(raw), 2)
    assert tuple(frame.columns) == p.c.PREDICTOR_COLUMNS
    assert frame.index.equals(y.index) and y.tolist() == [0, 1]
    assert frame.service.tolist() == ["-", "-"]
    assert "label" not in frame and "attack_cat" not in frame and "id" not in frame


@pytest.mark.parametrize("change", [{"label": "2"}, {"dur": "NaN"}, {"dur": "1e999"}, {"dur": " 1"}, {"proto": ""}, {"service": "=bad"}, {"attack_cat": ""}])
def test_invalid_record(change):
    raw = raw_csv(change)
    with pytest.raises(ValueError):
        g.parse_testing(raw, ref(raw), 2)


@pytest.mark.parametrize("n", [1, 3])
def test_wrong_rows(n):
    raw = raw_csv()
    with pytest.raises(fs.Rejected):
        g.parse_testing(raw, ref(raw), n)


def test_wrong_digest():
    raw = raw_csv()
    with pytest.raises(fs.Rejected, match="testing-digest"):
        g.parse_testing(raw, dataset._Reference(len(raw), "0" * 64), 2)


def test_final_schedule():
    assert p.schedule(p.FINAL) == tuple((seed, model) for seed in range(42, 52) for model in ("lr", "dt", "rf"))


def test_final_identity_distinct_partition_positions(monkeypatch):
    # Identical position numbers in distinct partitions are not row overlap evidence.
    raw = raw_csv()
    frame, target = g.parse_testing(raw, ref(raw), 2)
    monkeypatch.setitem(p.FIT, p.FINAL, 2)
    monkeypatch.setitem(p.ROWS, p.FINAL, 2)
    data = b.Cohort(p.FINAL, frame.copy(), target.copy(), frame.copy(), target.copy(), {"fixture": True})
    ident = g.identity(data)
    assert ident["fit_positions"] == ident["query_positions"] and ident["rows"] == 2
    data.query.iloc[0, 0] = 2
    assert g.identity(data)["query_sha256"] != ident["query_sha256"]


def test_preflight_never_loads_final(monkeypatch, tmp_path):
    monkeypatch.setattr(g, "gate", lambda *a: (tmp_path, {}, {}))
    monkeypatch.setattr(g, "cohort", lambda *a: pytest.fail("data read"))
    assert g.main(["preflight", "0" * 64]) == 0
    assert not list(tmp_path.iterdir())


def test_existing_run_blocks(monkeypatch, tmp_path):
    monkeypatch.setattr(g, "gate", lambda *a: (tmp_path, {}, {}))
    monkeypatch.setattr(g, "cohort", lambda *a: pytest.fail("data read"))
    (tmp_path / g.FINAL_DIR).mkdir()
    assert g.main(["run", "0" * 64]) == 1


def test_confirmation_blocks(monkeypatch, tmp_path):
    monkeypatch.setattr(g, "gate", lambda *a: (tmp_path, {}, {}))
    monkeypatch.setattr(g, "cohort", lambda *a: pytest.fail("data read"))
    monkeypatch.setattr("builtins.input", lambda _: "wrong")
    assert g.main(["run", "0" * 64]) == 1
    assert not list(tmp_path.iterdir())


def test_failed_gate_blocks(monkeypatch, tmp_path):
    def reject(*args):
        raise fs.Rejected("freeze")
    monkeypatch.setattr(g, "gate", reject)
    monkeypatch.setattr(g, "cohort", lambda *a: pytest.fail("data read"))
    assert g.main(["run", "0" * 64]) == 1


def test_failure_preserved(monkeypatch, tmp_path):
    monkeypatch.setattr(p, "hardware", lambda: {"pools": []})
    monkeypatch.setattr(b, "startup", lambda: 0.01)
    def reject():
        raise fs.Rejected("synthetic error")
    with pytest.raises(fs.Rejected):
        g.execute(tmp_path, p.FIXTURE, {}, reject, "0" * 64, lambda: pytest.fail("postflight"))
    record = fs.parse((tmp_path / "INCOMPLETE.json").read_bytes())
    assert record["completed"] == 0 and record["planned"] == 3 and record["stage"] == "cohort"
    assert not (tmp_path / "COMPLETE").exists()


def test_real_synthetic_runner_and_readback(tmp_path):
    # Requires the project pins; exercises LR, DT, RF and actual bounded SHAP.
    with threadpool_limits(limits=1):
        proposal = p.checked_proposal()
        sha = g.execute(tmp_path, p.FIXTURE, proposal, b.fixture, "0" * 64, lambda: None)
        design = fs.parse((tmp_path / "design.json").read_bytes())
        records = g.readback(tmp_path, design, proposal, sha, sealed=True)
    assert len(records) == 3 and design["academic_freeze"] is None
    assert [r["spec"]["family"] for r in records] == ["lr", "dt", "rf"]
    assert all(sum(r["measurement"]["metrics"]["counts"].values()) == 1000 for r in records)
    assert records[-1]["measurement"]["global"]["effective"] == 100
    assert not list(tmp_path.glob("*.joblib"))
    (tmp_path / "a001.json").write_bytes(b"tampered")
    with pytest.raises(fs.Rejected):
        g.readback(tmp_path, design, proposal, sha, sealed=True)


@pytest.mark.parametrize("fail_at", [None, 2])
def test_thirty_cell_ledger_without_real_data(monkeypatch, tmp_path, fail_at):
    raw = raw_csv()
    frame, target = g.parse_testing(raw, ref(raw), 2)
    monkeypatch.setitem(p.FIT, p.FINAL, 2)
    monkeypatch.setitem(p.ROWS, p.FINAL, 2)
    data = b.Cohort(p.FINAL, frame.copy(), target.copy(), frame.copy(), target.copy(), {"fixture": True})
    models = {family: dict(candidate=code, threshold=cut, grid={code: {}})
              for family, code, cut in zip(p.FAMILIES, ("LR02", "DT02", "RF03"), (0.5, 0.4, 0.5), strict=True)}
    proposal = dict(models=models)
    monkeypatch.setattr(p, "hardware", lambda: {"pools": []})
    monkeypatch.setattr(p, "pools", lambda: [])
    monkeypatch.setattr(b, "startup", lambda: 0.01)
    calls = []

    def measured(data, spec, progress):
        calls.append((spec["seed"], spec["family"]))
        if len(calls) == fail_at:
            progress["stage"] = "fit"
            raise fs.Rejected("fixture-stop")
        timing = dict(transform_s=0.01, prediction_s=0.01, total_s=0.04, rows_per_s=50.0)
        counts = g.metrics.Counts(tp=1, tn=1, fp=0, fn=0)
        z = g.metrics.Measurement(spec["threshold"], counts, 1.0)
        progress.update(stage="measured", width=42, fit_s=0.01, model_bytes=100,
                        decisions_sha256="a" * 64, first=timing, warm=[timing] * 3,
                        metrics=dict(counts=dict(tp=1, tn=1, fp=0, fn=0), values=z.values(), undefined=z.reasons()),
                        rss=dict(peak_bytes=None, method="unavailable: no validated process high-water counter"))
        if spec["family"] == "rf":
            def explanation(local):
                keys = g.ledger.explanations._selection(range(2), local, 0 if local else 100)
                return dict(eligible=2, requested=1 if local else 100, effective=len(keys),
                            positions_sha256=fs.digest(fs.canonical(dict(keys=list(keys)))),
                            attack_column=1, groups=42, seconds=0.01, grouped_error=0.0,
                            transformed_error=0.0, parity_error=0.0)
            progress["local"] = [explanation(True)] * 4
            progress["global"] = explanation(False)

    monkeypatch.setattr(g, "measure", measured)
    if fail_at is not None:
        with pytest.raises(fs.Rejected, match="fixture-stop"):
            g.execute(tmp_path, p.FINAL, proposal, lambda: data, "0" * 64, lambda: None)
        assert len(calls) == 2 and (tmp_path / "a001.json").exists()
        assert not (tmp_path / "a002.json").exists() and not (tmp_path / "COMPLETE").exists()
        incomplete = fs.parse((tmp_path / "INCOMPLETE.json").read_bytes())
        assert incomplete["completed"] == 1 and incomplete["planned"] == 30
        assert incomplete["attempt"] == "a002" and incomplete["measurement"]["stage"] == "fit"
    else:
        sha = g.execute(tmp_path, p.FINAL, proposal, lambda: data, "0" * 64, lambda: None)
        design = fs.parse((tmp_path / "design.json").read_bytes())
        records = g.readback(tmp_path, design, proposal, sha, sealed=True)
        assert len(records) == 30 and calls == list(p.schedule(p.FINAL))
        assert len((tmp_path / "measurements.csv").read_text().splitlines()) == 91
