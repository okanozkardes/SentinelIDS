"""Exclusive private B28 evidence. Rebuild the CSV and validate before sealing."""

import csv
import io
import math
import os
import re
import warnings
from datetime import datetime
from uuid import uuid4

from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

from sentinelids.core import bundles, explanations, metrics
from sentinelids.core import integrity as fs
from sentinelids.core.integrity import canonical, digest, require, token

from . import benchmark as bench
from . import benchmark_plan as p


def store(root, create=False):
    for name in ("benchmarks", "work", "benchmark-v1"):
        root = fs.child(root, name, create=create)
    if os.name == "posix":
        info = root.stat()
        require(
            info.st_uid == os.geteuid() and not info.st_mode & 0o077, "private-storage"
        )
    return root


def _valid_time(n):
    require(type(n) is float and math.isfinite(n) and n > 0, "timing")


def _timing(t, n):
    require(set(t) == {"transform_s", "prediction_s", "total_s", "rows_per_s"})
    for v in t.values():
        _valid_time(v)
    require(
        t["transform_s"] + t["prediction_s"] <= t["total_s"] + 1e-15
        and t["rows_per_s"] == n / t["total_s"],
        "timing",
    )


def _explanation(e, local, n):
    number = 1 if local else 100
    keys = explanations._selection(range(n), local, 0 if local else number)
    fixed = dict(
        eligible=n,
        requested=number,
        effective=len(keys),
        positions_sha256=digest(canonical(dict(keys=list(keys)))),
        attack_column=1,
        groups=42,
    )
    _valid_time(e["seconds"])
    for k, limit in (
        ("grouped_error", 1e-6),
        ("transformed_error", 1e-6),
        ("parity_error", 1e-12),
    ):
        require(type(e[k]) is float and 0 <= e[k] <= limit)
        fixed[k] = e[k]
    require(canonical(e) == canonical(fixed | dict(seconds=e["seconds"])))


def _validate(a, role, spec, common):
    m = a["measurement"]
    require(
        canonical(a)
        == canonical(common | dict(spec=spec, measurement=m, status="success")),
        "attempt",
    )
    n = p.ROWS[role]
    token(m["decisions_sha256"])
    fields = {
        "decisions_sha256",
        "stage",
        "width",
        "fit_s",
        "model_bytes",
        "first",
        "warm",
        "metrics",
        "rss",
    }
    require(
        m["stage"] == "measured" and type(m["width"]) is int and 42 <= m["width"] <= 194
    )
    require(type(m["model_bytes"]) is int and 0 < m["model_bytes"] <= fs.MODEL_LIMIT)
    _valid_time(m["fit_s"])
    require(type(m["warm"]) is list and len(m["warm"]) == p.REPEATS)
    for call in [m["first"], *m["warm"]]:
        _timing(call, n)
    mem = m["rss"]
    require(set(mem) == {"method", "peak_bytes"})
    peak = mem["peak_bytes"]
    require(
        (
            peak is None
            and mem["method"] == "unavailable: no validated process high-water counter"
        )
        or (
            type(peak) is int
            and peak > 0
            and mem["method"] == "Linux ru_maxrss KiB x 1024, process lifetime"
        )
    )
    if spec["family"] == "rf":
        fields.update(("local", "global"))
        require(type(m["local"]) is list and len(m["local"]) == p.REPEATS + 1)
        for e in m["local"]:
            _explanation(e, True, n)
        _explanation(m["global"], False, n)
    require(set(m) == fields)
    z = m["metrics"]
    if role == p.BASELINE:
        require(z is None)
    else:
        counts = metrics.Counts(**z["counts"])
        require(sum(z["counts"].values()) == n)
        check = metrics.Measurement(spec["threshold"], counts, z["values"]["roc_auc"])
        require(
            canonical(z)
            == canonical(
                dict(
                    counts=z["counts"], values=check.values(), undefined=check.reasons()
                )
            )
        )


