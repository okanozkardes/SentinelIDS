"""Separate prospective integrity gate; never opens the official held-out file."""

import io
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Under -I, import the project only from this script's checkout.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).absolute().parents[1] / "src"))

from sentinelids.core import integrity as fs  # noqa: E402

SOURCE = "https://research.unsw.edu.au/projects/unsw-nb15-dataset"
PROTOCOL = "804717799a85478d76d24c7e6ef6a98cd13221174d95c01a2a0e5cb4b014a0a6"
RUN = "ea5827f89ed04f47b18c8d614f8cad9c"
RUN_SHA = "dee9450773f59b615f62c8e7d6c53a1f58c280b464c5f82271d55d26a7315201"
TARGETS = {"inference": 150, "local_rf": 200}
STATEMENT = (
    "Independent reviewer compared fresh publisher split bytes, archived the "
    "manifest and approved the exact prospective review before final evaluation."
)
CANDIDATE_FORMAT = "sentinel-review-v1.1"
RECEIPT_FORMAT = "sentinel-prospective-approval-v1.1"
FREEZE_FORMAT = "sentinel-freeze-v1.1"
RECEIPT_NAME = "approval-v1-1.json"
NOTE = "docs/block28_protocol_v1_1.md"
TOOL = "tools/block28_protocol_v11.py"


def _digest_file(root, name):
    return fs.digest(fs.snapshot(root / name, fs.JSON_LIMIT).replace(b"\r\n", b"\n"))


def _split(ref):
    return dict(sha256=fs.token(ref.digest), size=ref.size)


def _target_evidence(records):
    """These are baseline timings only; no final scores or model selection."""
    inference = max(
        t["total_s"] * 1000
        for a in records
        for t in a["measurement"]["warm"]
    )
    rf = [a for a in records if a["spec"]["family"] == "rf"]
    fs.require(len(rf) == 1, "baseline")
    local = max(e["seconds"] * 1000 for e in rf[0]["measurement"]["local"][1:])
    fs.require(0 < inference <= TARGETS["inference"], "baseline-target")
    fs.require(0 < local <= TARGETS["local_rf"], "baseline-target")
    return dict(inference=inference, local_rf=local)


def build_candidate(root):
    # Lazy imports allow unit tests of the new evidence gate without ML packages.
    from sentinelids.research import benchmark_ledger as ledger
    from sentinelids.research import benchmark_plan as plan
    from sentinelids.research import dataset

    fs.directory(root)
    checked = plan.checked_proposal()
    fs.require(fs.digest(fs.canonical(checked)) == PROTOCOL, "original-protocol")
    # Verify the original sealed ledger against the unchanged source/environment.
    design, records = ledger.verify(root, RUN, RUN_SHA, plan.BASELINE)
    raw = fs.snapshot(root / dataset._MANIFEST, dataset._MANIFEST_LIMIT)
    refs = dataset._read_manifest(io.BytesIO(raw), None)
    observed = dict(
        manifest=fs.digest(raw),
        training=refs["training"].digest,
        testing=refs["testing"].digest,
    )
    fs.require(plan.inventory(root) == observed, "manifest-drift")
    fs.require(
        design["identity"]["split"]
        == observed | dict(fold=1, membership=plan.c.FOLD_DIGEST)
        and design["protocol"] == PROTOCOL
        and design["source_sha256"] == checked["source_sha256"],
        "baseline-drift",
    )
    splits = {k: _split(refs[k]) for k in ("training", "testing")}
    for ref in splits.values():
        fs.require(type(ref["size"]) is int and 0 < ref["size"] <= dataset._MAX_BYTES)
    return dict(
        format=CANDIDATE_FORMAT,
        state="awaiting-independent-source-and-approval",
        original_protocol=PROTOCOL,
        source_sha256=checked["source_sha256"],
        revision_gate_sha256=_digest_file(root, TOOL),
        revision_note_sha256=_digest_file(root, NOTE),
        reviewer_helper_sha256=_digest_file(root, "tools/block28_v11_reviewer.py"),
        environment=design["environment"],
        baseline_run=RUN,
        baseline_manifest=RUN_SHA,
        cohort=design["cohort"],
        observed_manifest_sha256=observed["manifest"],
        observed_split_files=splits,
        historical=dict(
            training=plan.c.TRAINING_DIGEST,
            fold=plan.c.FOLD_DIGEST,
            manifest=None,
            testing=None,
        ),
        source=SOURCE,
        evidence_mode="prospective; historical manifest and testing pins unavailable",
        worst_baseline_warm_ms=_target_evidence(records),
        latency_targets_ms=TARGETS.copy(),
        seeds=list(plan.SEEDS),
        release_seed=42,
        release="blocked; SEC-13 OPEN; production loading and export disabled",
    )


