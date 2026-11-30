"""Poppy-history interaction recomputed from independently geocoded source."""
from common import *
def run():
    d=load();d=d[d.year.ge(2018)&d.population.gt(0)].copy()
    raw=pd.read_csv(R/'sedena_independent_grid.csv.gz',dtype={'cvegeo':str})
    raw['any']=raw.raw_poppy_ha.gt(0).astype(int)
    history=raw[raw.year.between(2011,2017)].groupby('cvegeo')['any'].sum().ge(3)
    d['raw_history']=d.cvegeo.map(history).astype(int)
    xs=[x+'_l1' for x in ['agriculture','logging','complement','burn','n_agriculture','n_logging','n_complement','n_burn']]
    for x in xs:d[x+'_group']=d[x]*d.raw_history
    terms=xs+[x+'_group' for x in xs];rows=[];fails=[];diag=[]
    for calendar in ['state_year','state_history_year']:
        q=d.copy()
        if calendar=='state_history_year':q['fe_stateyear']=(q.state*10+q.raw_history)*10000+q.year
        for y in ['homicide','firearm']:
            for trend in [False,True]:
                label='original_history_'+calendar+('_trends' if trend else '')
                try:
                    f,r=record_ppml(q,y,terms,label,{'agriculture_l1_group':.1,'n_agriculture_l1_group':.1},trend=trend,offset='population',family='original_history_followup')
                    rows+=r;diag.append(dict(model=label,outcome=y,**f.diagnostics))
                except Exception as e:fails.append(dict(model=label,outcome=y,error=repr(e)))
    save(rows,'official_history_models.csv');dump(fails,'official_history_failures.json')
    pd.DataFrame(diag).to_csv(R/'official_history_convergence.csv',index=False)
    print('ORIGINAL HISTORY COMPLETE',len(rows),len(fails),'recurrent units',int(history.sum()),flush=True)
if __name__=='__main__':run()
