"""Versioned research protocol. No input paths or adjustable model settings."""

import io
import os
import platform
from importlib.metadata import version
from pathlib import Path

import threadpoolctl

from sentinelids.core import bundles, explanations
from sentinelids.core import contracts as c
from sentinelids.core import integrity as fs
from sentinelids.core.integrity import canonical, digest, require, token

from . import dataset, protocol, training

BASE = "7338a67e4c80fde3a789273349098c1fd05f9d4d"
LOCK = "610f23615f216568571cfccb14202f679cbb814625c8e83c199781049f423402"
ROOT = Path(__file__).absolute().parents[3]
REGISTRY = (training.LR_FAMILY, training.DT_FAMILY, training.RF_FAMILY)
SEEDS = tuple(range(42, 52))
FAMILIES = ("lr", "dt", "rf")
FIXTURE = "synthetic"
BASELINE = "training-baseline"
FINAL = "final-test"
REPEATS = 3
BATCH = 1000
FIT = {FIXTURE: 512, BASELINE: 4096, FINAL: 175341}
ROWS = {FIXTURE: 1000, BASELINE: 1000, FINAL: 82332}


def schedule(role):
    """Planning is distinct from execution permission."""
    require(role in FIT, "role")
    return tuple(
        (s, f) for s in (SEEDS if role == FINAL else SEEDS[:1]) for f in FAMILIES
    )


def registry():
    selected = {}
    for reg, family, code, cut in zip(
        REGISTRY, FAMILIES, ("LR02", "DT02", "RF03"), (0.5, 0.4, 0.5), strict=True
    ):
        choice = c.ENGINEERING_MODELS[family]
        params = training.registered_parameters(reg)
        require(
            reg.plan.family == family
            and choice.code == code
            and type(choice.threshold) is float
            and choice.threshold == cut
        )
        grid = {key: dict(v) for key, v in params.items()}
        require(canonical(grid[code]) == canonical(bundles.parameters(family)))
        selected[family] = dict(
            candidate=code,
            threshold=cut,
            grid=grid,
            development_manifest=choice.ledger_sha256,
        )
    return selected


def model_spec(family, seed, models):
    require(type(seed) is int and seed in SEEDS and family in FAMILIES)
    item = models[family]
    code = item["candidate"]
    return dict(
        family=family,
        seed=seed,
        code=code,
        threshold=item["threshold"],
        parameters=item["grid"][code] | {"random_state": seed},
    )


def source():
    # Bind all Python modules. Only checkout CRLF conversion is immaterial.
    root = ROOT / "src/sentinelids"
    files = {
        p.relative_to(root).as_posix(): digest(
            fs.snapshot(p, fs.JSON_LIMIT).replace(b"\r\n", b"\n")
        )
        for p in root.rglob("*.py")
    }
    require("research/benchmark.py" in files and "core/scoring.py" in files)
    return digest(canonical(files))


def pins():
    lock = fs.snapshot(ROOT / "requirements.txt", 16384).replace(b"\r\n", b"\n")
    require(digest(lock) == LOCK, "dependencies")
    lines = lock.decode("ascii").splitlines()
    require(
        len(lines) == 73
        and all(version(k) == v for k, v in (line.split("==") for line in lines)),
        "dependencies",
    )
    return lines


def proposal():
    require(
        explanations.SEED == 42
        and explanations.MAX_SAMPLE == 100
        and explanations.ADDITIVITY_ATOL == 1e-6
        and explanations.PARITY_ATOL == 1e-12
    )
    dataset._check_policy()
    return dict(
        format="sentinel-benchmark-v1",
        state="proposed",
        base=BASE,
        source_sha256=source(),
        requirements_sha256=LOCK,
        dependencies=pins(),
        python=bundles.environment()["versions"]["python"],
        data=dict(
            training=c.TRAINING_DIGEST,
            testing=None,
            manifest=None,
            fold=protocol.MEMBERSHIP_SHA,
            train_rows=175341,
            test_rows=82332,
            order="prepared source order, all rows, no truncation",
        ),
        feature_policy=dict(
            schema=c.SCHEMA_VERSION,
            ordered=list(c.PREDICTOR_COLUMNS),
            excluded=sorted(c.EXCLUDED_COLUMNS),
            categorical=list(c.CATEGORICAL_COLUMNS),
            numeric=list(c.NUMERICAL_COLUMNS),
            transform="PP01-110 train-only, LR StandardScaler, DT/RF identity, OHE ignore unknown, CSR float64",
            impute=False,
            deduplicate=False,
            resample=False,
        ),
        models=registry(),
        seeds=list(SEEDS),
        release_seed=42,
        order="seed major, lr dt rf, fresh pipeline, only random_state replaced",
        decision="class 1 predict_proba >= threshold",
        metrics=[
            "f1",
            "precision",
            "recall",
            "fpr",
            "fnr",
            "accuracy",
            "roc_auc",
            "tp",
            "tn",
            "fp",
            "fn",
        ],
        primary="attack f1 with recall and fpr",
        undefined="null with reason",
        fixture="PCG64(28), 512 fit then 1000 synthetic evaluation rows, seed 42",
        baseline="fold 1, PCG64(42) choice without replacement fit 4096 then validation 1000, sorted separately, latency only",
        latency_targets_ms=None,
        target_rule="operator sets two positive ms limits after local baseline, worst warm total across models and worst warm local RF",
        timing=dict(
            clock="perf_counter_ns",
            units="seconds, rows/s, bytes",
            jobs=1,
            threads=1,
            batch=BATCH,
            startup="separate fresh Python process to CLI and benchmark imports, no SHAP, OS cache uncontrolled",
            fit="one pipeline.fit including preprocessing",
            warmups=1,
            repeats=REPEATS,
            inference="first then three warm calls: batch transform, predict_proba with class check and decision, total includes slicing and assembly",
            explanation="RF first local then three warm locals then one sampled global, selected transform through reconstruction",
            size="joblib.dump protocol 5 uncompressed counting sink, no load",
            rss="process high water where supported",
        ),
        shap=dict(
            local_position=0,
            global_max=100,
            seed=42,
            policy="PCG64 no replacement ascending, tree_path_dependent no background, class 1 probability, signed groups before mean absolute",
            dense_bytes=8388608,
        ),
        reproduction=dict(
            exact="pins, order, sample, settings, counts, decisions and undefined status",
            metrics_atol=1e-12,
            score_atol=1e-12,
            shap_atol=1e-6,
            rtol=0,
            time="report separately by hardware",
        ),
        failure="stop on warning, error or drift, preserve incomplete attempts, no automatic retry or outcome selection",
        statistics="Block 30: success/failure and missing pairs, descriptive means and sample SD including zero, paired LR-DT LR-RF DT-RF by seed, no independent-network inference or p-values",
        release="blocked, SEC-13 OPEN, production loading and export disabled",
    )


