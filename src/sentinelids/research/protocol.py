"""Skeleton for experimental design and protocol freeze.

Record common training-fold membership, seeds, candidate settings and
validation selection rules. Use attack F1 with predeclared tie handling and
report recall and false positive rate. Reject overlapping fold assignments and
prohibited predictors.

Freeze the chosen configurations, feature policy, thresholds, release seed,
sampling rules, metrics, statistical plan and tolerances before final scoring.
Require a complete versioned freeze record and digest. Never use test outcomes
for selection.
"""
