"""Independent annual mapped forest-to-crop transitions, intensive PPML only.

Download support comprises units with at least one recorded crop operation in
2011-2022. All-zero outcome municipalities would be absorbed/separated in PPML;
this download sample must not be used for a population incidence regression.
"""
from common import *

def run():
    d=load();m=pd.read_csv(R/'crop_land_transitions_union_2010_2022.csv.gz',dtype={'cvegeo':str}).sort_values(['cvegeo','year'])
    raw=pd.read_csv(R/'sedena_independent_grid.csv.gz',dtype={'cvegeo':str})
    d=d.merge(raw,on=['cvegeo','year'],how='left',validate='one_to_one')
    assert not m.duplicated(['cvegeo','year']).any()
    for x in ['mb_annual','mb_perennial','mb_pasture','mb_urban']:
        m[x+'_l1']=m.groupby('cvegeo')[x].shift(1)
        # Every cached transition must be the immediately preceding calendar year.
        m.loc[m.year-m.groupby('cvegeo').year.shift(1)!=1,x+'_l1']=np.nan
    d=d.merge(m,on=['cvegeo','year'],how='left',validate='one_to_one')
    q=d[d.year.between(2011,2022)&d.population.gt(0)].copy();rows=[];failed=[];diag=[]
    for crop in ['raw_poppy','raw_cannabis','poppy','cannabis']:
        for trend in [False,True]:
            for timing in ['lag','joint']:
                terms=[x+'_l1' for x in ['mb_annual','mb_perennial','mb_pasture','mb_urban']]+['burn_l1','logpop','log_legal_l2']
                targets={'mb_annual_l1':.1}
                if timing=='joint':
                    terms+=['mb_annual','mb_perennial','mb_pasture','mb_urban','burn'];targets['mb_annual']=.1
                label='mapped_conversion_'+timing+('_trends' if trend else '')
                try:
                    f,r=record_ppml(q,crop+'_ha',terms,label,targets,trend=trend,family='mapped_forest_to_annual')
                    rows+=r;diag.append(dict(model=label,outcome=crop+'_ha',**f.diagnostics))
                except Exception as e:failed.append(dict(model=label,outcome=crop+'_ha',error=repr(e)))
            complete=q.dropna(subset=['mb_annual_l1','mb_perennial_l1','mb_pasture_l1','mb_urban_l1','logpop','log_legal_l2'])
            try:
                f,r=record_ppml(complete,crop+'_ha',['agriculture_l1','logging_l1','complement_l1','burn_l1','logpop','log_legal_l2'],
                    'hansen_same_transition_support'+('_trends' if trend else ''),{'agriculture_l1':.1},trend=trend,family='mapped_forest_to_annual')
                rows+=r;diag.append(dict(model='hansen_same_transition_support',outcome=crop+'_ha',**f.diagnostics))
            except Exception as e:failed.append(dict(model='hansen_same_transition_support',outcome=crop+'_ha',error=repr(e)))
            save(rows,'mapped_conversion_models.csv')
    pd.DataFrame(diag).to_csv(R/'mapped_conversion_convergence.csv',index=False)
    dump(failed,'mapped_conversion_failures.json')
    dump(dict(municipalities=m.cvegeo.nunique(),rows=len(m),transition_end_years=[int(m.year.min()),int(m.year.max())],
        note='Outcome-positive support for FE PPML; not a complete national conversion series or a labeled illicit-crop map.'),'mapped_conversion_model_support.json')
    print('MAPPED CONVERSION MODELS COMPLETE',len(rows),len(failed),flush=True)
if __name__=='__main__':run()
