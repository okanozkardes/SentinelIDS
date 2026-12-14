"""Single-researcher prospective evidence gate; not independent security approval."""

import importlib.util
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).absolute().parents[1] / "src"))

from sentinelids.core import integrity as fs  # noqa: E402

TOOL = "tools/block28_protocol_v12.py"
NOTE = "docs/block28_protocol_v1_2.md"
V11 = "tools/block28_protocol_v11.py"
V11_PIN = "42feecc5da052dbd7ba9ca7960b4ef3256fca0de2f551273042e2577cd09ae17"
V11_CANDIDATE = "e58ad50df1258f1c6c7b911eed2380c1db85630059326e885d9b68612376e417"
SOURCE = "https://research.unsw.edu.au/projects/unsw-nb15-dataset"
FORMAT = "sentinel-review-v1.2"
EVIDENCE = "sentinel-source-observation-v1.2"
FREEZE = "sentinel-academic-freeze-v1.2"
STATEMENT = "Single researcher hashed fresh publisher copies in a separate environment; no independent reviewer or custody."
CONFIRM = "APPROVE SINGLE RESEARCHER ACADEMIC PROTOCOL"
TARGETS = {"inference": 150, "local_rf": 200}


def file_digest(root, name):
    return fs.digest(fs.snapshot(root / name, fs.JSON_LIMIT).replace(b"\r\n", b"\n"))


def build_candidate(root, store):
    fs.require(file_digest(root, V11) == V11_PIN, "v11-gate-drift")
    spec = importlib.util.spec_from_file_location("sentinel_v11", root / V11)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    old = module.build_candidate(root)
    data = fs.canonical(old)
    fs.require(fs.digest(data) == V11_CANDIDATE, "v11-candidate-drift")
    fs.require(fs.snapshot(store / ("review-v1-1-" + V11_CANDIDATE + ".json"),
                           fs.JSON_LIMIT) == data, "v11-candidate-drift")
    return old | dict(
        format=FORMAT,
        state="awaiting-single-researcher-source-observation",
        previous_candidate_sha256=V11_CANDIDATE,
        v12_gate_sha256=file_digest(root, TOOL),
        v12_note_sha256=file_digest(root, NOTE),
        independent_human_review=False,
        independent_custody=False,
        scope="academic research only; no production or release authorization",
    )


def validate_source(candidate, raw, pin):
    fs.require(fs.digest(raw) == fs.token(pin), "source-observation-pin")
    receipt = fs.parse(raw)
    fs.require(set(receipt) == {"format", "candidate_sha256", "source", "retrieved_utc",
                              "source_split_files", "statement", "independent_human_review",
                              "independent_custody"}, "observation-fields")
    fs.require(candidate["format"] == FORMAT
               and candidate["state"] == "awaiting-single-researcher-source-observation"
               and candidate["historical"]["manifest"] is None
               and candidate["historical"]["testing"] is None
               and candidate["independent_human_review"] is False
               and candidate["independent_custody"] is False
               and candidate["latency_targets_ms"] == TARGETS
               and receipt["format"] == EVIDENCE
               and receipt["candidate_sha256"] == fs.digest(fs.canonical(candidate))
               and receipt["source"] == candidate["source"] == SOURCE
               and receipt["statement"] == STATEMENT
               and receipt["independent_human_review"] is False
               and receipt["independent_custody"] is False
               and fs.canonical(receipt["source_split_files"])
               == fs.canonical(candidate["observed_split_files"]), "prospective-source")
    with fs.guard("retrieval-time"):
        stamp = receipt["retrieved_utc"]
        when = datetime.fromisoformat(stamp)
        fs.require(when.tzinfo == timezone.utc
                   and when.isoformat(timespec="seconds") == stamp
                   and datetime(2026, 12, 14, tzinfo=timezone.utc) <= when
                   <= datetime.now(timezone.utc), "retrieval-time")
    return receipt


def frozen_bytes(candidate, raw, pin):
    validate_source(candidate, raw, pin)
    return fs.canonical(dict(format=FREEZE, state="frozen-academic-only",
                             review=candidate, source_observation_sha256=pin,
                             independent_approval=False, independent_custody=False,
                             release_authorized=False, operator_statement=CONFIRM))


def gate(root, command, pin=None, confirmation=None):
    from sentinelids.research import benchmark_ledger as ledger

    store = ledger.store(root)
    fs.require(command in ("prepare", "freeze", "check"), "command")
    for name in ("freeze-v1.json", "freeze-v1-1.json"):
        fs.require(not os.path.lexists(store / name), "earlier-freeze-present")
    candidate = build_candidate(root, store)
    data = fs.canonical(candidate)
    sha = fs.digest(data)
    path = store / ("review-v1-2-" + sha + ".json")
    freeze = store / "freeze-v1-2.json"
    if command == "prepare":
        fs.require(not os.path.lexists(freeze), "freeze-present")
        if not os.path.lexists(path):
            fs.write_new(path, data)
        fs.require(fs.snapshot(path, fs.JSON_LIMIT) == data, "review-drift")
        print("V1.2 CANDIDATE", sha)
        print("PENDING fresh publisher source observation; no independent approval; NO FREEZE")
        return sha
    fs.require(fs.snapshot(path, fs.JSON_LIMIT) == data, "review-drift")
    pin = fs.token(pin)
    receipt = fs.snapshot(store / "source-observation-v1-2.json", 16384, sha=pin)
    record = frozen_bytes(candidate, receipt, pin)
    if command == "freeze":
        fs.require(confirmation == CONFIRM, "explicit-operator-confirmation")
        fs.write_new(freeze, record)
    fs.require(fs.snapshot(freeze, fs.JSON_LIMIT) == record, "freeze-drift")
    result = fs.digest(record)
    print("V1.2 ACADEMIC FREEZE VERIFIED", result)
    print("No independent approval; no final evaluation; SEC-13 OPEN; release blocked")
    return result


def main(argv):
    try:
        root = Path.cwd().absolute()
        fs.require(Path(__file__).absolute() == root / TOOL, "checkout")
        fs.require((len(argv) == 1 and argv[0] == "prepare")
                   or (len(argv) == 2 and argv[0] in ("freeze", "check")), "usage")
        confirmation = input(CONFIRM + "\n") if argv[0] == "freeze" else None
        gate(root, argv[0], argv[1] if len(argv) == 2 else None, confirmation)
        return 0
    except fs.Rejected as exc:
        print("V1.2 STOP", str(exc), "; no final evaluation authorized")
        return 1
    except (Exception, KeyboardInterrupt):
        print("V1.2 STOP; retain evidence; no final evaluation authorized")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
