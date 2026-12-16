"""Academic figures from verified Block 30 summaries, never from raw traffic."""
import hashlib
import json
import math
from pathlib import Path

FAMILIES = ('lr', 'dt', 'rf')
LABELS = ('LR02', 'DT02', 'RF03')
SUMMARY_PIN = '1ccd39a8bd5d1ecf4fa9853d1c9a05346a7e31a48549d65a7ad742e72aa845a5'
AGGREGATE_PIN = '1dac4f084ce3b4b839a0807a32d58be5c5dacb9fa75e4219f30991c796e0c7e9'
STEMS = ('01_classification', '02_confusion', '03_seed_f1', '04_error_rates',
         '05_timing', '06_pipeline_size', '07_shap_latency', '08_tradeoff')
KEYS = ('accuracy', 'precision', 'recall', 'f1', 'roc_auc', 'fpr', 'fnr',
        'tn', 'fp', 'fn', 'tp', 'fit_s', 'first_total_s', 'warm_total_s',
        'model_bytes', 'warm_rows_per_s')
SHAP_KEYS = ('local_first_s', 'local_warm_s', 'global_shap_s')


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode('ascii')


def pinned(raw, pin):
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError('source digest mismatch')
    return json.loads(raw)


def derive(summary_raw, aggregate_raw):
    s = pinned(summary_raw, SUMMARY_PIN)
    a = pinned(aggregate_raw, AGGREGATE_PIN)
    if s['source_aggregate_sha256'] != AGGREGATE_PIN or s['testing_rows'] != 82332:
        raise ValueError('provenance')
    if [(r['seed'], r['family']) for r in a['attempts']] != [(i, f) for i in range(42, 52) for f in FAMILIES]:
        raise ValueError('schedule')
    def entry(f, k):
        v = s['summaries'][f][k]
        if v['n'] != 10 or v['missing'] or not all(math.isfinite(v[x]) and v[x] >= 0 for x in ('mean', 'sd')):
            raise ValueError('incomplete statistic')
        return [v['mean'], v['sd']]
    return dict(format='sentinel-block31-chart-data-v1', summary_sha256=SUMMARY_PIN,
                aggregate_sha256=AGGREGATE_PIN, testing_rows=82332,
                models={f: {k: entry(f, k) for k in KEYS} for f in FAMILIES},
                seed_f1={f: [r['metrics']['f1'] for r in a['attempts'] if r['family'] == f] for f in FAMILIES},
                rf_shap={k: entry('rf', k) for k in SHAP_KEYS},
                local_target_ms=s['baseline_targets_ms']['local_rf'],
                warm_local_over_target=s['rf_local_warm_observations']['above_200ms'])


