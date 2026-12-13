"""Tiny synthetic integration tests. No external model or data files."""

import io

import joblib
import numpy as np
import pytest
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.validation import check_is_fitted

from sentinelids.core.contracts import CATEGORICAL_COLUMNS, NUMERICAL_COLUMNS
from sentinelids.core.preprocessing import SentinelPreprocessor
from sentinelids.research.protocol import build_validation_folds, summarize_folds
from sentinelids.research.training import build_model_pipeline, build_preprocessor

MODELS = {
    "lr": LogisticRegression(alpha=1.0 / 0.3, max_iter=200),
    "dt": DecisionTreeClassifier(max_depth=2, random_state=6),
    "rf": RandomForestClassifier(n_estimators=3, max_depth=2, random_state=6, n_jobs=1),
}


@pytest.mark.parametrize("family", list(MODELS))
def test_clone_discards_fit_and_preserves_configuration(development, family):
    x, y = development.predictors, development.target
    original = clone(MODELS[family]).fit(build_preprocessor(family).fit_transform(x), y)
    before = joblib.hash(original)
    one, two = (build_model_pipeline(family, original) for _ in range(2))
    assert list(one.named_steps) == ["preprocessor", "classifier"]
    assert one[0] is not two[0] and one[1] is not two[1] and one[1] is not original
    assert one[1].get_params() == original.get_params()
    for step in (*one.named_steps.values(), *clone(one).named_steps.values()):
        with pytest.raises(NotFittedError):
            check_is_fitted(step)
    one.fit(x, y)
    check_is_fitted(original)
    assert before == joblib.hash(original)
    with pytest.raises(NotFittedError):
        check_is_fitted(two[0])


@pytest.mark.parametrize("family", ["LR", "", None, 1, [], "svm"])
def test_bad_family(development, family):
    with pytest.raises(ValueError):
        build_preprocessor(family)
    with pytest.raises(ValueError):
        build_model_pipeline(family, MODELS["lr"])
    with pytest.raises(ValueError):
        SentinelPreprocessor(family).fit(development.predictors)


@pytest.mark.parametrize("family", list(MODELS))
def test_wrong_classifier(family):
    for other, model in MODELS.items():
        if other != family:
            with pytest.raises(ValueError):
                build_model_pipeline(family, model)
    for bad in (None, object(), type(MODELS[family])):
        with pytest.raises(ValueError):
            build_model_pipeline(family, bad)


def test_shared_folds_training_only_and_trusted_round_trip(development):
    d = development
    folds = build_validation_folds(d)
    membership = summarize_folds(d, folds)
    for fold in folds:
        x = d.predictors.iloc[fold.train_indices]
        y = d.target.iloc[fold.train_indices]
        valid = d.predictors.iloc[fold.validation_indices]
        for family, model in MODELS.items():
            pipe = build_model_pipeline(family, model).fit(x, y)
            prep = pipe[0]
            ct = prep.transformer_.named_transformers_
            if family == "lr":
                numbers = x[list(NUMERICAL_COLUMNS)].to_numpy(dtype=float)
                np.testing.assert_allclose(ct.numerical.mean_, numbers.mean(axis=0))
                np.testing.assert_allclose(ct.numerical.var_, numbers.var(axis=0))
            assert set(x.proto).isdisjoint(valid.proto)
            for name, cats in zip(
                CATEGORICAL_COLUMNS, ct.categorical.categories_, strict=True
            ):
                assert list(cats) == sorted(x[name].unique())
            before = joblib.hash(prep)
            expected = pipe.predict(valid)
            assert expected.shape == (len(valid),)
            mask = [
                r.transformed_index
                for r in prep.get_feature_mapping()
                if r.raw_feature == "proto"
            ]
            assert prep.transform(valid)[:, mask].nnz == 0
            assert joblib.hash(prep) == before
            if fold.fold_id == 1:
                # The only bytes loaded here were created locally in this same test.
                buf = io.BytesIO()
                joblib.dump(pipe, buf)
                buf.seek(0)
                restored = joblib.load(buf)
                np.testing.assert_array_equal(restored.predict(valid), expected)
                assert restored[0].get_feature_mapping() == prep.get_feature_mapping()
    assert summarize_folds(d, folds) == membership
