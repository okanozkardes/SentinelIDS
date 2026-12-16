"""Post-hoc sensitivity conditional on a hypothetical i.i.d. seed-pair model.
Fixed consecutive seeds do not establish that model; no network-level inference."""
import json,hashlib,statistics,math,sys
from pathlib import Path
PIN="d3131f25ea51a5445b9f7fa597adae152eebb225a7398f98d27e710c3dcdc8cb"
def calculate(path):
    data=Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=PIN: raise ValueError("aggregate hash mismatch")
    seeds=json.loads(data)["seed_f1"]
    result=[]
    for a,b in (("rf","lr"),("rf","dt"),("dt","lr")):
        vals=sorted(100*(x-y) for x,y in zip(seeds[a],seeds[b]))
        if len(vals)!=10 or not all(v>0 for v in vals): raise ValueError("unexpected fixed-schedule differences")
        n=len(vals); p=2/(2**n)
        result.append({"contrast":a.upper()+"-"+b.upper(),"n":n,"positive":n,"mean_pp":statistics.mean(vals),"median_pp":statistics.median(vals),"conditional_two_sided_p":p,"conditional_holm_p":min(1.0,3*p),"conditional_median_interval_pp":[vals[1],vals[-2]],"conditional_coverage_at_least":1-2*(1+n)/2**n})
    return {"scope":"Exploratory conditional calculation; i.i.d. seed-pair model not established; no network-level inference","contrasts":result}
if __name__=="__main__":
    print(json.dumps(calculate(Path(__file__).resolve().parent/"benchmarks/chart_data.json"),indent=2))
