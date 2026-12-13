"""Skeleton for approved local model admission at TB2.

Resolve only allowed model keys against a separately protected inventory.
Check versions, environment, configuration, fixed-root membership, file sizes
and digests before deserialization. Reject uploads, path overrides, links,
unexpected files and missing approvals.

Load only the exact verified bytes without reopening paths. Check fitted
types, dimensions, feature order and classes before scoring. Disable an
incompatible model without fallback. Keep releases read-only and return safe
failures without importing the coordinator.
"""
