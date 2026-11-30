from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from scipy import stats
R=Path(__file__).resolve().parent;A=R.parent;T=A/'tercera_fase_publica';Q=A/'cuarta_fase_diagnosticos'
sys.path.insert(0,str(Q))
from engine import fit,score_test,common_sample,XS


def record_fit(data,y,xs,label,tested,trend=False,scale=.01,lp=True,offset='population'):
    f=fit(data,y,xs,label,trend=trend,check_lp=lp,offset=offset)
    rows=[]
    for term in tested:
        row=next(r.copy() for r in f.rows if r['term']==term)
        row.update(score_test(f.data,y,term,[x for x in xs if x!=term],trend=trend,offset=offset))
        row.update(effect_scale=scale,effect_pct=100*np.expm1(scale*row['beta']),
                   lo_pct=100*np.expm1(scale*row['lo']),hi_pct=100*np.expm1(scale*row['hi']))
        rows.append(row)
    print('FIT',label,y,[(r['term'],round(r['effect_pct'],3),r['score_p']) for r in rows],flush=True)
    return f,rows


def save(rows,name):
    d=pd.DataFrame(rows)
    if 'score_p' in d:
        d['bh_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='bh')
        d['by_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='by')
    d.to_csv(R/name,index=False)
    return d


def dump(value,name):
    (R/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