def render(data, output):
    import matplotlib as mpl
    mpl.use('Agg', force=True)
    import matplotlib.pyplot as plt
    import numpy as np

    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    colors = ('#ffffff', '#bdbdbd', '#666666')
    hatches = ('///', '...', 'xx')
    x = np.arange(3)
    models = data['models']
    def vals(key, scale=1):
        return [models[f][key][0]*scale for f in FAMILIES]
    def errors(key, scale=1):
        return [models[f][key][1]*scale for f in FAMILIES]
    def bars(ax, key, label, scale=1, log=False):
        v = vals(key, scale)
        for i in range(3):
            ax.bar(x[i], v[i], yerr=errors(key, scale)[i], capsize=3,
                   color=colors[i], edgecolor='black', hatch=hatches[i], width=.58)
        ax.set_xticks(x, LABELS)
        ax.set_ylabel(label)
        if log:
            ax.set_yscale('log')
        else:
            ax.set_ylim(bottom=0)
        ax.grid(axis='y', alpha=.22)
        ax.set_axisbelow(True)
    def save(fig, stem):
        try:
            for ext in ('png', 'pdf', 'svg'):
                path = output / (stem+'.'+ext)
                if ext == 'pdf':
                    meta = {'Creator': 'SentinelIDS Block 31', 'CreationDate': None, 'ModDate': None}
                elif ext == 'svg':
                    meta = {'Date': None, 'Creator': 'SentinelIDS Block 31'}
                else:
                    meta = {'Software': 'SentinelIDS Block 31'}
                fig.savefig(path, dpi=300, metadata=meta, facecolor='white')
        finally:
            plt.close(fig)

    with mpl.rc_context({'font.family': 'DejaVu Sans', 'axes.prop_cycle': mpl.cycler(color=['black']), 'font.size': 14, 'axes.titlesize': 14, 'axes.labelsize': 14,
                         'xtick.labelsize': 14, 'ytick.labelsize': 14, 'legend.fontsize': 14,
                         'text.color': 'black', 'axes.labelcolor': 'black',
                         'xtick.color': 'black', 'ytick.color': 'black',
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'svg.hashsalt': 'sentinel-block31', 'pdf.fonttype': 42,
                         'figure.constrained_layout.use': True}):
        fig, ax = plt.subplots(figsize=(8.2, 4.8))
        keys = ('accuracy', 'precision', 'recall', 'f1', 'roc_auc')
        for i, f in enumerate(FAMILIES):
            ax.bar(np.arange(5)+(i-1)*.24, [models[f][k][0]*100 for k in keys],
                   yerr=[models[f][k][1]*100 for k in keys], width=.24, color=colors[i], edgecolor='black', hatch=hatches[i], capsize=2, label=LABELS[i])
        ax.set(ylim=(0, 105), ylabel='Score (%)', title='Classification scores (mean ± SD)')
        ax.set_xticks(range(5), ['Accuracy', 'Precision', 'Recall', 'Attack F1', 'ROC-AUC'])
        ax.legend(loc='upper center', bbox_to_anchor=(.5, -.11), ncol=3, frameon=False)
        ax.grid(axis='y', alpha=.2)
        ax.set_axisbelow(True)
        save(fig, STEMS[0])

        fig, axs = plt.subplots(2, 2, figsize=(7.8, 7.1))
        panels = list(axs.flat)
        for i, ax in enumerate(panels[:3]):
            m = models[FAMILIES[i]]
            counts = np.array([[m['tn'][0], m['fp'][0]], [m['fn'][0], m['tp'][0]]])
            rate = counts / np.array([[37000], [45332]]) * 100
            im = ax.imshow(rate, vmin=0, vmax=100, cmap='Greys')
            for r in range(2):
                for c in range(2):
                    ax.text(c, r, f'{rate[r,c]:.1f}%\n{counts[r,c]:,.1f}', ha='center', va='center', color='white' if rate[r,c]>65 else 'black', fontsize=14)
            ax.set_xticks([0,1], ['Normal','Attack'])
            ax.set_yticks([0,1], ['Normal','Attack'])
            ax.set_title(LABELS[i])
            ax.set_xlabel('Predicted')
        for ax in (panels[0], panels[2]):
            ax.set_ylabel('Actual')
        panels[3].axis('off')
        cax = panels[3].inset_axes([.15, .25, .70, .08])
        fig.colorbar(im, cax=cax, orientation='horizontal', label='Within actual class (%)')
        fig.suptitle('Mean confusion matrices | 10 fits per model')
        save(fig, STEMS[1])

        fig, ax = plt.subplots(figsize=(7.7, 4.5))
        for i,f in enumerate(FAMILIES):
            ax.plot(range(42,52), np.array(data['seed_f1'][f])*100, marker=('o','s','^')[i], color='black', linestyle=('-', '--', ':')[i], label=LABELS[i])
        ax.set(title='Attack F1 across matched seeds', xlabel='Seed', ylabel='Attack F1 (%)', xticks=list(range(42,52)))
        ax.legend(loc='center left', bbox_to_anchor=(1.01, .5), frameon=False)
        ax.grid(alpha=.2)
        save(fig, STEMS[2])

        fig, axs = plt.subplots(1,2,figsize=(7.8,3.8))
        bars(axs[0], 'fpr', 'False positive rate (%)', 100)
        bars(axs[1], 'fnr', 'False negative rate (%)', 100)
        fig.suptitle('Detection errors (mean ± SD)')
        save(fig, STEMS[3])

        fig, axs = plt.subplots(1,2,figsize=(8.3,4.7))
        bars(axs[0], 'fit_s', 'Fit time (s)')
        for j,k in enumerate(('first_total_s','warm_total_s')):
            axs[1].bar(x+(j-.5)*.34, vals(k), yerr=errors(k), width=.34, capsize=3, label=('First request','Warm mean')[j], color=('#ffffff','#999999')[j], edgecolor='black', hatch=('///','xx')[j])
        axs[1].set_xticks(x,LABELS)
        axs[1].set_ylabel('Full-cohort inference (s)')
        axs[1].legend(fontsize=14)
        axs[1].grid(axis='y',alpha=.2)
        axs[1].set_axisbelow(True)
        fig.suptitle('Computation time (82,332 rows/request)')
        save(fig, STEMS[4])

        fig, ax = plt.subplots(figsize=(7.6,4.3))
        bars(ax,'model_bytes','Serialized pipeline size (KiB; log scale)',1/1024,True)
        ax.set_title('Pipeline storage | mean ± sample SD')
        for i,v in enumerate(vals('model_bytes',1/1024)):
            ax.annotate(f'{v:,.1f} KiB',(i,v),xytext=(0,7),textcoords='offset points',ha='center')
        ax.set_ylim(8, max(vals('model_bytes',1/1024))*2.8)
        save(fig, STEMS[5])

        fig, axs = plt.subplots(1,2,figsize=(8.2,4.6))
        shap = data['rf_shap']
        axs[0].bar([0,1],[shap[k][0]*1000 for k in SHAP_KEYS[:2]],yerr=[shap[k][1]*1000 for k in SHAP_KEYS[:2]],capsize=3,color='#bdbdbd',edgecolor='black',hatch='///',width=.55)
        axs[0].axhline(data['local_target_ms'],color='black',linestyle='--',label='200 ms target')
        axs[0].set_xticks([0,1],['First','Warm mean'])
        axs[0].set_ylabel('Local SHAP (ms)')
        axs[0].legend(fontsize=14)
        axs[1].bar([0],[shap['global_shap_s'][0]],yerr=[shap['global_shap_s'][1]],capsize=3,color='#bdbdbd',edgecolor='black',hatch='///',width=.45)
        axs[1].set_xticks([0],['100 rows'])
        axs[1].set_ylabel('Global SHAP (s)')
        axs[1].set_xlim(-.7,.7)
        fig.suptitle('RF03 SHAP (30/30 warm above target)')
        save(fig, STEMS[6])

        fig, ax = plt.subplots(figsize=(7.1,4.1))
        for i,f in enumerate(FAMILIES):
            ax.errorbar(vals('warm_total_s')[i],vals('f1',100)[i],xerr=errors('warm_total_s')[i],yerr=errors('f1',100)[i],fmt=('o','s','^')[i],color='black',capsize=3,markersize=8,label=LABELS[i])
        ax.set(xlabel='Warm full-cohort inference (s)',ylabel='Attack F1 (%)',title='F1–cost trade-off (mean ± SD)')
        ax.grid(alpha=.2)
        ax.legend()
        save(fig, STEMS[7])


def validate_grayscale_png(path):
    from PIL import Image, ImageChops

    with Image.open(path) as im:
        red, green, blue = im.convert('RGB').split()
        if ImageChops.difference(red, green).getbbox() or ImageChops.difference(red, blue).getbbox():
            raise ValueError('non-grayscale PNG')


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path, help='New output directory')
    args = p.parse_args()
    data = json.loads(Path('docs/block31_chart_data.json').read_bytes())
    render(data,args.output)


if __name__ == '__main__':
    main()
