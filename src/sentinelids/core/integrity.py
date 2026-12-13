"""Skeleton for input and artifact integrity checks.

Compare SHA-256 digests against independently protected references. Stream
large research inputs and retain the exact bounded model bytes verified for
TB2. Reject missing references, unsafe paths, symbolic links and mismatches
before use.

A matching digest alone cannot establish provenance. Leave approval and
deserialization to their respective owners. Never reopen a checked path to
supply model bytes.
"""
