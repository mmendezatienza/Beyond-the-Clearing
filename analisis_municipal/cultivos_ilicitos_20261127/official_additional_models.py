"""Original-source incidence/change checks and spatial registration sensitivity."""
from common import *
from linear import ols
def run():
    d=load();raw=pd.read_csv(R/'sedena_independent_grid.csv.gz',dtype={'cvegeo':str})
    d=d.merge(raw,on=['cvegeo','year'],how='left',validate='one_to_one').sort_values(['cvegeo','year'])
    linear=[];spatialrows=[];fails=[];diag=[]
    xs=['agriculture_l1','logging_l1','complement_l1','burn_l1','logpop','log_legal_l2']
    for crop in ['poppy','cannabis']:
        name='raw_'+crop+'_ha';anyname='raw_'+crop+'_any';change='raw_'+crop+'_asinh_change'
        d[anyname]=d[name].gt(0).where(d[name].notna()).astype(float)
        d[change]=np.arcsinh(d[name])-np.arcsinh(d.groupby('cvegeo')[name].shift(1))
        for trend in [False,True]:
            for y,start in [(anyname,2011),(change,2012)]:
                q=d[d.year.between(start,2022)&d.population.gt(0)]
                try:
                    f=ols(q,y,xs,'original_linear'+('_trends' if trend else ''),trend=trend,tests=['agriculture_l1'])
                    r=next(x for x in f['rows'] if x['term']=='agriculture_l1')
                    r.update(family='original_incidence_change',scaled_difference=.1*r['beta'],scaled_lo=.1*r['lo'],scaled_hi=.1*r['hi'],effect_scale=.1)
                    linear.append(r)
                except Exception as e:fails.append(dict(outcome=y,trend=trend,error=repr(e)))
            q=d[d.year.between(2011,2022)&d.population.gt(0)]
            terms=xs+['n_'+x+'_l1' for x in ['agriculture','logging','complement','burn']]
            try:
                f,r=record_ppml(q,name,terms,'original_spatial'+('_trends' if trend else ''),
                    {'agriculture_l1':.1,'n_agriculture_l1':.1},trend=trend,family='original_crop_spatial')
                spatialrows+=r;diag.append(dict(outcome=name,trend=trend,**f.diagnostics))
            except Exception as e:fails.append(dict(outcome=name,model='spatial',trend=trend,error=repr(e)))
    save(linear,'official_incidence_change_models.csv');save(spatialrows,'official_spatial_models.csv')
    pd.DataFrame(diag).to_csv(R/'official_spatial_convergence.csv',index=False);dump(fails,'official_additional_failures.json')
    print('ORIGINAL ADDITIONAL COMPLETE',len(linear),len(spatialrows),len(fails),flush=True)
if __name__=='__main__':run()
