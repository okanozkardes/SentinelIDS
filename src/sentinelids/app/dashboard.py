"""Bounded, read-only aggregates for the current checked prediction result."""

from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite

from sentinelids.core.contracts import ModelReference, Prediction, PredictionResult

MAX_ROWS = 100_000
EDGES = tuple(i / 10 for i in range(1, 10))
BIN_LABELS = tuple(
    f"[{i / 10:.1f}, {(i + 1) / 10:.1f}{']' if i == 9 else ')'}"
    for i in range(10)
)


@dataclass(frozen=True, slots=True)
class Summary:
    rows: int
    normal: int
    attack: int
    bins: tuple[int, ...]

    @property
    def attack_share(self) -> float:
        return self.attack / self.rows


def summarize(result: PredictionResult) -> Summary:
    """Summarize checked rows; do not infer, evaluate, cache or persist anything.

    The UI must first reconcile the result with its current session snapshot
    using the existing core integrity check. This helper checks its own
    aggregation preconditions but does not grant trust to a result.
    """
    if (
        type(result) is not PredictionResult
        or type(result.model) is not ModelReference
        or type(result.rows) is not tuple
        or not 1 <= len(result.rows) <= MAX_ROWS
        or type(result.normal) is not int
        or type(result.attack) is not int
    ):
        raise ValueError("dashboard-integrity")
    cut = result.model.threshold
    if type(cut) is not float or not isfinite(cut) or not 0 <= cut <= 1:
        raise ValueError("dashboard-integrity")
    bins = [0] * len(BIN_LABELS)
    attacks = 0
    for key, row in enumerate(result.rows):
        if (
            type(row) is not Prediction
            or type(row.row_key) is not int
            or row.row_key != key
            or type(row.score) is not float
            or not isfinite(row.score)
            or not 0 <= row.score <= 1
            or type(row.decision) is not int
            or row.decision != int(row.score >= cut)
        ):
            raise ValueError("dashboard-integrity")
        bins[bisect_right(EDGES, row.score)] += 1
        attacks += row.decision
    count = len(result.rows)
    if attacks != result.attack or count - attacks != result.normal:
        raise ValueError("dashboard-integrity")
    return Summary(count, result.normal, attacks, tuple(bins))
