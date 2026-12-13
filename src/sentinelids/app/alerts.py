"""Skeleton for session-scoped attack indications.

Derive exactly one alert per attack decision, keyed by run, generated row key
and model version. Reject duplicate keys and reconcile the alert count with
the attack total before returning records.

Alerts support human review. They cannot confirm an intrusion or trigger a
network response. Leave session state, display and export to their owners and
never import the coordinator.
"""
