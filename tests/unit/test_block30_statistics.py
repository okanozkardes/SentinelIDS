"""Synthetic-only tests for the Block 30 descriptive calculations."""

import hashlib
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('b30', Path(__file__).resolve().parents[2] / 'tools/block30_statistics.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def fixture():
    def row(family, seed):
        code, threshold = b.MODELS[family]
        tp, fn, tn, fp = 40000, 5332, 30000, 7000
        counts = dict(tp=tp, fn=fn, tn=tn, fp=fp)
        metrics = dict(accuracy=(tp+tn)/b.ROWS, precision=tp/(tp+fp), recall=tp/(tp+fn),
                       f1=2*tp/(2*tp+fp+fn), fpr=fp/(fp+tn), fnr=fn/(fn+tp), roc_auc=0.9)
        t = dict(total_s=2.0, prediction_s=0.2, transform_s=1.5, rows_per_s=b.ROWS/2)
        return dict(family=family, seed=seed, code=code, threshold=threshold, counts=counts, metrics=metrics,
                    width=194, undefined={}, first=t.copy(), warm=[t.copy() for _ in range(3)],
                    fit_s=3.0, model_bytes=100, rss={'method': 'unavailable: no validated process high-water counter', 'peak_bytes': None},
                    local_shap_s=[0.9, 0.1, 0.2, 0.3] if family == 'rf' else None,
                    global_shap_s=4.0 if family == 'rf' else None)
    return dict(format='sentinel-block30-aggregate-v1', academic_freeze=b.FREEZE, source_manifest_sha256=b.MANIFEST,
                training_rows=175341, testing_rows=b.ROWS, startup_s=1.0,
                attempts=[row(f, s) for s in range(42, 52) for f in b.MODELS])


def test_describe_sample_sd():
    assert b.describe([1, 2, 3]) == dict(n=3, missing=0, mean=2, sd=1, minimum=1, maximum=3)


@pytest.mark.parametrize('values,n,sd', [([2, 2], 2, 0), ([None, 3], 1, None), ([None], 0, None), ([], 0, None)])
def test_missing_and_zero(values, n, sd):
    result = b.describe(values)
    assert result['n'] == n and result['sd'] == sd


def test_pairs_by_seed():
    result = b.paired({42: 2, 43: 1, 44: None}, {44: 1, 42: 1, 45: 0})
    assert result['mean'] == 1 and result['n'] == 1 and result['missing_seeds'] == [44]
    assert result['left_only'] == [43] and result['right_only'] == [45]


def test_fit_level_aggregation():
    d = fixture()
    d['attempts'][0]['warm'][0].update(total_s=4, rows_per_s=b.ROWS/4)
    s = b.analyze(d)
    assert s['summaries']['lr']['warm_total_s']['n'] == 10
    assert s['summaries']['lr']['warm_total_s']['mean'] == pytest.approx((9*2+8/3)/10)
    assert s['paired']['lr-dt']['warm_total_s']['mean'] == pytest.approx((8/3-2)/10)
    assert s['summaries']['rf']['local_warm_s']['mean'] == pytest.approx(0.2)
    assert s['rf_local_warm_observations']['above_200ms'] == 10
    assert s['summaries']['rf']['global_shap_s']['n'] == 10


@pytest.mark.parametrize('mutation', ['schedule', 'freeze', 'counts', 'metric', 'auc', 'warm', 'throughput', 'shap', 'rss', 'threshold', 'negative', 'nan', 'width', 'undefined'])
def test_reject_drift(mutation):
    d = fixture()
    a = d['attempts'][0]
    if mutation == 'schedule':
        d['attempts'].pop()
    elif mutation == 'freeze':
        d['academic_freeze'] = 'wrong'
    elif mutation == 'counts':
        a['counts']['fn'] += 1
    elif mutation == 'metric':
        a['metrics']['f1'] = 0
    elif mutation == 'auc':
        a['metrics']['roc_auc'] = 1.1
    elif mutation == 'warm':
        a['warm'].pop()
    elif mutation == 'throughput':
        a['first']['rows_per_s'] = 1
    elif mutation == 'shap':
        a['local_shap_s'] = [1]*4
    elif mutation == 'rss':
        a['rss']['peak_bytes'] = 0
    elif mutation == 'threshold':
        a['threshold'] = 0.4
    elif mutation == 'negative':
        a['fit_s'] = -1
    elif mutation == 'nan':
        a['fit_s'] = float('nan')
    elif mutation == 'width':
        a['width'] = 193
    else:
        a['undefined'] = {'f1': True}
    with pytest.raises(ValueError):
        b.analyze(d)


@pytest.mark.parametrize('raw', [b'{"a":1,"a":2}', b'{"a":NaN}'])
def test_strict_json(raw):
    with pytest.raises(ValueError):
        b.decode(raw, hashlib.sha256(raw).hexdigest())


def test_pin():
    with pytest.raises(ValueError, match='digest'):
        b.decode(b'{}')


def test_deterministic_summary():
    d = fixture()
    assert b.canonical(b.analyze(d)) == b.canonical(b.analyze(d))
