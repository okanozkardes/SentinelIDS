"""Read-only session alert projection; never grants trust or takes action."""

from dataclasses import dataclass
from uuid import UUID

from sentinelids.app.dashboard import summarize
from sentinelids.core.contracts import SCHEMA_VERSION, ModelReference, PredictionResult


@dataclass(frozen=True, slots=True, repr=False)
class Alert:
    run_id: UUID
    row_key: int
    model_version: UUID
    score: float
    threshold: float
    decision: int = 1

    @property
    def key(self) -> tuple[UUID, int, UUID]:
        return self.run_id, self.row_key, self.model_version


def derive(result: PredictionResult) -> tuple[Alert, ...]:
    """Return one immutable indication per stored class-1 decision in row order.

    The caller must verify the current snapshot against the existing core
    integrity contract first. This adapter validates local cardinality and
    identity preconditions, not model provenance or the batch token.
    """
    if (
        type(result) is not PredictionResult
        or result.schema_version != SCHEMA_VERSION
        or type(result.run_id) is not UUID
        or type(result.model) is not ModelReference
        or type(result.model.version) is not UUID
    ):
        raise ValueError("alert-integrity")
    try:
        summary = summarize(result)
    except ValueError:
        raise ValueError("alert-integrity") from None
    records = tuple(
        Alert(result.run_id, row.row_key, result.model.version, row.score,
              result.model.threshold)
        for row in result.rows
        if row.decision == 1
    )
    # The summary already rejects duplicate or unordered row keys. Check the
    # projected composite identity and cardinality before returning any record.
    if len(records) != summary.attack or len({a.key for a in records}) != len(records):
        raise ValueError("alert-integrity")
    return records
