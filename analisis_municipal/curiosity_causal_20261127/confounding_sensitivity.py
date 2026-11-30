"""Linear-rate omitted-variable sensitivity and fixed-weight exposure diagnostics.

The robustness value concerns linear rate projections, not PPML coefficients or
identified causal effects. Based on the partial-R2 framework of Cinelli/Hazlett.
"""
from common import *
from linear import ols


def residual(a,X,w=None):
    if np.ndim(a)==1:a=np.asarray(a)[:,None]
    if not X.shape[1]:return a
    root=np.ones(len(a)) if w is None else np.sqrt(w)
    return a-X@linalg.lstsq(X*root[:,None],a*root[:,None])[0]


def check_formula():
    rng=np.random.default_rng(94);n=300
    z=rng.normal(size=n);d=.5*z+rng.normal(size=n);y=.7*d+.8*z+rng.normal(size=n)
    X=np.column_stack([np.ones(n),d]);b=linalg.lstsq(X,y)[0]
    e=y-X@b;D=d-d.mean();Z=z-z.mean()
    rd=1-np.sum(residual(D,Z[:,None])**2)/np.sum(D**2)
    Zy=residual(z,X);ry=1-np.sum(residual(e,Zy)**2)/np.sum(e**2)
    bound=np.sqrt(ry*rd/(1-rd))*np.sqrt(np.sum(e**2)/np.sum(D**2))
    actual=abs(b[1]-linalg.lstsq(np.column_stack([X,z]),y)[0][1])
    assert abs(bound-actual)<1e-10,(bound,actual)
    return dict(scalar_omitted_variable_formula='passed',bias=actual,bound=bound)


def run():
    d=pd.read_csv(R/'paired_panel.csv.gz',dtype={'cvegeo':str})
    p=pd.read_csv(T/'panel_temporal_espacial_2010_2025.csv.gz',dtype={'cvegeo':str},usecols=['cvegeo','year','population'])
    p=p[p.year.eq(2010)][['cvegeo','population']].rename(columns={'population':'population2010'})
    d=d.merge(p,on='cvegeo',validate='many_to_one');d=d[d.year.ge(2018)].copy()
    rows=[];benchmarks=[];curves=[];variation=[]
    for y in ['homicide_rate','firearm_rate']:
        for exposure,xs,test,scale in [('nonfire',AGGREGATE,'n_loss_lag',.1),('logging',ALIGNED,'n_timber_lag',.01)]:
            for family,trend in [('stateyear',False),('stateyear',True),('pairyear',False),('pairyear',True)]:
                q=d.copy()
                if family=='pairyear':q['fe_stateyear']=q.pair*10000+q.year
                terms=xs+['logpop'];label=exposure+'_'+family+('_trends' if trend else '')
                f=ols(q,y,terms,label,trend=trend,tests=[test])
                j=terms.index(test);C=np.delete(f['X'],j,axis=1);D=residual(f['X'][:,j],C).ravel()
                ssD=float(D@D);ssE=float(f['residual']@f['residual']);beta=float(f['beta'][j])
                strength=abs(beta)*np.sqrt(ssD/ssE)
                rv=float((np.sqrt(strength**4+4*strength**2)-strength**2)/2)
                treatment_r2=float(beta**2*ssD/(beta**2*ssD+ssE))
                row=next(a.copy() for a in f['rows'] if a['term']==test)
                row.update(exposure=exposure,fe_family=family,effect_scale=scale,
                    scaled_rate_difference=scale*beta,scaled_lo=scale*row['lo'],scaled_hi=scale*row['hi'],
                    robustness_value=rv,treatment_partial_r2=treatment_r2,
                    residual_exposure_ss=ssD,residual_outcome_ss=ssE)
                rows.append(row)
                for r2 in [.001,.005,.01,.025,.05,.10,rv]:
                    bias=np.sqrt(r2*r2/(1-r2))*np.sqrt(ssE/ssD)
                    curves.append(dict(model=label,outcome=y,r2_treatment=r2,r2_outcome=r2,
                        adjusted_beta=beta-np.sign(beta)*bias,scaled_adjusted_beta=scale*(beta-np.sign(beta)*bias)))
                yearframe=pd.get_dummies(q.year,drop_first=True,dtype=float)
                # Unit slopes span each profile's linear time interaction.
                # Remove the additional redundant calendar basis in trend models.
                if trend:yearframe=yearframe.drop(columns=2025)
                year=yearframe.to_numpy()
                blocks={'baseline_forest_x_year':q.forest2000_pct.to_numpy()[:,None]/100*year,
                    'baseline_logpopulation_x_year':np.log(q.population2010.to_numpy())[:,None]*year,
                    'baseline_manufacturing2016_x_year':q.log_other_manufacturing2016.to_numpy()[:,None]*year}
                blocks['all_three_blocks']=np.column_stack(list(blocks.values()))
                for name,Z in blocks.items():
                    Za=f['absorber'].residualize(Z)
                    Zd=residual(Za,C);Zy=residual(Za,f['X'])
                    rD=float(np.clip(1-np.sum(residual(D,Zd)**2)/ssD,0,1))
                    rY=float(np.clip(1-np.sum(residual(f['residual'],Zy)**2)/ssE,0,1))
                    bound=np.sqrt(rY*rD/(1-rD))*np.sqrt(ssE/ssD)
                    augmented=linalg.lstsq(np.column_stack([f['X'],Za]),f['Y'])[0][j]
                    benchmarks.append(dict(model=label,outcome=y,block=name,r2_treatment=rD,r2_outcome=rY,
                        maximum_bias=bound,scaled_maximum_bias=scale*bound,
                        observed_adjusted_beta=float(augmented),scaled_adjusted_beta=float(scale*augmented),
                        bias_bound_as_fraction_of_estimate=float(bound/abs(beta))))
                print('SENSITIVITY',label,y,'rate',round(scale*beta,4),'RV',round(rv,5),flush=True)
                save(rows,'linear_confounding_models.csv')
                pd.DataFrame(benchmarks).to_csv(R/'confounding_benchmarks.csv',index=False)
    # Hold the baseline PPML mean weights and sample fixed for exposure projections.
    for y in ['homicide','firearm']:
        for exposure,xs,test in [('nonfire',AGGREGATE,'n_loss_lag'),('logging',ALIGNED,'n_timber_lag')]:
            f=fit(d,y,xs,'fixed_weight_reference',check_lp=True)
            partial=f.absorber.residualize(f.data[xs].to_numpy(),f.mu)
            j=xs.index(test);D=residual(partial[:,j],np.delete(partial,j,axis=1),f.mu).ravel()
            base=float(np.sum(f.mu*D**2))
            for trend in [False,True]:
                q=f.data.copy();q['fe_stateyear']=q.pair*10000+q.year
                X=Absorber(q,trend=trend).residualize(q[xs].to_numpy(),f.mu)
                v=residual(X[:,j],np.delete(X,j,axis=1),f.mu).ravel()
                ratio=float(np.sum(f.mu*v*v)/base)
                variation.append(dict(outcome=y,exposure=exposure,pair_trends=trend,
                    baseline_fixed_weight_ss=base,remaining_exposure_variation_share=ratio,
                    n=len(q),municipalities=q.cvegeo.nunique(),pairs=q.pair.nunique()))
    pd.DataFrame(variation).to_csv(R/'pair_exposure_variation.csv',index=False)
    pd.DataFrame(curves).to_csv(R/'confounding_curve.csv',index=False)
    dump(check_formula(),'sensitivity_formula_validation.json')

if __name__=='__main__':run()
