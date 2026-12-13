"""Shared predictor contract and fitted feature identities.

Future contracts will describe versioned schemas, releases, validated batches,
predictions, alerts, attributions, audit events, benchmark results and safe failures. Check
required fields, permitted values and version compatibility before accepting a
record.

Keep these definitions independent of all other project modules. Leave
parsing, persistence and workflow decisions to their owners. Concrete
interfaces remain open.
"""

from dataclasses import dataclass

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
