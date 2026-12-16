"""Regenerate published benchmark result tables and figures; export other reviewed tables.
No training, test partition access, network access or repository mutation.
"""
import argparse,csv,hashlib,importlib.util,json,statistics,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
FAMILIES=('lr','dt','rf')
def check_inputs():
    expected=json.loads((ROOT/'INPUT_SHA256.json').read_text(encoding='utf-8'))
    for name,digest in expected.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Input digest mismatch: '+name)
def write_rows(path,rows):
    with path.open('w',encoding='utf-8',newline='') as stream:
        csv.writer(stream).writerows(rows)
def read_rows(path):
    with path.open(encoding='utf-8',newline='') as stream:
        return list(csv.reader(stream))
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='new output directory')
    args=parser.parse_args();check_inputs()
    data=json.loads((ROOT/'benchmarks/chart_data.json').read_text(encoding='utf-8'))
    model=data['models']; seeds=data['seed_f1']
    def value(f,k,scale=1,fmt='.2f'):
        a,b=model[f][k];return f'{a*scale:{fmt}} ± {b*scale:{fmt}}'
    result=[['Metric','LR02','DT02','RF03']]
    for label,k in [('Accuracy','accuracy'),('Attack precision','precision'),('Attack recall','recall'),('Attack F1','f1'),('FPR','fpr'),('FNR','fnr'),('ROC-AUC','roc_auc')]:
        result.append([label]+[value(f,k,100) for f in FAMILIES])
    costs=[['Measurement','LR','DT','RF']]
    for label,k,scale,fmt in [('Fit (s)','fit_s',1,'.2f'),('First inference (s)','first_total_s',1,'.2f'),('Warm inference (s)','warm_total_s',1,'.2f'),('Warm rows/s','warm_rows_per_s',1,',.0f'),('Pipeline (MiB)','model_bytes',1/1048576,'.3f')]:
        costs.append([label]+[value(f,k,scale,fmt) for f in FAMILIES])
    paired=[['Contrast (F1 pp)','Mean ± SD','Observed range','Positive']]
    for f,g in [('rf','lr'),('rf','dt'),('dt','lr')]:
        dif=[100*(a-b) for a,b in zip(seeds[f],seeds[g])];assert len(dif)==10
        paired.append([f'{f.upper()} − {g.upper()}',f'{statistics.mean(dif):.3f} ± {statistics.stdev(dif):.3f}',f'{min(dif):.3f}–{max(dif):.3f}',f'{sum(x>0 for x in dif)}/10'])
    computed={12:result,13:costs,14:paired}
    for i,rows in computed.items():
        if rows!=read_rows(ROOT/'static_tables'/f'table_{i:02}.csv'):
            raise ValueError(f'Regenerated table {i} differs from reviewed manuscript')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'tables').mkdir();
    for i in range(1,18):
        dest=out/'tables'/f'table_{i:02}.csv'
        if i in computed:write_rows(dest,computed[i])
        else:shutil.copyfile(ROOT/'static_tables'/dest.name,dest)
    spec=importlib.util.spec_from_file_location('sentinel_public_figures',ROOT/'tools/block31_figures.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.render(data,out/'figures')
    for stem in module.STEMS:module.validate_grayscale_png(out/'figures'/f'{stem}.png')
    for path in (ROOT/'diagrams').glob('*.png'):shutil.copyfile(path,out/'figures'/path.name)
    import matplotlib,numpy
    report={'scope':'Offline reproduction of reported numerical tables and chart rendering from public aggregates. Other tables and diagrams are copied, not experimentally regenerated.','regenerated_numeric_tables':[12,13,14],'exported_static_tables':[i for i in range(1,18) if i not in computed],'regenerated_experimental_figures':8,'copied_architecture_diagrams':2,'training_or_test_access':False,'python':sys.version,'matplotlib':matplotlib.__version__,'numpy':numpy.__version__}
    import subprocess
    calculated=json.loads(subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'conditional_sign_test.py')]))
    if calculated!=json.loads((ROOT/'conditional_sign_results.json').read_text(encoding='utf-8')):
        raise ValueError('Conditional sensitivity results mismatch')
    (out/'conditional_sign_results.json').write_text(json.dumps(calculated,indent=2)+'\n',encoding='utf-8')
    (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('PASS 3 numerical tables match exactly; 14 static tables exported; 8 charts rendered; 2 diagrams copied')
if __name__=='__main__':main()
