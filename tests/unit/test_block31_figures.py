"""Synthetic chart-data and integrity checks; no model or traffic reads."""
import hashlib
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('figures', Path(__file__).resolve().parents[2] / 'tools/block31_figures.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


@pytest.fixture
def sources(monkeypatch):
    rows = [dict(seed=s, family=f, metrics={'f1': .8 + .01*i}) for s in range(42, 52) for i, f in enumerate(g.FAMILIES)]
    aggregate = g.canonical({'attempts': rows})
    ap = hashlib.sha256(aggregate).hexdigest()
    stats = {f: {k: dict(mean=.8, sd=.01, n=10, missing=0) for k in (*g.KEYS, *g.SHAP_KEYS)} for f in g.FAMILIES}
    summary = dict(source_aggregate_sha256=ap, testing_rows=82332, summaries=stats, baseline_targets_ms={'local_rf': 200}, rf_local_warm_observations={'above_200ms': 30})
    raw = g.canonical(summary)
    monkeypatch.setattr(g, 'AGGREGATE_PIN', ap)
    monkeypatch.setattr(g, 'SUMMARY_PIN', hashlib.sha256(raw).hexdigest())
    return raw, aggregate


def test_provenance_and_schedule(sources):
    data = g.derive(*sources)
    assert data['summary_sha256'] == g.SUMMARY_PIN
    assert data['aggregate_sha256'] == g.AGGREGATE_PIN
    assert data['testing_rows'] == 82332


@pytest.mark.parametrize('family, expected', [('lr', .8), ('dt', .81), ('rf', .82)])
def test_seed_order(sources, family, expected):
    assert g.derive(*sources)['seed_f1'][family] == pytest.approx([expected]*10)


@pytest.mark.parametrize('index', [0, 1])
def test_tamper_rejected(sources, index):
    items = list(sources)
    items[index] += b' '
    with pytest.raises(ValueError, match='digest'):
        g.derive(*items)


def test_sd_and_shap_scope(sources):
    data = g.derive(*sources)
    assert data['models']['lr']['f1'] == [.8, .01]
    assert set(data['rf_shap']) == set(g.SHAP_KEYS)
    assert data['local_target_ms'] == 200
    assert data['warm_local_over_target'] == 30


def test_canonical_roundtrip(sources):
    data = g.derive(*sources)
    assert g.canonical(data) == g.canonical(dict(reversed(list(data.items()))))


def test_output_collision_rejected(sources, tmp_path):
    with pytest.raises(FileExistsError):
        g.render(g.derive(*sources), tmp_path)


@pytest.mark.parametrize('rgb', [(128, 128, 128), (128, 127, 128)])
def test_grayscale_gate(tmp_path, rgb):
    from PIL import Image

    path = tmp_path / 'test.png'
    Image.new('RGB', (4, 4), rgb).save(path)
    if len(set(rgb)) == 1:
        g.validate_grayscale_png(path)
    else:
        with pytest.raises(ValueError, match='non-grayscale'):
            g.validate_grayscale_png(path)
