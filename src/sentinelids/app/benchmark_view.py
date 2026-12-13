"""Skeleton for read-only access to benchmark evidence.

Read only approved local index entries and verify manifest digests, member
names, schemas, types and completion. Group measurements by development,
validation and final test with protocol and units. Distinguish empty,
incomplete, incompatible and integrity-failed results.

Return records or safe failures without importing Streamlit, the coordinator
or research code. Never invoke the CLI, modify results or substitute upload
metrics for benchmark evidence.
"""
