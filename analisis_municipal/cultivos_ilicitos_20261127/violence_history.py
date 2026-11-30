"""Forest–violence heterogeneity by recurrent pre-window crop operations.

Direct interaction tests; no attribution of individual homicides or perpetrators.
"""
from common import *

def run():
    d=load();d=d[d.year.ge(2018)&d.population.gt(0)].copy()
    xs=[x+'_l1' for x in ['agriculture','logging','complement','burn','n_agriculture','n_logging','n_complement','n_burn']]
    rows=[];coefs=[];diag=[];failed=[]
    for crop in ['poppy','cannabis']:
        for history in ['pre2018','pre2001']:
            q=d.copy();group=crop+'_history_'+history
            terms=xs+[x+'_group' for x in xs]
            for x in xs:q[x+'_group']=q[x]*q[group]
            for y in ['homicide','firearm']:
                for trend in [False,True]:
                    label=crop+'_'+history+('_trends' if trend else '')
                    try:
                        f,r=record_ppml(q,y,terms,label,{'agriculture_l1_group':.1,'n_agriculture_l1_group':.1},trend=trend,offset='population',family='violence_history')
                        for row in r:
                            term=row['term'].removesuffix('_group');j=terms.index(term);k=terms.index(row['term'])
                            b0=f.beta[j];b1=f.beta[j]+f.beta[k]
                            variance=f.covariance[j,j]+f.covariance[k,k]+2*f.covariance[j,k]
                            row.update(group0_effect_pct=float(100*np.expm1(.1*b0)),group1_effect_pct=float(100*np.expm1(.1*b1)),
                                group1_beta=float(b1),group1_se=float(np.sqrt(variance)),
                                group1_municipalities=int(f.data[f.data[group].eq(1)].cvegeo.nunique()),
                                history=crop+'_'+history,
                                contrast='Interaction: ratio of forest-associated rate ratios between recurrent-operation history and comparison municipalities; not a difference in homicide percentages.')
                            rows.append(row)
                        coefs+=f.rows;diag.append(dict(model=label,outcome=y,**f.diagnostics))
                        save(rows,'violence_history_models.csv')
                    except Exception as e:
                        print('HISTORY MODEL FAILED',label,y,repr(e),flush=True);failed.append(dict(model=label,outcome=y,error=repr(e)))
    pd.DataFrame(coefs).to_csv(R/'violence_history_all_coefficients.csv',index=False)
    pd.DataFrame(diag).to_csv(R/'violence_history_convergence.csv',index=False)
    dump(failed,'violence_history_failures.json')
    print('VIOLENCE HISTORY COMPLETE',len(rows),'target contrasts',flush=True)
if __name__=='__main__':run()
