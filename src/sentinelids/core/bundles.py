"""Engineering-only bundle contract shared across TB2. No deserialization."""

import platform
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas
import scipy
import sklearn
import threadpoolctl
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.tree._tree import Tree

from . import contracts as c
from . import integrity as io
from .integrity import canonical, guard, require, token
from .preprocessing import SentinelPreprocessor
from .validation import is_safe_category

PINS = {
    "python": "3.12.16",
    "numpy": "2.5.5",
    "pandas": "3.1.2",
    "scipy": "1.18.1",
    "scikit-learn": "1.10.0",
    "joblib": "1.6.0",
    "threadpoolctl": "3.8.0",
}
TYPES = {
    "lr": LogisticRegression,
    "dt": DecisionTreeClassifier,
    "rf": RandomForestClassifier,
}
PURPOSE = "development-engineering-only"
FIT_ROWS = 140274
WIDTH = 193
MEMBERS = {"request.json", *c.SUPPORTED_MODEL_FAMILIES}
PAYLOAD = {"manifest.json", "pipeline.joblib"}


def environment():
    versions = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pandas.__version__,
        "scipy": scipy.__version__,
        "scikit-learn": sklearn.__version__,
        "joblib": joblib.__version__,
        "threadpoolctl": threadpoolctl.__version__,
    }
    require(versions == PINS, "environment")
    return dict(
        versions=versions,
        system=platform.system(),
        release=platform.release(),
        machine=platform.machine(),
        implementation=platform.python_implementation(),
    )


def source_digest():
    root = Path(__file__).absolute().parents[1]
    files = {
        p.relative_to(root).as_posix(): io.digest(io.snapshot(p, io.JSON_LIMIT))
        for p in root.rglob("*.py")
    }
    require("core/bundles.py" in files, "environment")
    return io.digest(canonical(files))


def parameters(key):
    # Independent reader contract. Research also checks the entire pinned API.
    settings = {
        "lr": dict(alpha=0.1, solver="lbfgs", max_iter=2000, random_state=42),
        "dt": dict(max_depth=12, random_state=42),
        "rf": dict(max_depth=24, n_estimators=50, n_jobs=1, random_state=42),
    }
    return TYPES[key](**settings[key]).get_params(deep=False)


def now():
    return datetime.now(UTC).isoformat(timespec="microseconds")


def _utc(value):
    stamp = datetime.fromisoformat(value)
    require(stamp.tzinfo == UTC and stamp.isoformat(timespec="microseconds") == value)
    return value


def check_mapping(rows):
    require(type(rows) is list and len(rows) == WIDTH)
    expected = [
        c.FeatureMapping(i, "numerical__" + name, name, "numerical", None)
        for i, name in enumerate(c.NUMERICAL_COLUMNS)
    ]
    for name in c.CATEGORICAL_COLUMNS:
        values = [r["category"] for r in rows if r["raw_feature"] == name]
        require(
            values
            and all(is_safe_category(x) and len(x) <= 128 for x in values)
            and values == sorted(set(values))
        )
        for value in values:
            expected.append(
                c.FeatureMapping(
                    len(expected),
                    f"categorical__{name}_{value}",
                    name,
                    "categorical",
                    value,
                )
            )
    require(canonical({"map": rows}) == canonical({"map": list(map(asdict, expected))}))
    return rows


def manifest(key, session, cohort, created, mapping, size, sha):
    """Construct the only admissible record. Compare serialized bytes, including types."""
    model = c.ENGINEERING_MODELS[key]
    require(type(size) is int and 0 < size <= io.MODEL_LIMIT, "size")
    return dict(
        format="sentinel-candidate-v1",
        pipeline_version="pp110-v1",
        schema_version=c.SCHEMA_VERSION,
        session=token(session, 32),
        candidate_id=session + "-" + model.code,
        release_id=None,
        purpose=PURPOSE,
        protocol="grouped-development-v1-unfrozen",
        explainer="pending-block-21",
        background="pending-block-21",
        family=key,
        code=model.code,
        classifier=TYPES[key].__name__,
        parameters=parameters(key),
        seed=42,
        threshold=model.threshold,
        decision=">=",
        classes=[0, 1],
        class_mapping={"normal": 0, "attack": 1},
        raw_schema=list(c.PREDICTOR_COLUMNS),
        matrix="csr-float64",
        mapping=check_mapping(mapping),
        training_sha256=c.TRAINING_DIGEST,
        membership_sha256=c.FOLD_DIGEST,
        scope="training-fold-1-fit-only",
        fold_seed=42,
        fit_rows=FIT_ROWS,
        fit_positions_sha256=token(cohort),
        development=asdict(model),
        base_commit=c.BASE_REVISION,
        working_source_sha256=source_digest(),
        environment=environment(),
        created_utc=_utc(created),
        artifact=dict(
            name="pipeline.joblib",
            serializer="joblib",
            protocol=5,
            compression=0,
            mmap=False,
            size=size,
            sha256=token(sha),
        ),
    )


