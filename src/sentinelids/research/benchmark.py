"""Skeleton for matched evaluation under the frozen protocol.

Require a verified freeze record and partition identity before final test
access. Compare the three fitted model families on identical ordered records,
seed schedules and workloads. Stop on cohort drift and never feed test results
back into tuning.

Capture raw metrics and resource measurements with units. Separate fit costs,
warm transformation and inference, and local and sampled explanation timings.
Retain failures and reasons for unavailable measures. Leave result publication
to the research results module.
"""