def validate_receipt(candidate, raw, pin):
    """Receipt authenticity relies on separately controlled pin and custody."""
    fs.require(fs.digest(raw) == fs.token(pin), "receipt-pin")
    receipt = fs.parse(raw)
    fs.require(
        set(receipt) == {
            "format", "candidate_sha256", "source", "retrieved_utc",
            "source_split_files", "archived_manifest_sha256", "statement",
        },
        "receipt-fields",
    )
    fs.require(
        candidate["format"] == CANDIDATE_FORMAT
        and candidate["state"] == "awaiting-independent-source-and-approval"
        and candidate["historical"]["manifest"] is None
        and candidate["historical"]["testing"] is None
        and receipt["format"] == RECEIPT_FORMAT
        and receipt["candidate_sha256"] == fs.digest(fs.canonical(candidate))
        and receipt["source"] == candidate["source"] == SOURCE
        and receipt["statement"] == STATEMENT
        and receipt["archived_manifest_sha256"]
        == fs.token(candidate["observed_manifest_sha256"])
        and fs.canonical(receipt["source_split_files"])
        == fs.canonical(candidate["observed_split_files"]),
        "independent-evidence",
    )
    stamp = receipt["retrieved_utc"]
    when = datetime.fromisoformat(stamp)
    fs.require(
        when.tzinfo == timezone.utc
        and when.isoformat(timespec="seconds") == stamp
        and datetime(2026, 12, 14, tzinfo=timezone.utc) <= when
        <= datetime.now(timezone.utc),
        "retrieval-time",
    )
    return receipt


def frozen_bytes(candidate, raw, pin):
    validate_receipt(candidate, raw, pin)
    # Distinct version; never pass prospective pins to the v1 historical gate.
    return fs.canonical(dict(
        format=FREEZE_FORMAT,
        state="frozen",
        review=candidate,
        prospective_receipt_sha256=pin,
    ))


def verify_frozen(record, candidate, raw, pin):
    fs.require(record == frozen_bytes(candidate, raw, pin), "freeze")
    return fs.digest(record)


def gate(root, command, pin=None):
    from sentinelids.research import benchmark_ledger as ledger

    fs.require(command in ("prepare", "freeze", "check"), "command")
    store = ledger.store(root)
    fs.require(not os.path.lexists(store / "freeze-v1.json"), "v1-freeze-present")
    candidate = build_candidate(root)
    data = fs.canonical(candidate)
    sha = fs.digest(data)
    path = store / ("review-v1-1-" + sha + ".json")
    freeze = store / "freeze-v1-1.json"
    if command == "prepare":
        fs.require(not os.path.lexists(freeze), "freeze-present")
        if not path.exists():
            fs.write_new(path, data)
        fs.require(fs.snapshot(path, fs.JSON_LIMIT) == data, "review-drift")
        print("V1.1 CANDIDATE", sha)
        print("PRIVATE REVIEW FILE", path)
        print("WORST BASELINE WARM MS", candidate["worst_baseline_warm_ms"])
        print("TARGETS MS", TARGETS)
        print("PENDING independent publisher evidence and approval; NO FREEZE")
        return sha
    fs.require(fs.snapshot(path, fs.JSON_LIMIT) == data, "review-drift")
    pin = fs.token(pin)
    receipt = fs.snapshot(
        root.parent / "SentinelIDS-Review" / RECEIPT_NAME,
        16384, sha=pin, readonly=True,
    )
    record = frozen_bytes(candidate, receipt, pin)
    if command == "freeze":
        # Exclusive write. Actual independent ACL/custody review is an external gate.
        fs.write_new(freeze, record)
    result = verify_frozen(fs.snapshot(freeze, fs.JSON_LIMIT), candidate, receipt, pin)
    print("V1.1 FROZEN VERIFIED", result)
    print("No final evaluation executed; SEC-13 OPEN; release blocked")
    return result


def main(argv):
    root = Path.cwd().absolute()
    try:
        fs.require(Path(__file__).absolute() == root / TOOL, "checkout")
        fs.require(
            (len(argv) == 1 and argv[0] == "prepare")
            or (len(argv) == 2 and argv[0] in ("freeze", "check")),
            "usage",
        )
        gate(root, argv[0], argv[1] if len(argv) == 2 else None)
        return 0
    except fs.Rejected as exc:
        print("V1.1 STOP", str(exc), "; retain evidence; no final evaluation authorized")
        return 1
    except (Exception, KeyboardInterrupt):
        print("V1.1 STOP; retain evidence; no final evaluation authorized")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
