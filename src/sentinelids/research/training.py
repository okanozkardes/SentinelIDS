"""Fresh pipeline factories. Training orchestration remains future work.

Fit fresh preprocessing and estimator instances within each training fold for
logistic regression, decision tree and random forest candidates. Apply learned
transforms unchanged to validation rows. Retain validation reports, warnings
and fit or convergence failures.

After freeze, refit each selected configuration on the full prepared training
partition for the prescribed seeds. Never substitute a failed candidate
silently, fit on test rows or learn from application uploads.
"""

from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from sentinelids.core.preprocessing import SentinelPreprocessor, validate_model_family

_CLASSIFIERS = {
    "lr": LogisticRegression,
    "dt": DecisionTreeClassifier,
    "rf": RandomForestClassifier,
}


def build_preprocessor(model_family: str) -> SentinelPreprocessor:
    """Return a new, validated, unfitted preprocessing profile."""
    validate_model_family(model_family)
    return SentinelPreprocessor(model_family)


def build_model_pipeline(model_family: str, classifier) -> Pipeline:
    """Preserve constructor settings only. Accept the three declared estimator classes."""
    preprocessor = build_preprocessor(model_family)
    if type(classifier) is not _CLASSIFIERS[model_family]:
        raise ValueError("Classifier does not match the requested model family.")
    return Pipeline([("preprocessor", preprocessor), ("classifier", clone(classifier))])
