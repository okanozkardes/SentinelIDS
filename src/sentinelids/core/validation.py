"""Skeleton for bounded CSV admission at TB1.

Treat incoming bytes as untrusted. Apply separate application and research
limits before allocating feature arrays. Check encoding, record structure,
duplicate headers, allowed columns, types, ranges and finite values. Reject
malformed or oversized inputs without partial output.

Preserve predictor order, generate row keys and retain the input digest.
Exclude id, attack_cat and label from predictors. Isolate the target. An
invalid optional upload label disables evaluation with a warning when the rest
of the batch is valid. Research requires valid targets.

Return safe failure categories without exposing rows. Never execute content,
fit a transform or accept a caller-selected file path.
"""
