"""Skeleton for training-only pipeline fitting.

Fit fresh preprocessing and estimator instances within each training fold for
logistic regression, decision tree and random forest candidates. Apply learned
transforms unchanged to validation rows. Retain validation reports, warnings
and fit or convergence failures.

After freeze, refit each selected configuration on the full prepared training
partition for the prescribed seeds. Never substitute a failed candidate
silently, fit on test rows or learn from application uploads.
"""
