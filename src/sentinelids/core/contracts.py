"""Independent schema, feature, model and prediction records."""

from dataclasses import dataclass, field
from uuid import UUID

SCHEMA_VERSION = "1.0"
TARGET_COLUMN = "label"
NORMAL_LABEL = 0
ATTACK_LABEL = 1
SUPPORTED_MODEL_FAMILIES = ("lr", "dt", "rf")

PREDICTOR_COLUMNS = (
    "dur",
    "proto",
    "service",
    "state",
    "spkts",
    "dpkts",
    "sbytes",
    "dbytes",
    "rate",
    "sttl",
    "dttl",
    "sload",
    "dload",
    "sloss",
    "dloss",
    "sinpkt",
    "dinpkt",
    "sjit",
    "djit",
    "swin",
    "stcpb",
    "dtcpb",
    "dwin",
    "tcprtt",
    "synack",
    "ackdat",
    "smean",
    "dmean",
    "trans_depth",
    "response_body_len",
    "ct_srv_src",
    "ct_state_ttl",
    "ct_dst_ltm",
    "ct_src_dport_ltm",
    "ct_dst_sport_ltm",
    "ct_dst_src_ltm",
    "is_ftp_login",
    "ct_ftp_cmd",
    "ct_flw_http_mthd",
    "ct_src_ltm",
    "ct_srv_dst",
    "is_sm_ips_ports",
)
CATEGORICAL_COLUMNS = ("proto", "service", "state")
NUMERICAL_COLUMNS = tuple(c for c in PREDICTOR_COLUMNS if c not in CATEGORICAL_COLUMNS)
RAW_COLUMNS = ("id", *PREDICTOR_COLUMNS, "attack_cat", TARGET_COLUMN)
EXCLUDED_COLUMNS = frozenset(("id", "attack_cat", TARGET_COLUMN))


@dataclass(frozen=True, slots=True)
class FeatureMapping:
    """Origin of a single fitted output column, numbered from zero."""

    transformed_index: int
    transformed_name: str
    raw_feature: str
    transformer: str
    category: str | None


@dataclass(frozen=True, slots=True)
class EngineeringModel:
    """Block 19 handoff, never a release allowlist."""

    code: str
    threshold: float
    run: str
    ledger_sha256: str


ENGINEERING_MODELS = {
    "lr": EngineeringModel(
        "LR02",
        0.5,
        "c3f51e53dcbc49dd938c1129df1a3def",
        "eb369ec3a2b30c8e2c29a42f8a257153137c2625d4ae803c7d3ecd663e4a7121",
    ),
    "dt": EngineeringModel(
        "DT02",
        0.4,
        "05461b055bbf4e01b2ca33d9ea8ede8b",
        "fa9ec5f68f9c66f15baa249118441cd1fb0ec61422d2625a73394c447aabf194",
    ),
    "rf": EngineeringModel(
        "RF03",
        0.5,
        "f85c8574740947278961453eda19efd1",
        "477e00e0b1ec725db619a72f638e64e560f9c511e0bab342f60807fb298229f5",
    ),
}
BASE_REVISION = "410c36d540d82afb3f2109a2ea1a21e8059bc4db"
TRAINING_DIGEST = "bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa"
FOLD_DIGEST = "a9fdd4a21282b839936524f6483a6bcf6fef970e3bb23169c7ed71bd89c5c171"


@dataclass(frozen=True, slots=True)
class ModelReference:
    """Code-owned identity of one in-memory binding. Never grants trust."""

    family: str
    model_id: str
    version: UUID
    threshold: float


@dataclass(frozen=True, slots=True, repr=False)
class Prediction:
    row_key: int
    score: float
    decision: int


@dataclass(frozen=True, slots=True, repr=False)
class PredictionResult:
    """Internal value record. Only a checked engine return is a complete result."""

    schema_version: str
    run_id: UUID
    input_sha256: str
    model: ModelReference
    rows: tuple[Prediction, ...]
    normal: int
    attack: int
    # Opaque correlation only. No reference to features, target or estimator.
    _batch_token: object = field(compare=False)
    _row_digest: bytes = field(compare=False)
