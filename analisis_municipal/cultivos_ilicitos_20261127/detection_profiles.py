"""Descriptive forest trajectories around first *recorded* crop operations.

Reference event time is -3, so loss immediately before detection is not absorbed
into the omitted year. These are detection profiles, not causal event effects.
"""
from common import *
from linear import ols

def stack(d,crop,threshold,comparison,first_cohort=2006,last_cohort=2019):
    u=d[d.year.eq(2003)][['cvegeo','state','forest2000_pct','population',
        'first_'+crop,'first_'+crop+'_1ha']].copy().set_index('cvegeo')
    u=u[u.population.gt(0)&u.forest2000_pct.notna()]
    first='first_'+crop+('_1ha' if threshold==1 else '')
    u['fbin']=pd.cut(u.forest2000_pct,[-np.inf,10,25,50,75,np.inf],labels=False)
    u['pbin']=pd.cut(u.population,[-np.inf,10000,50000,np.inf],labels=False)
    u['stratum']=u.state*100+(u.fbin*3+u.pbin if comparison=='historical_bins' else 0)
    frames=[];audit=[]
    for cohort in range(first_cohort,last_cohort+1):
        z=u[u[first].eq(cohort)|u[first].gt(cohort+3)].copy();z['treated']=z[first].eq(cohort).astype(int)
        n=z.groupby('stratum').treated.agg(['sum','size']);n['controls']=n['size']-n['sum']
        good=n.index[n['sum'].gt(0)&n.controls.gt(0)];z=z[z.stratum.isin(good)]
        if z.empty:continue
        q=d[d.year.between(cohort-3,cohort+3)].merge(z.reset_index()[['cvegeo','stratum','treated']],on='cvegeo',validate='many_to_one')
        # Balanced observed forest outcomes, without selecting on their values.
        complete=q.groupby('cvegeo')[['agriculture','logging','nonfire']].count().eq(7).all(axis=1)
        q=q[q.cvegeo.isin(complete[complete].index)]
        n=q.drop_duplicates('cvegeo').groupby('stratum').treated.agg(['sum','size']);n['controls']=n['size']-n['sum']
        good=n.index[n['sum'].gt(0)&n.controls.gt(0)];q=q[q.stratum.isin(good)].copy()
        if q.empty:continue
        q['sampling_weight']=np.where(q.treated.eq(1),1.,q.stratum.map(n['sum'])/q.stratum.map(n.controls))
        q['municipality_original']=q.cvegeo;q.cvegeo=q.cvegeo+'_'+str(cohort)
        q['design_cohort']=cohort;q['event_time']=q.year-cohort
        q['fe_stateyear']=(cohort*100000+q.stratum)*10000+q.year
        for k in [-2,-1,0,1,2,3]:q['e_'+str(k).replace('-','m')]=q.treated*q.event_time.eq(k)
        frames.append(q)
        units=q.drop_duplicates('cvegeo');audit.append(dict(cohort=cohort,treated=int(units.treated.sum()),controls=int(units.treated.eq(0).sum()),states=q.state.nunique(),strata=q.stratum.nunique()))
    return pd.concat(frames,ignore_index=True) if frames else pd.DataFrame(),audit

def run():
    late='--late' in sys.argv
    official='--official' in sys.argv
    suffix=('_official' if official else '')+('_late' if late else '')
    d=load();rows=[];tests=[];support=[];fail=[]
    if official:
        raw=pd.read_csv(R/'sedena_independent_grid.csv.gz',dtype={'cvegeo':str})
        for crop in ['poppy','cannabis']:
            for threshold in [0,1]:
                name='first_'+crop+('_1ha' if threshold else '')
                valid=raw['raw_'+crop+'_ha'].ge(1) if threshold else raw['raw_'+crop+'_ha'].gt(0)
                first=raw[valid].groupby('cvegeo').year.min()
                d[name]=d.cvegeo.map(first).fillna(9999)
    for crop in ['poppy','cannabis']:
        for threshold in [0,1]:
            for comparison in (['historical_bins'] if official else ['state','historical_bins']):
                q,audit=stack(d,crop,threshold,comparison,2014 if late else 2006);label=f'{crop}_threshold{threshold}_{comparison}'+suffix
                support.extend([dict(model=label,**r) for r in audit])
                if q.empty or q.design_cohort.nunique()<3:
                    fail.append(dict(model=label,error='Insufficient overlapping detection cohorts'));continue
                for y in ['agriculture','logging','nonfire']:
                    try:
                        xs=['e_m2','e_m1','e_0','e_1','e_2','e_3']
                        f=ols(q,y,xs,label,weight='sampling_weight',cohort=True,tests=['e_m1','e_0'])
                        for row in f['rows']:
                            row.update(crop=crop,threshold=threshold,comparison=comparison,
                                treated=sum(x['treated'] for x in audit),original_municipalities=q.municipality_original.nunique(),
                                interpretation='Difference relative to event time -3 around first recorded eradication; not crop onset or a randomized intervention.')
                            rows.append(row)
                            if row['term'] in ['e_m1','e_0']:
                                tests.append(dict(**row,family='detection_profiles'))
                        print('DETECTION',label,y,'treated',sum(x['treated'] for x in audit),flush=True)
                        pd.DataFrame(rows).to_csv(R/('detection_profile_coefficients'+suffix+'.csv'),index=False)
                        save(tests,'detection_profile_tests'+suffix+'.csv')
                    except Exception as e:fail.append(dict(model=label,outcome=y,error=repr(e)))
    pd.DataFrame(support).to_csv(R/('detection_overlap'+suffix+'.csv'),index=False)
    dump(fail,'detection_failures'+suffix+'.json')
    print('DETECTION PROFILES COMPLETE',len(tests),'target contrasts',flush=True)
if __name__=='__main__':run()
