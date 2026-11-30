"""Targeted source, geography, recording and influence checks of aligned logging."""
from aligned_panel import *


def geography_sources():
    d=load();d=d[d.year.ge(2018)].copy();rows=[];diagnostics=[]
    new=['rook_'+c+'_lag' for c in COMPONENTS]+['ring2_'+c+'_lag' for c in COMPONENTS]
    q=d.dropna(subset=new).copy()
    sizes=q.groupby('cvegeo').year.nunique();q=q[q.cvegeo.isin(sizes[sizes.eq(8)].index)]
    specs=[('queen_common',ALIGNED,['n_timber_lag']),
        ('rook_common',[c+'_lag' for c in COMPONENTS]+['rook_'+c+'_lag' for c in COMPONENTS],['rook_timber_lag']),
        ('two_rings',ALIGNED+['ring2_'+c+'_lag' for c in COMPONENTS],['n_timber_lag','ring2_timber_lag'])]
    for y in ['homicide','firearm']:
        for name,xs,tested in specs:
            for trend in [False,True]:
                label=name+('_trends' if trend else '')
                f,r=record_fit(q,y,xs,label,tested,trend=trend)
                rows+=r;diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
                save(rows,'aligned_spatial.csv')
    for y in ['doloso','arma_fuego']:
        for trend in [False,True]:
            label='SESNSP'+('_trends' if trend else '')
            f,r=record_fit(d,y,ALIGNED,label,['n_timber_lag'],trend=trend)
            rows+=r;diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
            save(rows,'aligned_spatial.csv')
    pd.DataFrame(diagnostics).to_csv(R/'aligned_spatial_convergence.csv',index=False)


def recording():
    exposures=load()[['cvegeo','year']+ALIGNED]
    d=pd.read_csv(Q/'location_panel.csv.gz',dtype={'cvegeo':str})
    d=d.merge(exposures,on=['cvegeo','year'],validate='one_to_one')
    rows=[];diagnostics=[]
    for y in ['homicide','firearm']:
        q=d.copy()
        for _ in range(20):
            units=q.groupby('cvegeo')[['located_'+y,'unpaired_'+y]].transform('sum').gt(0).all(axis=1)
            times=q.groupby(['state','year'])[['located_'+y,'unpaired_'+y]].transform('sum').gt(0).all(axis=1)
            keep=units&times
            if keep.all():break
            q=q[keep].copy()
        for prefix in ['all','located','unpaired']:
            f,r=record_fit(q,prefix+'_'+y,ALIGNED,'aligned_shared_support',['n_timber_lag'])
            rows+=r;diagnostics.append(dict(model='aligned_shared_support',outcome=prefix+'_'+y,**f.diagnostics))
            save(rows,'aligned_recording.csv')
        stack=[]
        for k,prefix in enumerate(['located','unpaired']):
            b=q.copy();b['count']=b[prefix+'_'+y];b.cvegeo=b.cvegeo+'_'+str(k)
            b['fe_stateyear']=(b.state*10000+b.year)*10+k
            for x in ALIGNED:b[x+'__unpaired']=b[x]*k
            stack.append(b)
        xs=ALIGNED+[x+'__unpaired' for x in ALIGNED]
        f,r=record_fit(pd.concat(stack,ignore_index=True),'count',xs,'aligned_category_contrast',['n_timber_lag__unpaired'])
        for a in r:a['outcome']=y;a['contrast']='Unpaired minus located coefficient'
        rows+=r;diagnostics.append(dict(model='aligned_category_contrast',outcome=y,**f.diagnostics))
        save(rows,'aligned_recording.csv')
    for threshold in [.8,.9]:
        q=d[d.pooled_homicides.ge(20)&d.pooled_coverage.ge(threshold)]
        for y in ['all_homicide','all_firearm']:
            for trend in [False,True]:
                label=f'aligned_coverage{int(100*threshold)}'+('_trends' if trend else '')
                f,r=record_fit(q,y,ALIGNED,label,['n_timber_lag'],trend=trend)
                rows+=r;diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
                save(rows,'aligned_recording.csv')
    pd.DataFrame(diagnostics).to_csv(R/'aligned_recording_convergence.csv',index=False)


def influence():
    d=load();d=d[d.year.ge(2018)];rows=[];diagnostics=[]
    for y in ['homicide','firearm']:
        for trend in [False,True]:
            for state in sorted(d.state.unique()):
                f=fit(d[d.state.ne(state)],y,ALIGNED,'omit_state',trend=trend)
                row=next(a.copy() for a in f.rows if a['term']=='n_timber_lag')
                row.update(omitted_state=int(state),effect_pct=100*np.expm1(.01*row['beta']),
                    lo_pct=100*np.expm1(.01*row['lo']),hi_pct=100*np.expm1(.01*row['hi']))
                rows.append(row);diagnostics.append(dict(outcome=y,trend=trend,state=int(state),**f.diagnostics))
            pd.DataFrame(rows).to_csv(R/'aligned_state_influence.csv',index=False)
            print('INFLUENCE',y,trend,'completed',flush=True)
    pd.DataFrame(diagnostics).to_csv(R/'aligned_influence_convergence.csv',index=False)


if __name__=='__main__':
    if '--recording' in sys.argv:recording()
    elif '--influence' in sys.argv:influence()
    else:geography_sources()