def csv_bytes(attempts):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    fields = [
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
    ]
    writer.writerow(
        [
            "run",
            "role",
            "cohort",
            "attempt",
            "family",
            "code",
            "seed",
            "threshold",
            "rows",
            "warm_rep",
            *fields,
            "undefined",
            "fit_s",
            "transform_s",
            "prediction_s",
            "total_s",
            "rows_per_s",
            "model_bytes",
            "local_s",
            "global_s",
            "peak_bytes",
            "memory_method",
        ]
    )
    for a in attempts:
        m, s = a["measurement"], a["spec"]
        z = m["metrics"]
        values = z["counts"] | z["values"] if z else {}
        reasons = (
            "|".join(k + "=" + v for k, v in sorted(z["undefined"].items()))
            if z
            else "latency_only"
        )
        for i, t in enumerate(m["warm"], 1):
            writer.writerow(
                [
                    a["run"],
                    a["role"],
                    a["cohort"],
                    a["attempt"],
                    s["family"],
                    s["code"],
                    s["seed"],
                    s["threshold"],
                    p.ROWS[a["role"]],
                    i,
                    *(values.get(k) for k in fields),
                    reasons,
                    m["fit_s"],
                    t["transform_s"],
                    t["prediction_s"],
                    t["total_s"],
                    t["rows_per_s"],
                    m["model_bytes"],
                    m["local"][i]["seconds"] if "local" in m else None,
                    m["global"]["seconds"] if i == 1 and "global" in m else None,
                    m["rss"]["peak_bytes"],
                    m["rss"]["method"],
                ]
            )
    return out.getvalue().encode("utf-8")


def _common(design, i):
    return {k: design[k] for k in ("run", "role", "cohort", "protocol")} | dict(
        attempt=f"a{i:03d}"
    )


def _read(folder, sha, role, proposal, env, *, sealed):
    require(role in (p.BASELINE, p.FIXTURE))
    names = ["design.json", "a001.json", "a002.json", "a003.json", "measurements.csv"]
    fs.inventory(folder, names + ["manifest.json"] + (["COMPLETE"] if sealed else []))
    if sealed:
        require(fs.snapshot(folder / "COMPLETE", 65) == (token(sha) + "\n").encode())
    manifest = fs.parse(fs.snapshot(folder / "manifest.json", fs.JSON_LIMIT, sha=sha))
    files = manifest["files"]
    require(set(files) == set(names))
    payload = {
        name: fs.snapshot(folder / name, fs.JSON_LIMIT, sha=token(files[name]))
        for name in names
    }
    design = fs.parse(payload["design.json"])
    cohort = design["identity"]
    require(
        set(cohort)
        == set(
            "role split fit_rows rows fit_sha256 labels_sha256 query_sha256 truth_sha256 fit_positions query_positions".split()
        )
    )
    require(
        cohort["role"] == role
        and cohort["fit_rows"] == p.FIT[role]
        and cohort["rows"] == p.ROWS[role]
    )
    for k in (
        "fit_sha256",
        "labels_sha256",
        "query_sha256",
        "fit_positions",
        "query_positions",
    ):
        token(cohort[k])
    if role == p.FIXTURE:
        require(canonical(cohort) == canonical(bench.identity(bench.fixture())))
    else:
        split = cohort["split"]
        require(
            cohort["truth_sha256"] is None
            and canonical(split)
            == canonical(
                dict(
                    training=p.c.TRAINING_DIGEST,
                    manifest=token(split["manifest"]),
                    testing=token(split["testing"]),
                    fold=1,
                    membership=p.c.FOLD_DIGEST,
                )
            )
        )
    _valid_time(design["startup_s"])
    stamp = design["created"]
    require(
        datetime.fromisoformat(stamp).isoformat(timespec="microseconds") == stamp
        and stamp.endswith("+00:00")
    )
    core = dict(
        format="sentinel-run-v1",
        run=token(folder.name, 32),
        role=role,
        protocol=digest(canonical(proposal)),
        source_sha256=proposal["source_sha256"],
        environment_sha256=digest(canonical(env)),
        cohort=digest(canonical(cohort)),
    )
    require(
        canonical(design)
        == canonical(
            core
            | dict(
                environment=env,
                created=stamp,
                startup_s=design["startup_s"],
                identity=cohort,
            )
        )
    )
    require(
        canonical(manifest)
        == canonical(core | dict(files=files, status="complete", attempts=3, failed=0))
    )
    records = []
    for i, (seed, family) in enumerate(p.schedule(role), 1):
        record = fs.parse(payload[f"a{i:03d}.json"])
        _validate(
            record,
            role,
            p.model_spec(family, seed, proposal["models"]),
            _common(design, i),
        )
        records.append(record)
    require(csv_bytes(records) == payload["measurements.csv"])
    return design, records


