"""Independent exploratory run; never writes into manuscript or previous stages."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from scipy import stats,sparse,linalg
R=Path(__file__).resolve().parent;A=R.parent;F=A/'quinta_fase_articulo';T=A/'tercera_fase_publica';Q=A/'cuarta_fase_diagnosticos'
from estimator import fit,score_test,Absorber
ALIGNED=['timber_lag','other_lag','burn_lag','n_timber_lag','n_other_lag','n_burn_lag']
AGGREGATE=['loss_lag','n_loss_lag','fire_lag','n_fire_lag']

def load():return pd.read_csv(F/'aligned_panel_2011_2025.csv.gz',dtype={'cvegeo':str})
def dump(x,name):(R/name).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def save(rows,name):
    d=pd.DataFrame(rows)
    if 'score_p' in d and d.score_p.notna().all():
        d['bh_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='bh')
        d['by_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='by')
    d.to_csv(R/name,index=False);return d

def collect(d,y,xs,label,test,trend=False,scale=.01,offset='population'):
    f=fit(d,y,xs,label,trend=trend,check_lp=True,offset=offset)
    r=next(a.copy() for a in f.rows if a['term']==test)
    r.update(score_test(f.data,y,test,[x for x in xs if x!=test],trend=trend,offset=offset))
    r.update(effect_scale=scale,effect_pct=100*np.expm1(scale*r['beta']),
        lo_pct=100*np.expm1(scale*r['lo']),hi_pct=100*np.expm1(scale*r['hi']))
    print('FIT',label,y,round(r['effect_pct'],4),'score p',r['score_p'],flush=True)
    return f,r
