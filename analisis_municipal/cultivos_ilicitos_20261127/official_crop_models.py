"""Crop-mechanism estimates using independently summed original SEDENA hectares."""
from common import *

def run():
    d=load();raw=pd.read_csv(R/'sedena_independent_grid.csv.gz',dtype={'cvegeo':str})
    d=d.merge(raw,on=['cvegeo','year'],how='left',validate='one_to_one');q=d[d.year.between(2011,2022)&d.population.gt(0)].copy()
    rows=[];diag=[];failed=[]
    for crop in ['poppy','cannabis']:
        for trend in [False,True]:
            variants=[('original_settings',['agriculture_l1','logging_l1','complement_l1','burn_l1','logpop','log_legal_l2'],{'agriculture_l1':.1}),
                ('original_aggregate',['nonfire_l1','burn_l1','logpop','log_legal_l2'],{'nonfire_l1':.1})]
            timed=[x+s for s in ['_l2','_l1','','_f1'] for x in ['agriculture','logging','complement','burn']]
            variants.append(('original_timing',timed+['logpop','log_legal_l2'],{x:.1 for x in ['agriculture_l2','agriculture_l1','agriculture','agriculture_f1']}))
            for label,xs,targets in variants:
                label+=('_trends' if trend else '')
                try:
                    f,r=record_ppml(q,'raw_'+crop+'_ha',xs,label,targets,trend=trend,family='original_reply_measurement')
                    rows+=r;diag.append(dict(model=label,outcome='raw_'+crop+'_ha',**f.diagnostics))
                except Exception as e:failed.append(dict(model=label,outcome='raw_'+crop+'_ha',error=repr(e)))
            save(rows,'official_crop_models.csv')
    pd.DataFrame(diag).to_csv(R/'official_crop_convergence.csv',index=False);dump(failed,'official_crop_failures.json')
    comparisons=[]
    for crop in ['poppy','cannabis']:
        for year,z in q.groupby('year'):
            x=z[crop+'_ha'];y=z['raw_'+crop+'_ha']
            comparisons.append(dict(crop=crop,year=year,curated_located_ha=x.sum(),original_located_ha=y.sum(),
                correlation=x.corr(y),exact_fraction=np.isclose(x,y,atol=.001).mean(),
                original_positive=int(y.gt(0).sum()),curated_positive=int(x.gt(0).sum())))
    pd.DataFrame(comparisons).to_csv(R/'official_curated_comparison.csv',index=False)
    print('ORIGINAL REPLY MODELS COMPLETE',len(rows),len(failed),flush=True)
if __name__=='__main__':run()
