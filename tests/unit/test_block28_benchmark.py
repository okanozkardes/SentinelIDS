"""Block 28. All generated data, trust material and run roots are test-only."""

import copy
import io
import shutil
import warnings
from dataclasses import replace
from types import SimpleNamespace

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.exceptions import ConvergenceWarning

from sentinelids.core import contracts as c
from sentinelids.core import integrity as fs
from sentinelids.core import metrics
from sentinelids.research import benchmark as b
from sentinelids.research import benchmark_ledger as l
from sentinelids.research import benchmark_plan as p
from sentinelids.research import cli, dataset


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    root = tmp_path_factory.mktemp("b28")
    run, sha, records = l.execute(root, p.FIXTURE)
    design, read = l.verify(root, run, sha, p.FIXTURE)
    assert records == read
    return root, run, sha, design, records


def test_fixture_real_matched_fits(measured):
    root, run, sha, design, records = measured
    assert design["startup_s"] > 0 and design["identity"]["rows"] == 1000
    assert design["identity"]["fit_rows"] == 512 and design["role"] == p.FIXTURE
    assert [a["spec"]["code"] for a in records] == ["LR02", "DT02", "RF03"]
    for a in records:
        m = a["measurement"]
        counts = m["metrics"]["counts"]
        assert sum(counts.values()) == 1000 and a["cohort"] == design["cohort"]
        assert counts["tp"] + counts["fn"] == int(b.fixture().truth.sum())
        assert m["fit_s"] > 0 and m["model_bytes"] > 0 and len(m["warm"]) == 3
        assert all(t["rows_per_s"] == 1000 / t["total_s"] for t in m["warm"])
    assert (
        "local" not in records[0]["measurement"]
        and "global" not in records[1]["measurement"]
    )
    rf = records[2]["measurement"]
    assert len(rf["local"]) == 4 and rf["global"]["effective"] == 100
    assert rf["global"]["eligible"] == 1000 and rf["global"]["groups"] == 42
    assert (
        rf["global"]["parity_error"] <= 1e-12 and rf["global"]["grouped_error"] <= 1e-6
    )
    folder = l.store(root) / run
    assert len((folder / "measurements.csv").read_text().splitlines()) == 10
    assert not list(folder.glob("*.joblib"))
    assert not any(b'"scores":' in file.read_bytes() for file in folder.iterdir())
    with pytest.raises(fs.Rejected):
        l.verify(root, run, sha, p.BASELINE)


def test_plan_and_schedule():
    q = p.checked_proposal()
    assert q["state"] == "proposed" and q["latency_targets_ms"] is None
    assert q["release_seed"] == 42 and q["data"]["testing"] is None
    assert q["seeds"] == list(range(42, 52))
    assert p.schedule(p.FINAL) == tuple(
        (s, k) for s in range(42, 52) for k in ("lr", "dt", "rf")
    )
    assert len(q["feature_policy"]["ordered"]) == 42
    for family in p.FAMILIES:
        spec = p.model_spec(family, 51, q["models"])
        assert spec["parameters"]["random_state"] == 51
        pipe = b.pipeline(spec)
        assert (
            pipe[1].get_params(False) == spec["parameters"]
            and pipe[0] is not b.pipeline(spec)[0]
        )


@pytest.mark.parametrize(
    "key,value",
    [
        ("threshold", 0.4),
        ("seed", 52),
        ("seed", True),
        ("code", "RF01"),
        ("family", "dt"),
        ("parameters", {}),
    ],
)
def test_spec_drift(key, value):
    spec = p.model_spec("rf", 42, p.registry())
    with pytest.raises((fs.Rejected, KeyError)):
        b.pipeline(spec | {key: value})


@pytest.mark.parametrize(
    "key,value",
    [
        ("state", "frozen"),
        ("release_seed", True),
        ("seeds", [42]),
        ("extra", 1),
        ("source_sha256", "c" * 64),
    ],
)
def test_proposal_tamper(monkeypatch, key, value):
    original = p.proposal()
    monkeypatch.setattr(p, "proposal", lambda: original | {key: value})
    with pytest.raises(fs.Rejected):
        p.checked_proposal()


@pytest.mark.parametrize("role", [p.FINAL, "development", "validation", "upload", None])
def test_forbidden_role_has_no_io(monkeypatch, tmp_path, role):
    monkeypatch.setattr(l, "store", lambda *a: pytest.fail("storage"))
    monkeypatch.setattr(dataset, "_open_file", lambda *a: pytest.fail("partition"))
    with pytest.raises(fs.Rejected):
        l.execute(tmp_path, role)
    assert cli.main(["benchmark-final"]) == 2
    assert cli.main(["benchmark-baseline", "--input", "anything"]) == 2


