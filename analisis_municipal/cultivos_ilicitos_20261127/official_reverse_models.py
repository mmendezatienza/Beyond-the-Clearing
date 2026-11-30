"""Reverse ordering, recomputed with the original-source operation series."""
from common import *
def run():
    d=load();raw=pd.read_csv(R/'sedena_independent_grid.csv.gz',dtype={'cvegeo':str})
    d=d.merge(raw,on=['cvegeo','year'],how='left',validate='one_to_one').sort_values(['cvegeo','year']).copy()
    for crop in ['poppy','cannabis']:
        name='raw_'+crop+'_pp';d[name]=100*d['raw_'+crop+'_ha']/d.land_area_ha
        d[name+'_l1']=d.groupby('cvegeo')[name].shift(1)
    q=d[d.year.between(2012,2022)&d.population.gt(0)].copy();rows=[];fails=[];diag=[]
    for y in ['agriculture_nonfire_ha','logging_nonfire_ha','nonfire_tc30_ha']:
        for trend in [False,True]:
            try:
                f,r=record_ppml(q,y,['raw_poppy_pp_l1','raw_cannabis_pp_l1','burn_l1','logpop','log_legal_l2'],
                    'original_crop_precedes_loss'+('_trends' if trend else ''),{'raw_poppy_pp_l1':.01,'raw_cannabis_pp_l1':.01},
                    trend=trend,family='original_reverse_ordering')
                rows+=r;diag.append(dict(outcome=y,trend=trend,**f.diagnostics))
            except Exception as e:fails.append(dict(outcome=y,trend=trend,error=repr(e)))
    save(rows,'official_reverse_models.csv');pd.DataFrame(diag).to_csv(R/'official_reverse_convergence.csv',index=False)
    dump(fails,'official_reverse_failures.json');print('ORIGINAL REVERSE COMPLETE',len(rows),len(fails),flush=True)
if __name__=='__main__':run()
