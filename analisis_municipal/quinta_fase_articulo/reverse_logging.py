"""Bidirectional scope: prior local/regional violence and subsequent timber-setting loss.

Added after forward aligned models; retained regardless of direction/significance.
"""
from aligned_panel import *
d=load();area=pd.read_csv(R/'logging_nonfire_2001_2025.csv.gz',dtype={'cvegeo':str},
    usecols=['cvegeo','year','logging_nonfire_ha'])
d=d.merge(area,on=['cvegeo','year'],validate='one_to_one');rows=[];diagnostics=[]
for violence in ['homicide','firearm']:
    tested=[violence+'_rate10_lag','n_'+violence+'_rate10_lag']
    xs=tested+['logpop']
    for start,end in [(2018,2025),(2011,2025)]:
        for trend in [False,True]:
            name=f'reverse_logging_{violence}_{start}_{end}'+('_trends' if trend else '')
            f,r=record_fit(d[d.year.between(start,end)],'logging_nonfire_ha',xs,name,tested,
                trend=trend,scale=1.,offset='land_area_ha')
            for a in r:a['violence_predictor']=violence
            rows+=r;diagnostics.append(dict(model=name,outcome='logging_nonfire_ha',**f.diagnostics))
            save(rows,'reverse_logging.csv')
pd.DataFrame(diagnostics).to_csv(R/'reverse_logging_convergence.csv',index=False)
