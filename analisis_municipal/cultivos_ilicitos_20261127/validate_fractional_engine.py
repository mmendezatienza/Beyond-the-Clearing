from common import *
import statsmodels.api as sm
from linear import ols
from statsmodels.stats.sandwich_covariance import cov_cluster

def run():
    rng=np.random.default_rng(497);units=30;years=12
    d=pd.DataFrame([(str(i),i//5+1,2001+t) for i in range(units) for t in range(years)],columns=['cvegeo','state','year'])
    d['x']=rng.normal(size=len(d));d['z']=rng.normal(size=len(d));d['area']=rng.uniform(1,5,size=len(d))
    mu=d.area*np.exp(.25*d.x-.15*d.z+.1*np.sin(d.year)+.2*np.cos(d.cvegeo.astype(int)))
    d['fractional']=rng.poisson(10*mu)/10
    checks=[]
    for trend in [False,True]:
        f=fit(d,'fractional',['x','z'],'validation',trend=trend,offset='area',check_lp=True)
        q=f.data;u=pd.get_dummies(q.cvegeo,dtype=float).to_numpy();s=pd.get_dummies(q.state*10000+q.year,dtype=float).to_numpy()
        N=np.column_stack([u,s]+([u*(q.year.to_numpy()-q.year.mean())[:,None]] if trend else []))
        _,rr,piv=linalg.qr(N,mode='economic',pivoting=True);rank=int((abs(np.diag(rr))>1e-10).sum());N=N[:,piv[:rank]]
        X=np.column_stack([q[['x','z']],N])
        reference=sm.GLM(q.fractional,X,offset=np.log(q.area),family=sm.families.Poisson()).fit(maxiter=250,tol=1e-11)
        err=float(np.max(abs(f.beta-reference.params.iloc[:2])))
        assert err<1e-7,(trend,err)
        linear=ols(d,'fractional',['x','z'],'OLSvalidation',trend=trend,weight='area')
        other=sm.WLS(d.fractional,np.column_stack([d[['x','z']],N]),weights=d.area).fit()
        le=float(np.max(abs(linear['beta']-other.params.iloc[:2])));assert le<1e-8,le
        checks.append(dict(trend=trend,dense_GLM_coefficient_error=err,dense_WLS_coefficient_error=le,diagnostics=f.diagnostics))
    dump(checks,'fractional_engine_validation.json');print('FRACTIONAL ENGINE VALIDATED',checks,flush=True)
if __name__=='__main__':run()
