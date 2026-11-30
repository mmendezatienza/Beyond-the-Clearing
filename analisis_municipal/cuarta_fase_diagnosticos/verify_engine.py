"""Numerical validation against dense designs and an independent GLM solver."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import linalg
import statsmodels.api as sm
from engine import Absorber, design, fit, remove_separation

rng=np.random.default_rng(791)
d=pd.DataFrame([(f'{u:05}',u//6,t) for u in range(24) for t in range(2018,2026)],
               columns=['cvegeo','state','year'])
d['x']=rng.normal(size=len(d));d['z']=rng.normal(size=len(d))
d['population']=rng.uniform(100,1000,len(d))
u=pd.factorize(d.cvegeo)[0];s=pd.factorize(d.state*10000+d.year)[0]
logmu=np.log(d.population)-4+.25*d.x-.1*d.z+rng.normal(0,.2,24)[u]
logmu+=rng.normal(0,.1,len(np.unique(s)))[s]+rng.normal(0,.03,24)[u]*(d.year-2021)
d['y']=rng.poisson(np.exp(logmu))
records=[]
for trend in [False,True]:
    D=design(d,[],trend).toarray()
    w=rng.uniform(.2,3,len(d));a=rng.normal(size=(len(d),3))
    dense=a-D@linalg.lstsq(D*np.sqrt(w[:,None]),a*np.sqrt(w[:,None]),cond=1e-10)[0]
    absorbed=Absorber(d,trend).residualize(a,w)
    projection_error=float(np.max(np.abs(dense-absorbed)))
    assert projection_error<1e-8
    # Keep a full-rank set of nuisance columns, followed by both regressors.
    _,R,pivot=linalg.qr(D,mode='economic',pivoting=True)
    rank=np.linalg.matrix_rank(R)
    exog=np.column_stack([D[:,pivot[:rank]],d[['x','z']]])
    dense_fit=sm.GLM(d.y,exog,family=sm.families.Poisson(),offset=np.log(d.population)).fit(tol=1e-12,maxiter=150)
    absorbed_fit=fit(d,'y',['x','z'],'validation',trend=trend)
    beta_error=float(np.max(np.abs(absorbed_fit.beta-dense_fit.params.to_numpy()[-2:])))
    assert beta_error<1e-7
    records.append(dict(trend=trend,projection_max_error=projection_error,beta_max_error=beta_error))

# A unit whose only event occurs at the endpoint has slope-induced separation.
sep=d.copy();sep.loc[sep.cvegeo.eq('00000'),'y']=0
sep.loc[sep.cvegeo.eq('00000')&sep.year.eq(2018),'y']=1
clean,diagnostics=remove_separation(sep,'y',['x','z'],trend=True,check_lp=True)
assert not ((clean.cvegeo=='00000')&(clean.year>2018)).any()
assert clean.y.sum()==sep.y.sum()
out=dict(independent_dense_checks=records,separation_check=diagnostics,result='passed')
Path(__file__).with_name('engine_validation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