def verify(root, run, sha, role):
    with threadpool_limits(limits=1):
        return _read(
            fs.child(store(root), token(run, 32)),
            token(sha),
            role,
            p.checked_proposal(),
            p.hardware(),
            sealed=True,
        )


def execute(root, role):
    require(role in (p.FIXTURE, p.BASELINE), "role")
    run = uuid4().hex
    folder = fs.child(store(root, True), run, create=True, exclusive=True)
    print("B28 RUN", run, role, flush=True)
    files = {}

    def save(name, data):
        fs.write_new(folder / name, data)
        files[name] = digest(data)

    state = dict(run=run, role=role, stage="protocol")
    try:
        with warnings.catch_warnings(), threadpool_limits(limits=1):
            warnings.simplefilter("error")
            proposal = p.checked_proposal()
            state["protocol"] = digest(canonical(proposal))
            state["stage"] = "environment"
            env = p.hardware()
            state["stage"] = "startup"
            cold = bench.startup()
            state["stage"] = "cohort"
            data = (
                bench.fixture()
                if role == p.FIXTURE
                else bench.baseline(root, p.inventory(root))
            )
            identity = bench.identity(data)
            require(identity["role"] == role)
            state["cohort"] = digest(canonical(identity))
            core = dict(
                format="sentinel-run-v1",
                run=run,
                role=role,
                protocol=state["protocol"],
                source_sha256=proposal["source_sha256"],
                environment_sha256=digest(canonical(env)),
                cohort=state["cohort"],
            )
            design = core | dict(
                identity=identity,
                environment=env,
                created=bundles.now(),
                startup_s=cold,
            )
            save("design.json", canonical(design))
            records = []
            for i, (seed, family) in enumerate(p.schedule(role), 1):
                spec = p.model_spec(family, seed, proposal["models"])
                common = _common(design, i)
                progress = {}
                state = common | dict(spec=spec, measurement=progress, stage="attempt")
                require(
                    canonical(bench.identity(data)) == canonical(identity),
                    "cohort-drift",
                )
                bench.attempt(data, spec, progress)
                state["stage"] = "postflight"
                require(
                    canonical(bench.identity(data)) == canonical(identity),
                    "cohort-drift",
                )
                require(p.pools() == env["pools"], "threads")
                record = common | dict(
                    spec=spec, measurement=progress, status="success"
                )
                _validate(record, role, spec, common)
                save(common["attempt"] + ".json", canonical(record))
                records.append(record)
            state = core | dict(stage="seal")
            save("measurements.csv", csv_bytes(records))
            require(canonical(p.checked_proposal()) == canonical(proposal))
            if role == p.BASELINE:
                require(
                    p.inventory(root) | dict(fold=1, membership=p.c.FOLD_DIGEST)
                    == identity["split"]
                )
            raw = canonical(
                core
                | dict(files=files, status="complete", attempts=len(records), failed=0)
            )
            fs.write_new(folder / "manifest.json", raw)
            sha = digest(raw)
            _read(folder, sha, role, proposal, env, sealed=False)
        fs.complete(folder, sha)
    except BaseException as exc:
        reason = (
            "interrupted"
            if isinstance(exc, KeyboardInterrupt)
            else "convergence"
            if isinstance(exc, ConvergenceWarning)
            else "warning"
            if isinstance(exc, Warning)
            else "resource"
            if isinstance(exc, MemoryError)
            else "failure"
        )
        print(
            "B28 INCOMPLETE",
            state["stage"],
            state.get("measurement", {}).get("stage", ""),
            reason,
        )
        try:
            fs.write_new(
                folder / "INCOMPLETE.json",
                canonical(
                    state | dict(status="incomplete", reason=reason, utc=bundles.now())
                ),
            )
        except Exception:
            print("Failure record unavailable. Retain directory.")
        raise
    return run, sha, records


