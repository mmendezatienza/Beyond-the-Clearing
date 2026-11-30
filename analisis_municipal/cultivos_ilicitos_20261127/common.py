"""Independent illicit-crop mechanism run; all writes stay in this directory."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
from scipy import stats,sparse,linalg
R=Path(__file__).resolve().parent;A=R.parent;T=A/'tercera_fase_publica';F=A/'quinta_fase_articulo';Q=A/'cuarta_fase_diagnosticos'
from estimator import fit,score_test,Absorber
def dump(x,name):(R/name).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def load():return pd.read_csv(R/'analysis_panel.csv.gz',dtype={'cvegeo':str})
def save(rows,name):
    d=pd.DataFrame(rows)
    if 'score_p' in d:
        d['bh_q']=np.nan;d['by_q']=np.nan
        families=d.family if 'family' in d else pd.Series('all',index=d.index)
        for _,ix in d[d.score_p.notna()].groupby(families).groups.items():
            for method in ['bh','by']:d.loc[ix,method+'_q']=stats.false_discovery_control(d.loc[ix,'score_p'].to_numpy(),method=method)
    d.to_csv(R/name,index=False);return d
def record_ppml(d,y,xs,label,targets,trend=False,offset='land_area_ha',family='crop_forest'):
    f=fit(d,y,xs,label,trend=trend,offset=offset,check_lp=True)
    out=[]
    for name,scale in targets.items():
        r=next(x.copy() for x in f.rows if x['term']==name)
        r.update(score_test(f.data,y,name,[x for x in xs if x!=name],trend=trend,offset=offset))
        r.update(family=family,effect_scale=scale,effect_pct=float(100*np.expm1(scale*r['beta'])),
            lo_pct=float(100*np.expm1(scale*r['lo'])),hi_pct=float(100*np.expm1(scale*r['hi'])),model_type='PPML')
        out.append(r)
        print('FIT',label,y,name,round(r['effect_pct'],3),'p',r['score_p'],'N',r['n'],flush=True)
    return f,out
