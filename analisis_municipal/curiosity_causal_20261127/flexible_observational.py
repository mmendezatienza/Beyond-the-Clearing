"""Adaptive recent-period PPML controls and common-support estimator contrasts.

Profile-by-year interactions address observed differential calendar shocks. They
do not establish exchangeability or solve simultaneity. Pair contrasts use the
same retained outcome rows and a joint state-cluster influence covariance.
"""
from common import *


def influence(f,xs):
    X=f.residual_x;H=linalg.inv((X*f.mu[:,None]).T@X)
    scores=np.array([np.bincount(pd.factorize(f.data.state,sort=True)[0],
        weights=X[:,j]*(f.data[f.rows[0]['outcome']].to_numpy()-f.mu),minlength=32) for j in range(len(xs))]).T
    I=scores@H
    N=len(f.data);G=f.data.state.nunique();K=len(xs)
    assert np.max(np.abs(I.T@I*G/(G-1)*(N-1)/(N-K)-f.covariance))<1e-7
    return I


def run():
    d=pd.read_csv(R/'paired_panel.csv.gz',dtype={'cvegeo':str});d=d[d.year.ge(2018)].copy()
    p=pd.read_csv(T/'panel_temporal_espacial_2010_2025.csv.gz',dtype={'cvegeo':str},usecols=['cvegeo','year','population'])
    p=p[p.year.eq(2010)][['cvegeo','population']].rename(columns={'population':'population2010'})
    d=d.merge(p,on='cvegeo',validate='many_to_one')
    terms=[]
    for name,v in [('forest',d.forest2000_pct/100),('logpop2010',np.log(d.population2010)),('industry2016',d.log_other_manufacturing2016)]:
        for year in range(2019,2026):
            nameyear=name+'_year'+str(year);d[nameyear]=v*d.year.eq(year);terms.append(nameyear)
    rows=[];coefs=[];contrasts=[]
    for y in ['homicide','firearm']:
        for label,xs,test,scale in [('nonfire',AGGREGATE,'n_loss_lag',.1),('logging',ALIGNED,'n_timber_lag',.01)]:
            for trend in [False,True]:
                # With unit slopes, one further calendar normalization per profile
                # removes its exactly redundant linear time component.
                controls=terms if not trend else [x for x in terms if not x.endswith('2025')]
                projected=Absorber(d,trend=trend).residualize(d[xs+controls].to_numpy())
                assert np.linalg.matrix_rank(projected)==len(xs+controls)
                f,r=collect(d,y,xs+controls,label+'_profile_year'+('_trends' if trend else ''),test,trend=trend,scale=scale)
                rows.append(r);coefs+=f.rows
                save(rows,'flexible_profile_models.csv')
            # Exact common support for the nearby-comparison coefficient difference.
            q=d.copy();q['fe_stateyear']=q.pair*10000+q.year
            fine=fit(q,y,xs,'pair_contrast',check_lp=True)
            broad=fit(fine.data.drop(columns='fe_stateyear'),y,xs,'state_contrast',check_lp=True)
            assert len(fine.data)==len(broad.data)
            assert np.array_equal(fine.data[['cvegeo','year']].to_numpy(),broad.data[['cvegeo','year']].to_numpy())
            j=xs.index(test);delta=float(fine.beta[j]-broad.beta[j])
            I=influence(fine,xs)[:,j]-influence(broad,xs)[:,j]
            N=len(fine.data);K=len(xs);G=fine.data.state.nunique()
            se=float(np.sqrt(I@I*G/(G-1)*(N-1)/(N-K)))
            crit=stats.t.ppf(.975,G-1)
            contrasts.append(dict(outcome=y,exposure=label,scale=scale,n=N,states=G,
                state_beta=float(broad.beta[j]),pair_beta=float(fine.beta[j]),difference_beta=delta,
                difference_scaled_log=scale*delta,cluster_se=se,lo=delta-crit*se,hi=delta+crit*se,
                wald_p=float(2*stats.t.sf(abs(delta/se),G-1)),
                caveat='Different fixed-effect estimands. Wald contrast does not identify whether removed regional variation was confounded or causal.'))
    save(rows,'flexible_profile_models.csv')
    pd.DataFrame(coefs).to_csv(R/'flexible_all_coefficients.csv',index=False)
    pd.DataFrame(contrasts).to_csv(R/'pair_common_support_contrasts.csv',index=False)
    print('FLEXIBLE PROFILES AND JOINT CONTRASTS COMPLETE',flush=True)


if __name__=='__main__':run()
