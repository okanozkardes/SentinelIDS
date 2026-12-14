"""Offline verification driver only. Never installed as an application entry point."""

import sys
import warnings
from time import perf_counter

from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_info, threadpool_limits

from sentinelids.app import artifacts
from sentinelids.core import bundles, integrity
from sentinelids.research import cli, publish


def _review(session, sha, mode):
    print(
        f"B19_REVIEW_REQUIRED mode={mode} session={session} request_sha256={sha}",
        flush=True,
    )
    integrity.require(
        sys.stdin.isatty()
        and input(
            "After separate review and provisioning, enter CHECK or press Enter to stop: "
        )
        == "CHECK",
        "approval",
    )


def main(args):
    if args not in (["fixture"], ["independent"]):
        print("B19_USAGE exit=2")
        return 2
    mode = args[0]
    result = None
    stage = "preflight"
    run = {"format": "sentinel-parity-v1", "mode": mode, "started_utc": bundles.now()}
    try:
        with warnings.catch_warnings(), threadpool_limits(limits=1):
            warnings.simplefilter("error")
            pools = threadpool_info()
            integrity.require(
                pools and all(pool["num_threads"] == 1 for pool in pools), "threads"
            )
            root = cli.persistence_preflight()
            stage = "reserve"
            folder = publish.reserve(root)
            run["session"] = folder.name
            print("B19_SESSION=" + folder.name, flush=True)
            work = integrity.child(
                integrity.child(root / "benchmarks", "work"), "persistence", create=True
            )
            result = integrity.child(work, folder.name, create=True, exclusive=True)
            stage = "training-stage"
            sha, cohort, batch, originals, times = cli.stage_engineering(root, folder)
            run.update(
                request_sha256=sha, fit_positions_sha256=cohort, candidates=times
            )
            stage = "approval"
            _review(folder.name, sha, mode)
            stage = "load"
            start = perf_counter()
            loaded = artifacts.engineering_check(folder.name, sha, cohort, mode=mode)
            run["admission_seconds"] = perf_counter() - start
            stage = "compare"
            run["models"] = publish.compare(batch, originals, loaded, times)
            stage = "results"
            raw = integrity.canonical(
                dict(run, status="passed", ended_utc=bundles.now())
            )
            integrity.write_new(result / "result.json", raw)
            integrity.inventory(result, {"result.json"})
            integrity.complete(result, integrity.digest(raw))
        print(raw.decode())
        print("B19_PARITY=PASS models=3 exit=0")
        return 0
    except (Exception, KeyboardInterrupt) as error:
        category = "failure"
        if isinstance(error, integrity.Rejected):
            category = str(error)
        elif isinstance(error, KeyboardInterrupt):
            category = "interrupted"
        elif isinstance(error, Warning):
            category = (
                "convergence" if isinstance(error, ConvergenceWarning) else "warning"
            )
        if result is not None:
            try:
                failure = dict(
                    run,
                    status="failed",
                    stage=stage,
                    category=category,
                    ended_utc=bundles.now(),
                )
                integrity.write_new(
                    result / "failure.json", integrity.canonical(failure)
                )
            except Exception:
                print("B19_FAILURE_RECORD=UNAVAILABLE")
        print(f"B19_PARITY=STOP stage={stage} category={category} exit=1")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
