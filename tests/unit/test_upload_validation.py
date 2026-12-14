"""Small, generated TB1 cases. No external inputs."""

import csv
import gzip
import hashlib
import io
import itertools
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from sentinelids.core import contracts as c
from sentinelids.core import validation as v

BASE = dict.fromkeys(c.NUMERICAL_COLUMNS, "0") | dict(
    proto="τcp",
    service="-",
    state='s,"x"',
    dur="+.25e+2",
    label="1",
    id="opaque-private",
    attack_cat="unused\r\nsecond",
)


def payload(*changes, cols=c.RAW_COLUMNS, eol="\n"):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator=eol)
    w.writerow(cols)
    for override in changes or ({},):
        r = BASE | override
        w.writerow([r.get(k, "1") for k in cols])
    return buf.getvalue().encode()


@pytest.mark.parametrize("bits", list(itertools.product((False, True), repeat=3)))
@pytest.mark.parametrize("reverse", [False, True])
def test_optional_columns(bits, reverse):
    cols = c.PREDICTOR_COLUMNS + tuple(
        k for k, b in zip(("id", "attack_cat", "label"), bits) if b
    )
    raw = payload(
        {}, {"dur": "-1."}, {}, cols=cols[::-1] if reverse else cols, eol="\r\n"
    )
    if reverse:
        raw = b"\xef\xbb\xbf" + raw
    b = v.admit_csv(raw)
    assert b.schema_version == "1.0" and b.run_id.version == 4
    assert b.input_sha256 == hashlib.sha256(raw).hexdigest()
    assert b.run_id != v.admit_csv(raw).run_id
    assert b.row_keys == (0, 1, 2)
    x, y = b.snapshot()
    assert tuple(x.columns) == c.PREDICTOR_COLUMNS
    assert list(x.dur) == [25, -1, 25]
    assert all(x[k].dtype == np.float64 for k in c.NUMERICAL_COLUMNS)
    assert list(x.state) == [BASE["state"]] * 3 and x.proto[0] == "τcp"
    assert x.service[0] == "-"
    assert b.evaluation_eligible == bits[2]
    if bits[2]:
        assert y.index.equals(x.index) and list(y) == [1, 1, 1]
        y.iloc[0] = 0
        assert b.target.iloc[0] == 1
    else:
        assert y is None and b.evaluation_reason == "label-absent"
    x.iloc[0, 0] = 900
    assert b.predictors.iloc[0, 0] == 25
    assert BASE["proto"] not in repr(b)
    assert BASE["id"] not in repr(b)


@pytest.mark.parametrize("bad", ["", "01", " 1", "1.0", "-0", "2", "０", "a\nb"])
def test_warning_is_batch_wide(bad):
    b = v.admit_csv(payload({}, {"label": bad}, {"label": "0"}))
    assert b.target is None and b.evaluation_reason == "invalid-label"
    assert b.warning == "Invalid or missing labels. Evaluation disabled for this batch."
    assert not b.evaluation_eligible
    pd.testing.assert_frame_equal(
        b.predictors, v.admit_csv(payload({}, {}, {})).predictors
    )


@pytest.mark.parametrize(
    "cols",
    [
        c.PREDICTOR_COLUMNS[1:],
        (*c.PREDICTOR_COLUMNS, "dur"),
        ("Dur", *c.PREDICTOR_COLUMNS[1:]),
        ("dur ", *c.PREDICTOR_COLUMNS[1:]),
        (*c.PREDICTOR_COLUMNS, "threshold"),
        (*c.PREDICTOR_COLUMNS, "label", "label"),
        (*c.PREDICTOR_COLUMNS, "id", "id"),
        (*c.PREDICTOR_COLUMNS, "attack_cat", "attack_cat"),
    ],
)
def test_reject_headers(cols):
    with pytest.raises(v.InputError, match="header"):
        v.admit_csv(payload(cols=cols))