def _review(root, args):
    run, sha, manifest, train, test, infer, local = args
    independent = dict(
        manifest=token(manifest), training=token(train), testing=token(test)
    )
    observed = p.inventory(root, independent)
    require(all(re.fullmatch("[1-9][0-9]{0,8}", v) for v in (infer, local)), "targets")
    design, _ = verify(root, run, sha, p.BASELINE)
    require(
        design["identity"]["split"]
        == observed | dict(fold=1, membership=p.c.FOLD_DIGEST)
    )
    return dict(
        format="sentinel-review-v1",
        state="baseline-verified",
        protocol=design["protocol"],
        source_sha256=p.source(),
        environment=design["environment"],
        independent=independent,
        baseline_run=run,
        baseline_manifest=sha,
        cohort=design["cohort"],
        latency_targets_ms=dict(inference=int(infer), local_rf=int(local)),
    )


def freeze_gate(root, command, args):
    require(command in ("benchmark-review", "benchmark-freeze", "benchmark-check"))
    require(len(args) == (7 if command == "benchmark-review" else 8))
    review = _review(root, args[:7])
    path = store(root)
    candidate = canonical(review)
    name = path / ("review-" + digest(candidate) + ".json")
    if command == "benchmark-review":
        if not name.exists():
            fs.write_new(name, candidate)
        require(fs.snapshot(name, fs.JSON_LIMIT) == candidate)
        return digest(candidate)
    require(fs.snapshot(name, fs.JSON_LIMIT) == candidate)
    pin = token(args[7])
    receipt = fs.snapshot(
        root.parent / "SentinelIDS-Review" / "approval-v1.txt",
        256,
        sha=pin,
        readonly=True,
    )
    record = canonical(
        dict(
            format="sentinel-freeze-v1",
            state="frozen",
            review=review,
            receipt_sha256=pin,
        )
    )
    dest = path / "freeze-v1.json"
    if command == "benchmark-freeze":
        p.verify_frozen(record, review, receipt, pin)
        fs.write_new(dest, record)
    return p.verify_frozen(fs.snapshot(dest, fs.JSON_LIMIT), review, receipt, pin)


def dispatch(root, args):
    cmd = args[0]
    if cmd in ("benchmark-fixture", "benchmark-baseline") and len(args) == 1:
        role = p.FIXTURE if cmd == "benchmark-fixture" else p.BASELINE
        run, sha, records = execute(root, role)
        print("B28 COMPLETE", run, sha)
        for record in records:
            m = record["measurement"]
            print(
                record["spec"]["family"],
                "warm inference ms",
                [v["total_s"] * 1000 for v in m["warm"]],
            )
            if "local" in m:
                print("rf warm local ms", [v["seconds"] * 1000 for v in m["local"][1:]])
    elif cmd == "benchmark-proposal" and len(args) == 1:
        print("PROPOSED", digest(canonical(p.checked_proposal())))
    elif cmd == "benchmark-pins" and len(args) == 4:
        p.inventory(
            root,
            dict(
                zip(
                    ("manifest", "training", "testing"),
                    map(token, args[1:]),
                    strict=True,
                )
            ),
        )
        print("Manifest entries match supplied pins. Held-out bytes unread.")
    elif cmd in ("benchmark-review", "benchmark-freeze", "benchmark-check"):
        print(cmd, freeze_gate(root, cmd, args[1:]))
    else:
        return 2
    return 0
