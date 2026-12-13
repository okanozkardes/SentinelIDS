"""Skeleton for versioned research result sets.

Validate measurement types, units, unique run keys, split identities,
provenance and file digests. Stage CSV measurements and a JSON manifest in a
new run directory. Refuse collisions or partial writes and mark completion
only after validation.

Prepare reviewed run-level extracts for read-only application access through
the approved index. Keep row-level predictions, private membership and
unfinished runs out of published results. Never import the application.
"""
