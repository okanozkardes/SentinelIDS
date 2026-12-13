"""Skeleton for binary evaluation shared by both workflows.

Check alignment of targets, decisions and scores. Treat attack as positive.
Use binary decisions and targets for confusion counts, accuracy, precision,
recall, F1 and the false positive and false negative rates. Use unrounded
attack scores and targets for ROC-AUC when both classes are present.

Reject mismatched rows. Preserve reasons for undefined measures, including
zero denominators and single-class ROC-AUC. Callers control evaluation
eligibility and persistence. This module never fits or selects a model.
"""