def checked_proposal():
    raw = fs.snapshot(ROOT / "docs/block28_proposal.json", fs.JSON_LIMIT)
    require(raw == canonical(proposal()), "protocol")
    return fs.parse(raw)


def inventory(root, independent=None):
    """Manifest only. Never resolve or open its held-out entry."""
    raw = fs.snapshot(root / dataset._MANIFEST, dataset._MANIFEST_LIMIT)
    refs = dataset._read_manifest(io.BytesIO(raw), None)
    train, test = refs["training"], refs["testing"]
    require(
        train.digest == c.TRAINING_DIGEST == protocol.TRAINING_SHA
        and test.digest != train.digest
        and max(train.size, test.size) <= dataset._MAX_BYTES,
        "partition",
    )
    observed = dict(manifest=digest(raw), training=train.digest, testing=test.digest)
    if independent is not None:
        require(canonical(observed) == canonical(independent), "historical-pins")
    return observed


def pools():
    result = [
        dict(api=p["internal_api"], version=p["version"], threads=p["num_threads"])
        for p in threadpoolctl.threadpool_info()
    ]
    require(
        result and all(type(p["threads"]) is int and p["threads"] == 1 for p in result),
        "threads",
    )
    # Enumeration follows import order. Preserve multiplicity and every value.
    return sorted(result, key=canonical)


def hardware():
    if platform.system() == "Windows":
        import ctypes
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as key:
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()

        class Memory(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_uint32),
                ("load", ctypes.c_uint32),
                ("total", ctypes.c_uint64),
                ("rest", ctypes.c_uint64 * 6),
            ]

        mem = Memory()
        mem.length = ctypes.sizeof(mem)
        require(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)) != 0)
        ram = mem.total
    else:
        cpu = platform.processor() or platform.machine()
        if platform.system() == "Linux":
            with open("/proc/cpuinfo", encoding="ascii", errors="replace") as f:
                cpu = next(
                    (
                        s.split(":", 1)[1].strip()
                        for s in f
                        if s.startswith("model name")
                    ),
                    cpu,
                )
        ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    require(cpu and ram > 0 and os.cpu_count())
    return bundles.environment() | dict(
        cpu=cpu,
        logical_cpus=os.cpu_count(),
        host_ram_bytes=ram,
        os_build=platform.version(),
        shap=version("shap"),
        pools=pools(),
    )


def verify_frozen(record, expected, approval, trusted_receipt_sha256):
    """External receipt and independently reconstructed expectation are both required."""
    require(
        type(expected) is dict
        and set(expected)
        == set(
            "format state protocol source_sha256 environment independent baseline_run baseline_manifest cohort latency_targets_ms".split()
        ),
        "review",
    )
    checked = checked_proposal()
    require(
        expected["format"] == "sentinel-review-v1"
        and expected["protocol"] == digest(canonical(checked))
        and expected["source_sha256"] == checked["source_sha256"],
        "protocol",
    )
    with threadpoolctl.threadpool_limits(limits=1):
        require(
            canonical(expected["environment"]) == canonical(hardware()), "environment"
        )
    token(expected["baseline_run"], 32)
    token(expected["baseline_manifest"])
    token(expected["cohort"])
    split = expected["independent"]
    require(
        set(split) == {"training", "testing", "manifest"}
        and split["training"] == c.TRAINING_DIGEST
        and len({token(v) for v in split.values()}) == 3,
        "partition",
    )
    targets = expected["latency_targets_ms"]
    require(
        set(targets) == {"inference", "local_rf"}
        and all(type(v) is int and 0 < v < 10**9 for v in targets.values()),
        "targets",
    )
    require(
        type(record) is bytes
        and type(approval) is bytes
        and digest(approval) == token(trusted_receipt_sha256),
        "approval",
    )
    require(
        approval
        == b"APPROVE SENTINELIDS B28 V1 "
        + digest(canonical(expected)).encode("ascii")
        + b"\n",
        "approval",
    )
    require(
        expected.get("state") == "baseline-verified"
        and record
        == canonical(
            dict(
                format="sentinel-freeze-v1",
                state="frozen",
                review=expected,
                receipt_sha256=trusted_receipt_sha256,
            )
        ),
        "freeze",
    )
    return digest(record)
