"""Historical scope of the regional association and explicit period contrasts."""
from common import *

d=pd.read_csv(T/'panel_motores_2010_2025.csv.gz',dtype={'cvegeo':str})
ids=set(common_sample().cvegeo);d=d[d.cvegeo.isin(ids)&d.year.between(2011,2025)].copy()
drivers=[f'd{k}_lag' for k in range(8)]+[f'n_d{k}_lag' for k in range(8)]
assert d[drivers].notna().all().all()
rows=[];diagnostics=[]
for exposure,xs,tested,scale in [('nonfire',XS,'n_loss_lag',.1),('logging',drivers,'n_d4_lag',.01)]:
    for y in ['homicide','firearm']:
        for start,end in [(2011,2017),(2018,2025),(2011,2025)]:
            q=d[d.year.between(start,end)]
            label=f'{exposure}_{start}_{end}'
            f,r=record_fit(q,y,xs,label,[tested],scale=scale)
            rows+=r;diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
            save(rows,'temporal_models.csv')
        f,r=record_fit(d,y,xs,f'{exposure}_long_trends',[tested],trend=True,scale=scale)
        rows+=r;diagnostics.append(dict(model=f'{exposure}_long_trends',outcome=y,**f.diagnostics))
        q=d.copy();q['original_municipality']=q.cvegeo
        recent=q.year.ge(2018).astype(int)
        q['cvegeo']=q.cvegeo+'_'+recent.astype(str)
        for x in xs:q[x+'__recent']=q[x]*recent
        terms=xs+[x+'__recent' for x in xs]
        label=exposure+'_period_difference'
        f,r=record_fit(q,y,terms,label,[tested+'__recent'],scale=scale)
        for a in r:a['original_municipalities']=f.data.original_municipality.nunique();a['contrast']='Recent minus early coefficient, not a causal break'
        rows+=r;diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
        save(rows,'temporal_models.csv')
pd.DataFrame(diagnostics).to_csv(R/'temporal_convergence.csv',index=False)
print('HISTORICAL COMPARISONS COMPLETE',flush=True)
