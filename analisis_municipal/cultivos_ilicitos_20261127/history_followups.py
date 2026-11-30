"""Adaptive checks of the nominal regional poppy-history interaction.

Information-based exclusions are selected from full-sample information, never by
the excluded sample's coefficient or p value. These followups are exploratory.
"""
from common import *

def run():
    d=load();d=d[d.year.ge(2018)&d.population.gt(0)].copy()
    xs=[x+'_l1' for x in ['agriculture','logging','complement','burn','n_agriculture','n_logging','n_complement','n_burn']]
    terms=xs+[x+'_group' for x in xs];rows=[];fails=[];info=[];support=[]
    for history in ['pre2018','pre2001']:
        group='poppy_history_'+history;q=d.copy()
        for x in xs:q[x+'_group']=q[x]*q[group]
        for y in ['homicide','firearm']:
            for trend in [False,True]:
                z=q.copy();z['fe_stateyear']=(z.state*10+z[group])*10000+z.year
                label='history_year_'+history+('_trends' if trend else '')
                try:
                    f,r=record_ppml(z,y,terms,label,{'n_agriculture_l1_group':.1},trend=trend,offset='population',family='history_calendar_followup')
                    rows+=r
                except Exception as e:fails.append(dict(model=label,outcome=y,error=repr(e)))
        if history!='pre2018':continue
        for y in ['homicide','firearm']:
            try:
                f,r=record_ppml(q,y,terms,'concentration_reference',{'n_agriculture_l1_group':.1},trend=True,offset='population',family='history_concentration')
                rows+=r;j=terms.index('n_agriculture_l1_group');other=[k for k in range(len(terms)) if k!=j]
                Z=f.residual_x[:,other];v=f.residual_x[:,j];root=np.sqrt(f.mu)
                v=v-Z@linalg.lstsq(Z*root[:,None],v*root)[0]
                detail=f.data[['cvegeo','state',group,'n_agriculture_l1']].copy()
                detail['information']=f.mu*v*v
                for unit in ['state','cvegeo']:
                    a=detail.groupby(unit).information.sum().sort_values(ascending=False)
                    share=a/a.sum()
                    for code,amount in share.items():info.append(dict(outcome=y,unit=unit,code=code,information_share=amount))
                    top=list(share.index[:2])
                    exclusions=[([code],str(code)) for code in top]+[(top,'top2_joint')]
                    for excluded,tag in exclusions:
                        z=q[~q[unit].isin(excluded)].copy();label='omit_'+unit+'_'+tag
                        try:
                            ff,rr=record_ppml(z,y,terms,label,{'n_agriculture_l1_group':.1},trend=True,offset='population',family='history_concentration')
                            for row in rr:row.update(exclusion_unit=unit,excluded_codes='|'.join(map(str,excluded)))
                            rows+=rr
                        except Exception as e:fails.append(dict(model=label,outcome=y,error=repr(e)))
                for g,z in f.data.groupby(group):
                    x=z.n_agriculture_l1
                    support.append(dict(outcome=y,group=int(g),municipalities=z.cvegeo.nunique(),observations=len(z),
                        p25=float(x.quantile(.25)),median=float(x.median()),p75=float(x.quantile(.75)),p95=float(x.quantile(.95)),
                        within_sd=float((x-z.groupby('cvegeo').n_agriculture_l1.transform('mean')).std())))
            except Exception as e:fails.append(dict(model='concentration_reference',outcome=y,error=repr(e)))
    save(rows,'history_followup_models.csv');pd.DataFrame(info).to_csv(R/'history_information.csv',index=False)
    pd.DataFrame(support).to_csv(R/'history_exposure_support.csv',index=False)
    dump(fails,'history_followup_failures.json');print('HISTORY FOLLOWUPS COMPLETE',len(rows),len(fails),flush=True)
if __name__=='__main__':run()
