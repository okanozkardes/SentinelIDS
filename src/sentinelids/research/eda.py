"""Skeleton for training-side exploratory analysis.

Summarize class balance, missingness, ranges, category frequencies, overlap
and both exact-row and predictor-only duplicates in development data. Flag
unresolved quality or grouping issues before dependent analysis proceeds.

Keep exploration on training records. Leave cross-partition integrity checks
to the designated review. Never change source rows, expose test outcomes or
silently choose a cleaning policy.
"""
