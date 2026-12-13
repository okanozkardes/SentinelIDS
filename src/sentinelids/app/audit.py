"""Skeleton for minimal private audit records at TB3.

Write allowlisted events for accepted and rejected attempts to bounded,
rotated local JSON Lines files. Retain UTC time, internal run ID, event kind,
outcome and error category, plus input digest and model version when
available.

Exclude payloads, labels, filenames, free text, secrets, explanations and
exception dumps. Return a safe storage fault without importing the coordinator
or writing fallback logs. Records cannot prove identity or guarantee
immutability.
"""
