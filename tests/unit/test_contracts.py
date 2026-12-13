"""Check shared schema identity and static import boundaries."""

import ast
from importlib.util import resolve_name
from pathlib import Path

from sentinelids.core import contracts as c
from sentinelids.research import dataset, eda


def test_schema():
    raw = tuple(
        """
    id dur proto service state spkts dpkts sbytes dbytes rate sttl dttl sload dload
    sloss dloss sinpkt dinpkt sjit djit swin stcpb dtcpb dwin tcprtt synack ackdat
    smean dmean trans_depth response_body_len ct_srv_src ct_state_ttl ct_dst_ltm
    ct_src_dport_ltm ct_dst_sport_ltm ct_dst_src_ltm is_ftp_login ct_ftp_cmd
    ct_flw_http_mthd ct_src_ltm ct_srv_dst is_sm_ips_ports attack_cat label
    """.split()
    )
    assert c.RAW_COLUMNS == raw and len(raw) == 45
    assert c.PREDICTOR_COLUMNS == raw[1:-2] and len(set(c.PREDICTOR_COLUMNS)) == 42
    assert c.EXCLUDED_COLUMNS == {"id", "label", "attack_cat"}
    assert not c.EXCLUDED_COLUMNS.intersection(c.PREDICTOR_COLUMNS)
    assert c.CATEGORICAL_COLUMNS == ("proto", "service", "state")
    assert c.NUMERICAL_COLUMNS == (raw[1], *raw[5:-2])
    assert len(c.NUMERICAL_COLUMNS) == 39
    assert (c.SCHEMA_VERSION, c.TARGET_COLUMN, c.NORMAL_LABEL, c.ATTACK_LABEL) == (
        "1.0",
        "label",
        0,
        1,
    )
    assert c.SUPPORTED_MODEL_FAMILIES == ("lr", "dt", "rf")
    assert dataset._PREDICTORS is eda._FEATURES is c.PREDICTOR_COLUMNS
    assert dataset._COLUMNS is eda._COLUMNS is c.RAW_COLUMNS
    assert dataset._EXCLUDED is c.EXCLUDED_COLUMNS
    assert dataset._CATEGORICAL == frozenset(c.CATEGORICAL_COLUMNS)
    assert isinstance(dataset._CATEGORICAL, frozenset)


def _imports(path, package):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        if isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            yield from (base + "." + a.name for a in node.names)


def test_import_directions():
    root = Path(c.__file__).parents[1]
    for path in root.rglob("*.py"):
        rel = path.relative_to(root)
        layer = rel.parts[0]
        package = ".".join(("sentinelids", *rel.parent.parts))
        for name in _imports(path, package):
            parts = name.split(".")
            if parts[0] == "streamlit":
                assert rel.as_posix() == "app/ui.py"
            if parts[0] == "sentinelids":
                assert rel.as_posix() != "core/contracts.py"
                parts = parts[1:]
            if parts and parts[0] in {"research", "app"}:
                assert layer == parts[0], (rel, name)