def reference(data, record):
    return dict(
        manifest_sha256=io.digest(data),
        manifest_size=len(data),
        mapping_sha256=io.digest(canonical({"map": record["mapping"]})),
        artifact=record["artifact"],
        candidate_id=record["candidate_id"],
    )


def request(session, cohort, models):
    require(set(models) == set(TYPES))
    return dict(
        format="sentinel-review-v1",
        purpose=PURPOSE,
        release_id=None,
        session=token(session, 32),
        fit_positions_sha256=token(cohort),
        models=models,
    )


def inspect_candidate(folder, key, session, cohort, ref):
    with guard("compatibility"):
        require(type(key) is str and key in TYPES)
        path = io.child(folder, key)
        io.inventory(path, PAYLOAD)
        raw = io.snapshot(
            path / "manifest.json",
            io.JSON_LIMIT,
            size=ref["manifest_size"],
            sha=ref["manifest_sha256"],
        )
        doc = io.parse(raw)
        item = doc["artifact"]
        expected = manifest(
            key,
            session,
            cohort,
            doc["created_utc"],
            doc["mapping"],
            item["size"],
            item["sha256"],
        )
        require(
            raw == canonical(expected)
            and canonical(ref) == canonical(reference(raw, expected))
        )
        data = io.snapshot(
            path / "pipeline.joblib",
            io.MODEL_LIMIT,
            size=item["size"],
            sha=item["sha256"],
        )
        require(data.startswith(b"\x80\x05") and data.endswith(b"."), "format")
        return doc, data


def _tree(model, width, depth):
    tree = model.tree_
    require(
        type(tree) is Tree
        and tree.n_features == model.n_features_in_ == width
        and tree.n_outputs == model.n_outputs_ == 1
        and model.n_classes_ == 2
        and tree.n_classes.tolist() == [2]
        and 0 <= tree.max_depth <= depth
        and 1 <= tree.node_count <= 2 * FIT_ROWS - 1
        and np.isfinite(tree.value).all()
        and np.isfinite(tree.threshold).all()
        and np.all(
            (tree.feature == -2) | ((tree.feature >= 0) & (tree.feature < width))
        )
    )


def fitted(pipe, key):
    """Defense in depth after admission, also required before serialization."""
    with guard("fitted"):
        require(
            type(pipe) is Pipeline
            and pipe.memory is None
            and pipe.transform_input == ("X_val",)
            and pipe.verbose is False
            and type(pipe.steps) is list
            and [name for name, _ in pipe.steps] == ["preprocessor", "classifier"]
        )
        pre, model = pipe[0], pipe[1]
        require(
            type(pre) is SentinelPreprocessor
            and pre.model_family == key
            and type(model) is TYPES[key]
        )
        ct = pre.transformer_
        require(
            type(ct) is ColumnTransformer
            and ct.n_features_in_ == len(c.PREDICTOR_COLUMNS)
            and type(ct.named_transformers_["categorical"]) is OneHotEncoder
            and type(ct.named_transformers_["numerical"])
            is (StandardScaler if key == "lr" else FunctionTransformer)
        )
        if key == "lr":
            require(
                np.all(ct.named_transformers_["numerical"].n_samples_seen_ == FIT_ROWS)
            )
        rows = check_mapping([asdict(r) for r in pre.get_feature_mapping()])
        require(canonical(model.get_params(deep=False)) == canonical(parameters(key)))
        require(
            type(model.classes_) is np.ndarray
            and model.classes_.dtype.kind in "iu"
            and model.classes_.tolist() == [0, 1]
            and model.n_features_in_ == len(rows)
        )
        if key == "lr":
            require(
                model.coef_.shape == (1, len(rows))
                and model.intercept_.shape == (1,)
                and np.isfinite(model.coef_).all()
                and np.isfinite(model.intercept_).all()
                and model.n_iter_.shape == (1,)
                and model.n_iter_.dtype.kind in "iu"
                and 0 <= model.n_iter_[0] < model.max_iter
                and model.solver_ == "lbfgs"
            )
        elif key == "dt":
            _tree(model, len(rows), model.max_depth)
            require(model.tree_.n_node_samples[0] == FIT_ROWS)
        else:
            require(
                model.n_classes_ == 2
                and model.n_outputs_ == 1
                and model._n_samples == FIT_ROWS
                and len(model.estimators_) == 50
                and len(set(map(id, model.estimators_))) == 50
            )
            seeds = np.random.RandomState(42).randint(np.iinfo(np.int32).max, size=50)
            for tree, seed in zip(model.estimators_, seeds, strict=True):
                require(
                    type(tree) is DecisionTreeClassifier
                    and tree.classes_.tolist() == [0.0, 1.0]
                )
                expected = DecisionTreeClassifier(
                    max_depth=24, max_features="sqrt", random_state=int(seed)
                )
                require(
                    canonical(tree.get_params(deep=False))
                    == canonical(expected.get_params(deep=False))
                )
                _tree(tree, len(rows), 24)
        return rows
