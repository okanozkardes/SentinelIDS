"""Private session state and explicit, one-shot operations over Block 20/21."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from math import isfinite
from threading import Lock
from time import monotonic
from typing import Protocol
from uuid import UUID, uuid4

from sentinelids.app import artifacts, audit
from sentinelids.core import contracts, explanations, scoring, validation
from sentinelids.core.integrity import Rejected

_WORK = Lock()
IDLE_SECONDS = 1800


class Upload(Protocol):
    file_id: str
    size: int

    def seek(self, offset: int, whence: int = 0) -> int: ...
    def read(self, size: int) -> bytes: ...


@dataclass(frozen=True, slots=True, repr=False)
class Selection:
    file_id: str | None
    family: str
    release: UUID | None = None


@dataclass(frozen=True, slots=True, repr=False)
class Snapshot:
    selection: Selection
    batch: validation.ValidatedBatch
    engine: scoring.DetectionEngine
    result: contracts.PredictionResult


@dataclass(frozen=True, slots=True, repr=False)
class State:
    snapshot: Snapshot | None = None
    evaluation: scoring.UserInputEvaluation | None = None
    local: explanations.LocalExplanation | None = None
    global_summary: explanations.GlobalExplanation | None = None
    error: str | None = None
    action: str | None = None
    run_id: UUID | None = None


class _Failure(Exception):
    pass


def _require(condition, reason="integrity"):
    if not condition:
        raise _Failure(reason)


def _admit(selection, upload, limits):
    _require(upload is not None and selection.file_id is not None, "input")
    _require(upload.file_id == selection.file_id, "stale")
    size = upload.size
    _require(type(size) is int and size > 0, "input")
    _require(size <= limits.bytes, "limit")
    # Use BytesIO length without exporting a mutable buffer or copying on reruns.
    _require(upload.seek(0, 2) == size, "limit")
    upload.seek(0)
    data = upload.read(size)
    _require(type(data) is bytes and len(data) == size, "input")
    return validation.admit_csv(data, limits=limits)


def _check(snapshot):
    batch, engine, result = snapshot.batch, snapshot.engine, snapshot.result
    _require(engine.model.family == snapshot.selection.family)
    try:
        scoring._check_result(result, batch, engine.model)
    except Exception:
        raise _Failure("integrity") from None


def _matches(value, snap):
    _require(
        value.run_id == snap.batch.run_id
        and value.input_sha256 == snap.batch.input_sha256
        and value.model == snap.engine.model
    )


def _optional(snapshot, action, number):
    engine, batch, result = snapshot.engine, snapshot.batch, snapshot.result
    _check(snapshot)
    if action == "evaluation":
        _require(batch.evaluation_eligible, "labels")
        value = engine.evaluate(batch, result)
        _require(type(value) is scoring.UserInputEvaluation)
        _matches(value, snapshot)
        _require(
            value.scope == "user-input-only"
            and value.measurement.threshold == result.model.threshold
        )
        return value
    _require(engine.model.family == "rf", "unsupported")
    _require(type(number) is int, "limit")
    if action == "local":
        _require(0 <= number < len(result.rows), "limit")
        value = explanations.explain_local(engine, batch, result, row_key=number)
    else:
        _require(1 <= number <= explanations.MAX_SAMPLE, "limit")
        value = explanations.explain_global(engine, batch, result, count=number)
    if type(value) is explanations.Unavailable:
        if value.reason in ("dense-limit", "resources"):
            raise _Failure("limit")
        if value.reason in ("shap-computation", "warning"):
            raise _Failure("computation")
        raise _Failure("integrity")
    if action == "local":
        _require(
            type(value) is explanations.LocalExplanation
            and value.row_key == number
            and value.output == result.rows[number].score
        )
    else:
        _require(
            type(value) is explanations.GlobalExplanation
            and value.requested == number
            and value.population == len(result.rows)
            and value.effective == min(number, len(result.rows))
            and value.selected_keys
            == explanations._selection(batch.row_keys, False, number)
        )
    _matches(value.evidence, snapshot)
    evidence = value.evidence
    _require(
        evidence.schema_version == batch.schema_version
        and evidence.target_class == contracts.ATTACK_LABEL
        and evidence.classes[evidence.attack_index] == evidence.target_class
        and 0 <= evidence.max_grouped_error <= explanations.ADDITIVITY_ATOL
        and 0 <= evidence.max_transformed_error <= explanations.ADDITIVITY_ATOL
        and 0 <= evidence.max_score_error <= explanations.PARITY_ATOL
        and isfinite(evidence.baseline)
    )
    features = value.contributions if action == "local" else value.importance
    _require(
        tuple(f.raw_feature for f in features) == contracts.PREDICTOR_COLUMNS
        and all(isfinite(f.value) for f in features)
    )
    return value


def _production(release, family):
    # No provisioned release identifiers. Even an unexpected return cannot enable
    # a synthetic engine in this composition.
    artifacts.load_approved(release, family)
    raise Rejected("release-disabled")


class Coordinator:
    def __init__(
        self,
        *,
        _loader: Callable = _production,
        _sink: Callable[[audit.Event], None] | None = None,
        _clock: Callable[[], float] = monotonic,
        _limits: validation.UploadLimits = validation.UploadLimits(),
    ):
        _limits.check()
        self._limits = _limits
        self._loader = _loader
        self._sink = audit.Journal() if _sink is None else _sink
        self._clock = _clock
        self._mutex = Lock()
        self._last = self._clock()
        self.selection = Selection(None, "lr")
        self.generation = 0
        self.ticket = uuid4()
        self.state = State()

    def _clear(self, selection):
        self.selection = selection
        self.generation += 1
        self.ticket = uuid4()
        self.state = State()

    def reset(self):
        with self._mutex:
            self._clear(Selection(None, "lr"))
            self._last = self._clock()

    def _expire(self):
        now = self._clock()
        expired = now - self._last >= IDLE_SECONDS or now < self._last
        if expired:
            self._clear(Selection(None, "lr"))
        self._last = now
        return expired

    def touch(self) -> bool:
        """Run before creating widgets. Return true when they must be replaced."""
        with self._mutex:
            return self._expire()

    def select(self, selection: Selection):
        with self._mutex:
            if (
                type(selection) is not Selection
                or type(selection.family) is not str
                or selection.family not in contracts.SUPPORTED_MODEL_FAMILIES
                or (
                    selection.release is not None
                    and type(selection.release) is not UUID
                )
                or (
                    selection.file_id is not None
                    and (
                        type(selection.file_id) is not str
                        or not 0 < len(selection.file_id) <= 128
                    )
                )
            ):
                self._clear(Selection(None, "lr"))
                raise ValueError("selection")
            if selection != self.selection:
                self._clear(selection)
            return self.ticket

    def _record(self, event):
        try:
            self._sink(event)
            return True
        except Exception:
            return False

    def request(
        self,
        ticket: UUID,
        action: str,
        *,
        upload: Upload | None = None,
        number: int | None = None,
    ) -> str | None:
        """Consume a session-specific ticket once. Return only a fixed error or None."""
        if type(action) is not str or action not in audit.ACTIONS:
            return "input"
        attempt = uuid4()
        event = audit.Event(action, attempt, attempt, "start")
        with self._mutex:
            if self._expire() or type(ticket) is not UUID or ticket != self.ticket:
                ok = self._record(replace(event, outcome="failed", error="stale"))
                return "stale" if ok else "audit"
            selection = self.selection
            if action == "analysis":
                self._clear(selection)
            else:
                self.ticket = uuid4()
                field = "global_summary" if action == "global" else action
                self.state = replace(self.state, **{field: None}, error=None)
            pending = self.state
            snap = pending.snapshot
            if snap is not None:
                event = replace(
                    event,
                    run=snap.batch.run_id,
                    digest=snap.batch.input_sha256,
                    version=snap.result.model.version,
                )
            current = self.ticket

        acquired = _WORK.acquire(blocking=False)
        try:
            error = None
            candidate = pending
            try:
                _require(acquired, "busy")
                _require(self._record(event), "audit")
                if action == "analysis":
                    batch = _admit(selection, upload, self._limits)
                    event = replace(event, run=batch.run_id, digest=batch.input_sha256)
                    engine = self._loader(selection.release, selection.family)
                    _require(
                        type(engine) is scoring.DetectionEngine
                        and engine.model.family == selection.family,
                        "compatibility",
                    )
                    event = replace(event, version=engine.model.version)
                    snap = Snapshot(selection, batch, engine, engine.predict(batch))
                    _check(snap)
                    candidate = State(snapshot=snap)
                else:
                    _require(snap is not None and snap.selection == selection, "stale")
                    value = _optional(snap, action, number)
                    _check(snap)
                    candidate = replace(pending, **{field: value})
            except _Failure as exc:
                error = exc.args[0]
            except validation.LimitError:
                error = "limit"
            except validation.ValidationError:
                error = "input"
            except Rejected:
                error = "blocked"
            except scoring.CompatibilityError:
                error = "compatibility"
            except Exception:
                error = "computation"

            with self._mutex:
                if current != self.ticket or self._expire():
                    error = "stale"
                if error != "audit" and not self._record(
                    replace(
                        event, outcome="ok" if error is None else "failed", error=error
                    )
                ):
                    error = "audit"
                if current == self.ticket:
                    self.state = replace(
                        candidate if error is None else pending,
                        error=error,
                        action=action,
                        run_id=event.run,
                    )
                return error
        finally:
            if acquired:
                _WORK.release()