def manifest(root):
    entries = {k: str(i + 1) * 64 for i, k in enumerate(dataset._FILES)}
    entries["training"] = c.TRAINING_DIGEST
    data = ",".join(dataset._MANIFEST_HEADER) + "\n"
    for role, path in dataset._FILES.items():
        data += f"{path},10,SHA256,{entries[role]},2026-12-13T00:00:00Z\n"
    file = root / dataset._MANIFEST
    file.parent.mkdir(parents=True)
    file.write_bytes(data.encode())
    return [fs.digest(data.encode()), entries["training"], entries["testing"]]


def test_inventory_only(tmp_path, monkeypatch):
    pins = manifest(tmp_path)
    original = fs.snapshot

    def guard(path, *args, **kwargs):
        assert path == tmp_path / dataset._MANIFEST
        return original(path, *args, **kwargs)

    monkeypatch.setattr(fs, "snapshot", guard)
    monkeypatch.setattr(dataset, "_open_file", lambda *a: pytest.fail("no partitions"))
    assert l.dispatch(tmp_path, ["benchmark-pins", *pins]) == 0
    for i in range(3):
        bad = pins.copy()
        bad[i] = "0" * 64
        with pytest.raises(fs.Rejected):
            l.dispatch(tmp_path, ["benchmark-pins", *bad])
    with (tmp_path / dataset._MANIFEST).open("ab") as file:
        file.write(b"unexpected\n")
    with pytest.raises(dataset.VerificationError):
        p.inventory(tmp_path)


def test_real_training_loader_stops_on_wrong_training_before_fit(tmp_path, monkeypatch):
    manifest(tmp_path)
    path = tmp_path / dataset._FILES["training"]
    path.parent.mkdir(parents=True)
    path.write_bytes(b"fixture")
    calls = []
    old = dataset._open_file

    def guard(root, role, file):
        assert role in ("manifest", "training")
        calls.append(role)
        return old(root, role, file)

    monkeypatch.setattr(dataset, "_open_file", guard)
    with pytest.raises(dataset.IntegrityError):
        b.baseline(tmp_path, p.inventory(tmp_path))
    assert calls == ["manifest", "training"]


def test_sampling_and_split_drift(tmp_path, monkeypatch):
    manifest(tmp_path)
    observed = p.inventory(tmp_path)
    # Only synthetic data. Stand in for the verified loader and grouped fold builder.
    sample = b.fixture()
    frame = pd.concat([sample.fit] * 343, ignore_index=True).iloc[:175341]
    labels = pd.Series(np.arange(175341) < 119341, dtype="int8")
    d = dataset.TrainingDataset(
        frame, labels, range(len(frame)), c.TRAINING_DIGEST, c.SCHEMA_VERSION
    )
    monkeypatch.setattr(dataset, "load_training_data", lambda root, manifest_sha256: d)
    fold = SimpleNamespace(
        train_indices=np.arange(140274), validation_indices=np.arange(140274, 175341)
    )
    monkeypatch.setattr(b.protocol, "build_validation_folds", lambda d: [fold])
    monkeypatch.setattr(b.protocol, "summarize_folds", lambda *a: (None, "0" * 64))
    with pytest.raises(fs.Rejected):
        b.baseline(tmp_path, observed)
    monkeypatch.setattr(b.protocol, "summarize_folds", lambda *a: (None, c.FOLD_DIGEST))
    result = b.baseline(tmp_path, observed)
    assert (
        result.truth is None and len(result.fit) == 4096 and len(result.query) == 1000
    )
    assert result.fit.index.max() < result.query.index.min()
    assert b.identity(result) == b.identity(b.baseline(tmp_path, observed))


@pytest.mark.parametrize(
    "case", ["rows", "reordered", "target", "metadata", "role", "overlap"]
)
def test_cohort_contract(case):
    d = b.fixture()
    altered = {
        "rows": dict(query=d.query.iloc[:-1]),
        "reordered": dict(query=d.query.iloc[::-1]),
        "target": dict(labels=d.labels.iloc[::-1]),
        "metadata": dict(query=d.query.assign(id=1)),
        "role": dict(role=p.FINAL),
        "overlap": dict(
            query=d.query.reset_index(drop=True), truth=d.truth.reset_index(drop=True)
        ),
    }
    with pytest.raises(ValueError):
        b.identity(replace(d, **altered[case]))


