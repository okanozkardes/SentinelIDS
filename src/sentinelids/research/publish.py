"""Skeleton for candidate model bundle staging.

Stage a versioned, self-contained fitted pipeline for each model family with
its schema, feature map, decision policy, environment and protocol references.
Inventory member sizes and digests and submit complete candidates for separate
approval.

Abort incomplete publication. Keep staging outside application access. This
module cannot authorize its own TB2 trust reference or select a release by
final test rank.
"""
