"""Descriptive analysis of the sealed Block 29 aggregate; no model or data access."""

import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

PIN = '1dac4f084ce3b4b839a0807a32d58be5c5dacb9fa75e4219f30991c796e0c7e9'
FREEZE = 'c390a7e0b2e781c9111a06104eaf8d9c4218284f5d7ba7fa1274630e251ea5cf'
MANIFEST = '8e2a858182b7946e7caba5f21431d9717843f7196458ba6392a892e3e21c0a78'
RUN = '371ee72445f54143a6a1db0d25745b5b'
MODELS = {'lr': ('LR02', 0.5), 'dt': ('DT02', 0.4), 'rf': ('RF03', 0.5)}
METRICS = ('accuracy', 'precision', 'recall', 'f1', 'roc_auc', 'fpr', 'fnr')
ROWS = 82332


def require(ok, label):
    if not ok:
        raise ValueError(label)


def unique_object(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result


def invalid_constant(value):
    raise ValueError('nonfinite JSON constant: ' + value)


def decode(raw, pin=PIN):
    require(len(raw) <= 2000000 and hashlib.sha256(raw).hexdigest() == pin, 'aggregate digest')
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def numeric(x, *, positive=False, bounded=False):
    require(type(x) in (int, float) and math.isfinite(x), 'finite number')
    require(x > 0 if positive else x >= 0, 'number range')
    require(not bounded or x <= 1, 'probability range')
    return x


def close(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=1e-12)


def describe(values):
    values = list(values)
    defined = [v for v in values if v is not None]
    return dict(n=len(defined), missing=len(values)-len(defined),
                mean=statistics.mean(defined) if defined else None,
                sd=statistics.stdev(defined) if len(defined) >= 2 else None,
                minimum=min(defined) if defined else None,
                maximum=max(defined) if defined else None)


def paired(left, right):
    """Pair by seed; expose unmatched seeds and missing observations."""
    common = sorted(left.keys() & right.keys())
    values = [left[s]-right[s] if left[s] is not None and right[s] is not None else None for s in common]
    return dict(**describe(values), left_only=sorted(left.keys()-right.keys()),
                right_only=sorted(right.keys()-left.keys()),
                missing_seeds=[s for s, v in zip(common, values) if v is None],
                positive=sum(v is not None and v > 0 for v in values),
                negative=sum(v is not None and v < 0 for v in values),
                equal=sum(v == 0 for v in values))


def timing(t):
    require(set(t) == {'total_s', 'prediction_s', 'transform_s', 'rows_per_s'}, 'timing keys')
    for v in t.values():
        numeric(v, positive=True)
    require(t['total_s'] >= t['transform_s'] + t['prediction_s'] - 1e-12, 'timing components')
    require(math.isclose(t['rows_per_s'], ROWS/t['total_s'], rel_tol=1e-12), 'throughput')


def fit_values(a):
    family = a['family']
    require((a['code'], a['threshold']) == MODELS[family], 'model configuration')
    require(a['width'] == 194 and not a['undefined'], 'width or undefined metric')
    c = a['counts']
    require(set(c) == {'tp', 'tn', 'fp', 'fn'} and all(type(v) is int and v >= 0 for v in c.values()), 'counts')
    tp, tn, fp, fn = (c[k] for k in ('tp', 'tn', 'fp', 'fn'))
    require(tp+fn == 45332 and tn+fp == 37000 and tp+fp > 0, 'class supports')
    expected = dict(accuracy=(tp+tn)/ROWS, precision=tp/(tp+fp), recall=tp/(tp+fn),
                    f1=2*tp/(2*tp+fp+fn), fpr=fp/(fp+tn), fnr=fn/(fn+tp))
    m = a['metrics']
    require(set(m) == set(METRICS), 'metric keys')
    for v in m.values():
        numeric(v, bounded=True)
    require(all(close(m[k], v) for k, v in expected.items()), 'metric reconciliation')
    numeric(a['fit_s'], positive=True)
    require(type(a['model_bytes']) is int and a['model_bytes'] > 0, 'serialized size')
    require(a['rss'] == {'method': 'unavailable: no validated process high-water counter', 'peak_bytes': None}, 'RSS contract')
    timing(a['first'])
    require(len(a['warm']) == 3, 'warm count')
    for t in a['warm']:
        timing(t)
    values = dict(m, **c, fit_s=a['fit_s'], model_bytes=a['model_bytes'])
    for k, v in a['first'].items():
        values['first_'+k] = v
        values['warm_'+k] = statistics.mean(t[k] for t in a['warm'])
    if family == 'rf':
        local = a['local_shap_s']
        require(len(local) == 4, 'local SHAP count')
        for v in [*local, a['global_shap_s']]:
            numeric(v, positive=True)
        values.update(local_first_s=local[0], local_warm_s=statistics.mean(local[1:]), global_shap_s=a['global_shap_s'])
    else:
        require(a['local_shap_s'] is None and a['global_shap_s'] is None, 'inapplicable SHAP')
    return values


def analyze(data):
    require(data['format'] == 'sentinel-block30-aggregate-v1', 'format')
    require(data['academic_freeze'] == FREEZE and data['source_manifest_sha256'] == MANIFEST, 'provenance')
    require(data['training_rows'] == 175341 and data['testing_rows'] == ROWS, 'row counts')
    numeric(data['startup_s'], positive=True)
    attempts = data['attempts']
    require([(a['seed'], a['family']) for a in attempts] == [(s, f) for s in range(42, 52) for f in MODELS], 'matched schedule')
    require(all(type(a['seed']) is int for a in attempts), 'seed type')
    by = {f: {} for f in MODELS}
    for a in attempts:
        by[a['family']][a['seed']] = fit_values(a)
    summaries = {f: {k: describe(v[k] for v in fits.values()) for k in fits[42]} for f, fits in by.items()}
    contrasts = {}
    for left, right in [('lr', 'dt'), ('lr', 'rf'), ('dt', 'rf')]:
        contrasts[left+'-'+right] = {k: paired({s: v[k] for s, v in by[left].items()},
                                              {s: v[k] for s, v in by[right].items()})
                                      for k in by[left][42] if k in by[right][42]}
    locals_warm = [v for a in attempts if a['family'] == 'rf' for v in a['local_shap_s'][1:]]
    return dict(format='sentinel-block30-statistics-v1', source_aggregate_sha256=PIN,
                source_manifest_sha256=MANIFEST, academic_freeze=FREEZE,
                training_rows=175341, testing_rows=ROWS, startup_s=data['startup_s'],
                successful_attempts=30, failed_attempts=0, unmatched_attempts=0,
                summaries=summaries, paired=contrasts,
                rf_local_warm_observations=dict(n=len(locals_warm), minimum_s=min(locals_warm), maximum_s=max(locals_warm), above_200ms=sum(v > 0.2 for v in locals_warm)),
                rss='unavailable', baseline_targets_ms={'inference': 150, 'local_rf': 200},
                baseline_worst_ms={'inference': 66.5498, 'local_rf': 75.9205},
                nfr_scope='training-only baseline; full-cohort inference not comparable; RF full-fit local SHAP reported separately')


def canonical(data):
    return (json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode('ascii')


def main():
    # Fixed private aggregate only; no arbitrary input path or output writes.
    require(len(sys.argv) == 1, 'unexpected arguments')
    path = Path('benchmarks/work/benchmark-v1') / ('block30-aggregate-'+RUN+'.json')
    sys.stdout.buffer.write(canonical(analyze(decode(path.read_bytes()))))


if __name__ == '__main__':
    main()