@pytest.mark.parametrize(
    "item",
    [
        "COMPLETE",
        "manifest.json",
        "design.json",
        "a003.json",
        "measurements.csv",
        "extra",
        "missing",
        "linked",
    ],
)
def test_ledger_tamper(item, tmp_path, measured):
    root, run, sha, *_ = measured
    folder = shutil.copytree(l.store(root) / run, l.store(tmp_path, True) / run)
    if item == "missing":
        (folder / "COMPLETE").unlink()
    elif item == "linked":
        (tmp_path / "link").hardlink_to(folder / "a002.json")
    else:
        with (folder / item).open("ab") as f:
            f.write(b"x")
    with pytest.raises(fs.Rejected):
        l.verify(tmp_path, run, sha, p.FIXTURE)


def test_exclusive_and_paths(tmp_path, measured, monkeypatch):
    root, run, sha, *_ = measured
    monkeypatch.setattr(l, "uuid4", lambda: SimpleNamespace(hex=run))
    with pytest.raises(fs.Rejected):
        l.execute(root, p.FIXTURE)
    assert (l.store(root) / run / "COMPLETE").read_text().strip() == sha
    for bad in ("../escape", run.upper(), "/tmp", "0" * 64):
        with pytest.raises(fs.Rejected):
            l.verify(root, bad, sha, p.FIXTURE)
    (tmp_path / "benchmarks").write_text("blocked")
    with pytest.raises(fs.Rejected):
        l.execute(tmp_path, p.FIXTURE)


@pytest.mark.parametrize(
    "case", ["warning", "interrupt", "failure", "mutation", "write", "convergence"]
)
def test_failure_retained(case, monkeypatch, tmp_path, measured):
    monkeypatch.setattr(b, "startup", lambda: 0.25)
    calls = []

    def inject(data, spec, progress):
        calls.append(spec["family"])
        if len(calls) == 1:
            progress.update(measured[-1][0]["measurement"])
            return
        progress["stage"] = "fit"
        if case == "warning":
            warnings.warn("SECRET", RuntimeWarning, stacklevel=2)
        if case == "convergence":
            warnings.warn("SECRET", ConvergenceWarning, stacklevel=2)
        if case == "interrupt":
            raise KeyboardInterrupt()
        if case == "failure":
            raise RuntimeError("SECRET")
        if case == "mutation":
            data.query.iloc[0, 0] += 1
        progress.update(measured[-1][1]["measurement"])

    monkeypatch.setattr(b, "attempt", inject)
    old = fs.write_new

    def block(path, raw):
        if case == "write" and path.name == "a002.json":
            raise OSError("SECRET")
        old(path, raw)

    monkeypatch.setattr(fs, "write_new", block)
    with pytest.raises((Exception, KeyboardInterrupt)):
        l.execute(tmp_path, p.FIXTURE)
    (folder,) = l.store(tmp_path).iterdir()
    assert calls == ["lr", "dt"] and (folder / "a001.json").is_file()
    failure = (folder / "INCOMPLETE.json").read_bytes()
    assert b"SECRET" not in failure and not (folder / "COMPLETE").exists()
    assert fs.parse(failure)["reason"] == {
        "interrupt": "interrupted",
        "mutation": "failure",
        "write": "failure",
    }.get(case, case)


@pytest.mark.parametrize("bad", [0, -1, False, float("nan"), float("inf"), "1"])
def test_reject_bad_timings(bad):
    with pytest.raises(fs.Rejected):
        l._valid_time(bad)
    with pytest.raises(fs.Rejected):
        b._seconds(bad)


def test_size_and_nonmutation(monkeypatch):
    d = b.fixture()
    before = b.identity(d)
    spec = p.model_spec("dt", 42, p.registry())
    pipe = b.pipeline(spec).fit(d.fit, d.labels)
    buffer = io.BytesIO()
    joblib.dump(pipe, buffer, compress=0, protocol=5)
    monkeypatch.setattr(joblib, "load", lambda *args: pytest.fail("deserialize"))
    assert b.serialized_size(pipe) == len(buffer.getvalue())
    assert len(b.request(pipe, d.query, 0.4)[0]) == 1000 and b.identity(d) == before
    with pytest.raises(fs.Rejected):
        b.request(pipe, range(82333), 0.4)


