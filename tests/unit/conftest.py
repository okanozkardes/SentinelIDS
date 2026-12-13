"""Small deterministic fixtures shared by the Block 15.13 tests."""

import hashlib

import numpy as np
import pandas as pd
import pytest

from sentinelids.core.contracts import (
    NUMERICAL_COLUMNS,
    PREDICTOR_COLUMNS,
    SCHEMA_VERSION,
)
from sentinelids.research.dataset import TrainingDataset


@pytest.fixture
def development():
    # Each pair has equal predictors and conflicting labels. The per-group
    # protocol categories deliberately disappear from that group's fit.
    g = np.repeat(np.arange(12), 2)
    frame = pd.DataFrame(
        {
            **{c: g * (i + 1) for i, c in enumerate(NUMERICAL_COLUMNS)},
            "dur": g * 0.75 - 2,
            "proto": [f"p__{i}" for i in g],
            "service": np.where(g % 3 == 0, "-", "name_with_under_scores"),
            "state": np.where(g % 2, "FIN", "s"),
            "ct_ftp_cmd": 0,
            "is_ftp_login": 0,
        },
        columns=PREDICTOR_COLUMNS,
    )
    target = pd.Series(np.arange(len(g)) % 2, name="label")
    groups = tuple(hashlib.sha256(str(i).encode()).hexdigest() for i in g)
    return TrainingDataset(frame, target, groups, "a" * 64, SCHEMA_VERSION)
