"""Run only by the independent reviewer on independently obtained source copies."""

import argparse
import hashlib
import json
import os
import stat
from datetime import datetime, timezone
from pathlib import Path

SOURCE = "https://research.unsw.edu.au/projects/unsw-nb15-dataset"
STATEMENT = (
    "Independent reviewer compared fresh publisher split bytes, archived the "
    "manifest and approved the exact prospective review before final evaluation."
)
CONFIRM = "I independently obtained and verified the publisher files and approved this exact candidate"


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def require(condition):
    if not condition:
        raise ValueError("independent review prerequisite")


def read_hash(path, limit, payload=False):
    path = path.absolute()
    require(".." not in path.parts and not path.drive.startswith("\\\\"))
    for parent in reversed(path.parents):
        s = parent.lstat()
        require(stat.S_ISDIR(s.st_mode) and not getattr(s, "st_file_attributes", 0) & 1024)
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1
            and not getattr(s, "st_file_attributes", 0) & 1024
            and 0 < s.st_size <= limit)
    with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0)
                           | getattr(os, "O_NOFOLLOW", 0)), "rb") as f:
        require(os.path.samestat(s, os.fstat(f.fileno())))
        if payload:
            data = f.read(s.st_size + 1)
            require(len(data) == s.st_size)
            sha = hashlib.sha256(data).hexdigest()
        else:
            data = None
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        final = os.fstat(f.fileno())
        require(os.path.samestat(s, final) and final.st_size == s.st_size
                and final.st_mtime_ns == s.st_mtime_ns)
    return dict(sha256=sha, size=s.st_size), data


def review(candidate_path, pin, manifest_path, training_path, testing_path, utc, output):
    # The file and provenance must be checked independently by the reviewer.
    meta, raw = read_hash(candidate_path, 1 << 20, payload=True)
    require(meta["sha256"] == pin)
    candidate = json.loads(raw)
    require(canonical(candidate) == raw
            and candidate["format"] == "sentinel-review-v1.1"
            and candidate["state"] == "awaiting-independent-source-and-approval"
            and candidate["source"] == SOURCE
            and candidate["historical"]["manifest"] is None
            and candidate["historical"]["testing"] is None)
    when = datetime.fromisoformat(utc)
    require(when.tzinfo == timezone.utc and when.isoformat(timespec="seconds") == utc
            and datetime(2026, 12, 14, tzinfo=timezone.utc) <= when <= datetime.now(timezone.utc))
    require(training_path.name == "UNSW_NB15_training-set.csv"
            and testing_path.name == "UNSW_NB15_testing-set.csv"
            and manifest_path.name == "dataset_sha256.csv")
    train, _ = read_hash(training_path, 128 << 20)
    test, _ = read_hash(testing_path, 128 << 20)
    manifest, _ = read_hash(manifest_path, 64 << 10)
    require(dict(training=train, testing=test) == candidate["observed_split_files"]
            and manifest["sha256"] == candidate["observed_manifest_sha256"])
    receipt = canonical(dict(
        format="sentinel-prospective-approval-v1.1",
        candidate_sha256=pin,
        source=SOURCE,
        retrieved_utc=utc,
        source_split_files=dict(training=train, testing=test),
        archived_manifest_sha256=manifest["sha256"],
        statement=STATEMENT,
    ))
    require(output.name == "approval-v1-1.json")
    # Use a separately protected reviewer-owned directory; never write in project.
    for parent in (output.absolute().parent, *output.absolute().parent.parents):
        s = parent.lstat()
        require(stat.S_ISDIR(s.st_mode) and not getattr(s, "st_file_attributes", 0) & 1024)
    with output.open("xb") as stream:
        require(stream.write(receipt) == len(receipt))
        stream.flush()
        os.fsync(stream.fileno())
    require(read_hash(output, 16384)[0]["sha256"] == hashlib.sha256(receipt).hexdigest())
    return hashlib.sha256(receipt).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("candidate", "manifest", "training", "testing", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--candidate-sha", required=True)
    parser.add_argument("--retrieved-utc", required=True)
    a = parser.parse_args()
    if input("Only the independent reviewer: type the following exactly:\n" + CONFIRM + "\n") != CONFIRM:
        raise SystemExit("STOP not approved")
    try:
        pin = review(a.candidate, a.candidate_sha, a.manifest, a.training,
                     a.testing, a.retrieved_utc, a.output)
    except (Exception, KeyboardInterrupt):
        raise SystemExit("STOP independent review failed; do not freeze") from None
    print("REVIEW RECEIPT SHA256", pin)
    print("Protect the receipt and parent, retain source acquisition evidence; convey pin independently.")


if __name__ == "__main__":
    main()