@pytest.mark.parametrize(
    "raw",
    [
        None,
        b"",
        bytearray(b"x"),
        memoryview(b"x"),
        "private.csv",
        b"\xef\xbb\xbf",
        gzip.compress(payload()),
        b"PK\x03\x04",
        payload().replace(b"opaque", b"\xff"),
        payload().replace(b"opaque", b"\x00"),
        payload().replace(b"opaque", b'pr"iv'),
        payload().replace(b"opaque", b'"abc"x'),
        payload().replace(b"opaque", b'"'),
        payload().split(b"\n")[0],
        payload() + b"\n",
        payload() + b"1,2\n",
        payload().replace(b"opaque-private,", b""),
        payload().replace(b",", b";"),
        payload().replace(b"\n", b"\r"),
        payload() + b'"open',
        payload() + b"\xff",
        payload().replace(b'"s,""x"""', b'"s" "x"'),
    ],
    ids=lambda _: "invalid",
)
def test_invalid_input(raw):
    with pytest.raises(v.InputError) as err:
        v.admit_csv(raw)
    assert "private" not in repr(err.value)
    assert err.value.__context__ is None


@pytest.mark.parametrize(
    "value",
    [
        "",
        "NaN",
        "Inf",
        "-inf",
        "0x10",
        ".",
        "1e",
        " 0",
        "1_0",
        "2 3",
        "1\n",
        "０",
        "1.0e309",
        "=2",
        "1,2",
        "--3",
    ],
)
def test_numeric(value):
    with pytest.raises(v.InputError, match="numeric"):
        v.admit_csv(payload({"dur": value, "label": "bad"}))


@pytest.mark.parametrize(
    "value", ["", "\n", " ", " =SUM", "-1", " -", " +1", "@x", "x\x1b", "a\u200b"]
)
def test_category(value):
    with pytest.raises(v.InputError, match="category"):
        v.admit_csv(payload({"state": value}))


def test_exact_limits_and_next_unit():
    assert (
        v.MAX_BYTES,
        v.MAX_ROWS,
        v.MAX_RECORD_BYTES,
        v.MAX_FIELD_BYTES,
        v.MAX_FIELDS,
    ) == (67_108_864, 100_000, 65536, 4096, 45)
    raw = payload({}, {})
    v.admit_csv(raw, limits=v.UploadLimits(bytes=len(raw), rows=2))
    with pytest.raises(v.LimitError, match="byte-limit"):
        v.admit_csv(raw + b"\xff", limits=v.UploadLimits(bytes=len(raw)))
    with pytest.raises(v.LimitError, match="row-limit"):
        v.admit_csv(raw + b'"', limits=v.UploadLimits(rows=2))
    for n in (4096, 4097):
        data = payload({"id": "é" * 2048 + "x" * (n - 4096)})
        if n == 4096:
            v.admit_csv(data)
        else:
            with pytest.raises(v.LimitError, match="field-limit"):
                v.admit_csv(data)
    # Wire bytes include quotes, escaped quotes and embedded newlines.
    big = dict.fromkeys(c.NUMERICAL_COLUMNS[:16], "0" * 4000)
    base = {"id": "a\nb"} | big

    def record(k):
        return payload(base | {"id": "a\nb" + "x" * k}).split(b"\n", 1)[1][:-1]

    pad = 65536 - len(record(0))
    header = payload().split(b"\n")[0] + b"\n"
    v.admit_csv(header + record(pad) + b"\r\n")
    with pytest.raises(v.LimitError, match="record-limit"):
        v.admit_csv(header + record(pad + 1))
    with pytest.raises(v.LimitError, match="column-limit"):
        v.admit_csv(b"," * 100000)
    with pytest.raises(v.LimitError, match="field-limit"):
        v.admit_csv(b'"' + b"x\n" * 100000)
    with pytest.raises(v.LimitError, match="field-limit"):
        v.admit_csv(payload({"id": '"' * 2048}))
    v.admit_csv(payload({"id": '"' * 2047}))


@pytest.mark.parametrize("key", ["bytes", "rows", "field", "record"])
@pytest.mark.parametrize("value", [True, 0, -1, 1.2, None, 10**10])
def test_cannot_enlarge_or_disable(key, value):
    with pytest.raises(v.LimitError, match="invalid-budget"):
        v.admit_csv(payload(), limits=replace(v.UploadLimits(), **{key: value}))


def test_csv_environment_and_structural_priority():
    before = csv.field_size_limit()
    raw = payload({"id": "=ignored", "label": "bad", "attack_cat": ""})
    assert v.admit_csv(raw.rstrip(b"\n")).evaluation_reason == "invalid-label"
    with pytest.raises(v.InputError):
        v.admit_csv(raw.rstrip(b"\n") + b'"')
    assert csv.field_size_limit() == before
