"""Skeleton for shared binary scoring.

Apply the verified fitted pipeline to ordered predictors in bounded batches.
Preserve transformed rows and resolve the unique attack column from fitted
classes 0 and 1. Compare each unrounded score with the frozen threshold,
including equality as an attack.

Require one finite score in [0, 1] and one decision per row. Reject the entire
run on class, shape, range or alignment errors. Do not fit, load models,
create alerts or claim score calibration.
"""
