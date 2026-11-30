"""Weighted absorbed linear models, cluster covariance and restricted score checks."""
from common import *
from itertools import product

def covariance(X,e,w,groups):
    g=pd.factorize(groups)[0];G=int(g.max()+1);N,K=X.shape
    H=linalg.inv((X*w[:,None]).T@X)
    U=np.array([np.bincount(g,weights=w*X[:,j]*e) for j in range(K)]).T
    correction=G/(G-1)*(N-1)/(N-K)
    return correction*H@(U.T@U)@H,G,U

def signs(G):
    if G<=14:return np.array(list(product([-1,1],repeat=G)),float),True
    return np.random.default_rng(20261127).choice([-1,1],size=(19999,G)),False

def restricted_score(Y,X,w,groups,tested):
    columns=[j for j in range(X.shape[1]) if j not in tested]
    Z=X[:,columns];D=X[:,tested];root=np.sqrt(w)
    if columns:
        Y=Y-Z@linalg.lstsq(Z*root[:,None],Y*root)[0]
        D=D-Z@linalg.lstsq(Z*root[:,None],D*root[:,None])[0]
    g=pd.factorize(groups)[0];G=int(g.max()+1)
    U=np.array([np.bincount(g,weights=w*D[:,j]*Y) for j in range(len(tested))]).T
    V=linalg.pinv(U.T@U);observed=float(U.sum(0)@V@U.sum(0))
    S,exact=signs(G);sim=S@U;stat=np.einsum('ij,jk,ik->i',sim,V,sim)
    p=float(np.mean(stat>=observed-1e-12)) if exact else float((1+np.sum(stat>=observed-1e-12))/(len(stat)+1))
    return dict(p=p,clusters=G,exact_sign_enumeration=exact,sign_draws=len(S))

def ols(d,y,xs,model,trend=False,weight=None,cohort=False,tests=None):
    q=d.dropna(subset=[y]+xs+([weight] if weight else [])).copy()
    w=q[weight].to_numpy(float) if weight else np.ones(len(q))
    assert (w>0).all()
    absorber=Absorber(q,trend=trend)
    partial=absorber.residualize(q[[y]+xs].to_numpy(float),w)
    Y=partial[:,0];X=partial[:,1:];root=np.sqrt(w)
    assert np.linalg.matrix_rank(X*root[:,None])==len(xs),(model,'unidentified structural regressors')
    beta=linalg.lstsq(X*root[:,None],Y*root)[0];e=Y-X@beta
    V,G,_=covariance(X,e,w,q.state)
    Vc=Vi=Vtwo=None;Gc=0
    if cohort:
        Vc,Gc,_=covariance(X,e,w,q.design_cohort)
        Vi,Gi,_=covariance(X,e,w,q.state.astype(str)+'_'+q.design_cohort.astype(str))
        Vtwo=V+Vc-Vi
    rows=[]
    for j,x in enumerate(xs):
        se=float(np.sqrt(V[j,j]));crit=stats.t.ppf(.975,G-1)
        r=dict(model=model,outcome=y,term=x,beta=float(beta[j]),se=se,
            lo=float(beta[j]-crit*se),hi=float(beta[j]+crit*se),
            cluster_p=float(2*stats.t.sf(abs(beta[j]/se),G-1)),n=len(q),
            municipalities=q.cvegeo.nunique(),state_clusters=G,trend=trend)
        if cohort:
            sc=float(np.sqrt(Vc[j,j]));ct=stats.t.ppf(.975,Gc-1)
            r.update(cohort_clusters=Gc,cohort_se=sc,cohort_lo=float(beta[j]-ct*sc),
                cohort_hi=float(beta[j]+ct*sc),cohort_p=float(2*stats.t.sf(abs(beta[j]/sc),Gc-1)),
                twoway_variance=float(Vtwo[j,j]))
        if tests and x in tests:
            r['score_p']=restricted_score(Y,X,w,q.state,[j])['p']
            if cohort:
                s=restricted_score(Y,X,w,q.design_cohort,[j]);r.update(cohort_score_p=s['p'],cohort_sign_draws=s['sign_draws'])
        rows.append(r)
    error=float(np.max(np.abs(X.T@(w*e))))/(1+float(np.sum(w*np.abs(Y))))
    assert error<1e-7,error
    return dict(data=q,beta=beta,cov=V,cov_cohort=Vc,cov_twoway=Vtwo,
        absorber=absorber,Y=Y,X=X,residual=e,weight=w,rows=rows,score_error=error)
