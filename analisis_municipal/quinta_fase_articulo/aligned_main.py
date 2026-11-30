"""Focused logging-setting models, history, and pre-period processing context."""
from aligned_panel import *


def main_models():
    d=load();rows=[];all_coefs=[];diagnostics=[]
    for y in ['homicide','firearm']:
        for start,end,trend in [(2018,2025,False),(2018,2025,True),
            (2011,2017,False),(2011,2025,False),(2011,2025,True)]:
            label=f'aligned_{start}_{end}'+('_trends' if trend else '')
            f,r=record_fit(d[d.year.between(start,end)],y,ALIGNED,label,
                ['n_timber_lag'],trend=trend)
            rows+=r;all_coefs+=f.rows
            diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
            save(rows,'aligned_main.csv')
        recent=d.year.ge(2018).astype(int);q=d.copy()
        q.cvegeo=q.cvegeo+'_'+recent.astype(str)
        for x in ALIGNED:q[x+'__recent']=q[x]*recent
        terms=ALIGNED+[x+'__recent' for x in ALIGNED]
        f,r=record_fit(q,y,terms,'aligned_period_difference',['n_timber_lag__recent'])
        for a in r:a['contrast']='Recent minus early coefficient; transformed coefficient is a ratio of rate ratios'
        rows+=r;all_coefs+=f.rows
        diagnostics.append(dict(model='aligned_period_difference',outcome=y,**f.diagnostics))
        save(rows,'aligned_main.csv')
    pd.DataFrame(all_coefs).to_csv(R/'aligned_all_coefficients.csv',index=False)
    pd.DataFrame(diagnostics).to_csv(R/'aligned_convergence.csv',index=False)


def context_models():
    d=load();d=d[d.year.ge(2018)].copy();rows=[];group_coefs=[];diagnostics=[]
    # Interact every exposure: group differences in fires/other loss remain free.
    for x in ALIGNED:d[x+'__mills']=d[x]*d.mill_present2016
    terms=ALIGNED+[x+'__mills' for x in ALIGNED]
    adjustment=[]
    for source in ['log_other_manufacturing2016','forest2000_pct','population2015']:
        name='n_timber_x_'+source
        d[name]=d.n_timber_lag*d['z_'+source];adjustment.append(name)
    for y in ['homicide','firearm']:
        for adjusted in [False,True]:
            for trend in [False,True]:
                xs=terms+(adjustment if adjusted else [])
                label='processing_context'+('_adjusted' if adjusted else '')+('_trends' if trend else '')
                f,r=record_fit(d,y,xs,label,['n_timber_lag__mills'],trend=trend)
                for a in r:a['contrast']='Municipalities with a registered sawmill versus other municipalities; not a causal effect of mill presence'
                rows+=r;diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
                # Linear combinations preserve the common covariance matrix.
                j=xs.index('n_timber_lag');k=xs.index('n_timber_lag__mills')
                for group in [0,1]:
                    vector=np.zeros(len(xs));vector[j]=1;vector[k]=group
                    b=float(vector@f.beta);se=float(np.sqrt(vector@f.covariance@vector))
                    crit=stats.t.ppf(.975,f.data.state.nunique()-1)
                    group_coefs.append(dict(model=label,outcome=y,mill_group=group,beta=b,se=se,
                        effect_pct=100*np.expm1(.01*b),lo_pct=100*np.expm1(.01*(b-crit*se)),
                        hi_pct=100*np.expm1(.01*(b+crit*se)),n=len(f.data),
                        municipalities=f.data.cvegeo.nunique()))
                save(rows,'processing_context.csv')
                pd.DataFrame(group_coefs).to_csv(R/'processing_group_coefficients.csv',index=False)
                pd.DataFrame(diagnostics).to_csv(R/'processing_convergence.csv',index=False)
    # Describe covariate differences, without interpreting directory absence as no activity.
    u=d[d.year.eq(2018)]
    profile=u.groupby('mill_present2016')[['forest2000_pct','population2015','other_manufacturing2016',
        'mills2016','n_timber_lag']].agg(['count','median','mean'])
    profile.to_csv(R/'processing_profiles.csv')


if __name__=='__main__':
    if '--context' in sys.argv:context_models()
    else:main_models()
