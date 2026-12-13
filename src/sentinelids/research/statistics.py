"""Skeleton for paired benchmark summaries.

Match runs by partition, cohort, seed schedule and workload. Summarize success
and failure counts, means, sample dispersion and paired differences where
defined. Identify missing pairs and unsupported comparisons.

Repeated seeds on the same records do not establish independent network
samples. Restrict inference to justified, predeclared methods and sampling
units. Otherwise report descriptive results and their limits without selecting
favorable reruns.
"""