def test_undefined_and_threshold():
    m = metrics.binary_metrics(np.zeros(2, dtype=int), np.array([0.4, 0.39]), 0.4)
    assert m.counts.fp == 1 and m.reasons()["roc_auc"] == "single_class"
    assert m.values()["recall"] is None
    assert (
        metrics.binary_metrics(np.zeros(2, dtype=int), np.zeros(2)).reasons()[
            "precision"
        ]
        == "zero_denominator"
    )


@pytest.mark.parametrize("count", [0, -1, True, 101, 1.0])
def test_shap_bound_before_work(count):
    with pytest.raises(fs.Rejected):
        b.explain(None, None, None, 0.5, local=False, count=count)


def test_wrong_parity_and_timing(measured):
    _, _, _, design, records = measured
    for name in ("timing", "shap", "undefined", "count", "throughput", "extra"):
        rec = copy.deepcopy(records[2])
        m = rec["measurement"]
        if name == "timing":
            m["first"]["total_s"] = 1e-10
        elif name == "shap":
            m["global"]["parity_error"] = 1e-8
        elif name == "undefined":
            m["metrics"]["undefined"] = {"f1": "zero_denominator"}
        elif name == "count":
            m["metrics"]["counts"]["tp"] += 1
        elif name == "throughput":
            m["warm"][0]["rows_per_s"] += 1
        else:
            m["raw"] = "x"
        with pytest.raises(ValueError):
            l._validate(rec, p.FIXTURE, rec["spec"], l._common(design, 3))


def test_gate_with_simulated_private_baseline(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    pins = manifest(root)
    d = b.fixture()
    frame = pd.concat([d.fit] * 8, ignore_index=True)
    target = pd.concat([d.labels] * 8, ignore_index=True)
    query = d.query.set_axis(range(4096, 5096))

    def generated(root, observed):
        return b.Cohort(
            p.BASELINE,
            frame,
            target,
            query,
            None,
            observed | dict(fold=1, membership=c.FOLD_DIGEST),
        )

    monkeypatch.setattr(b, "baseline", generated)
    monkeypatch.setattr(b, "startup", lambda: 0.125)
    run, sha, records = l.execute(root, p.BASELINE)
    assert all(a["measurement"]["metrics"] is None for a in records)
    args = [run, sha, *pins, "25", "50"]
    for case in (args[:-1], args[:-1] + ["0"], args[:1] + ["f" * 64] + args[2:]):
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, "benchmark-review", case)
    key = l.freeze_gate(root, "benchmark-review", args)
    receipt = tmp_path / "SentinelIDS-Review" / "approval-v1.txt"
    receipt.parent.mkdir()
    raw = b"APPROVE SENTINELIDS B28 V1 " + key.encode() + b"\n"
    pin = fs.digest(raw)
    for cmd in ("benchmark-check", "benchmark-freeze"):
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, cmd, args + [pin])
    receipt.write_bytes(raw)
    try:
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, "benchmark-freeze", args + [pin])
        receipt.chmod(0o444)
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, "benchmark-freeze", args + [key])
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, "benchmark-check", args + [pin])
        locked = l.freeze_gate(root, "benchmark-freeze", args + [pin])
        assert locked == l.freeze_gate(root, "benchmark-check", args + [pin])
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, "benchmark-freeze", args + [pin])
        changed = args[:-1] + ["51"]
        l.freeze_gate(root, "benchmark-review", changed)
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, "benchmark-check", changed + [pin])
        (l.store(root) / "freeze-v1.json").write_bytes(b"{}")
        with pytest.raises(fs.Rejected):
            l.freeze_gate(root, "benchmark-check", args + [pin])
    finally:
        receipt.chmod(0o600)


def test_pool_identity_is_independent_of_import_order(monkeypatch):
    rows = [
        dict(internal_api="openmp", version=None, num_threads=1),
        dict(internal_api="openblas", version="1", num_threads=1),
    ]
    monkeypatch.setattr(p.threadpoolctl, "threadpool_info", lambda: rows)
    before = p.pools()
    rows.reverse()
    assert p.pools() == before
    rows[0]["num_threads"] = 2
    with pytest.raises(fs.Rejected):
        p.pools()


def test_fresh_process_readback(measured):
    import subprocess
    import sys

    root, run, sha, *_ = measured
    code = (
        "import sys; from pathlib import Path; sys.path.insert(0,'src'); "
        "from sentinelids.research import benchmark_ledger as l; "
        "l.verify(Path(sys.argv[1]),sys.argv[2],sys.argv[3],'synthetic')"
    )
    subprocess.run(
        [sys.executable, "-I", "-W", "error", "-c", code, str(root), run, sha],
        cwd=p.ROOT,
        timeout=120,
        check=True,
    )
