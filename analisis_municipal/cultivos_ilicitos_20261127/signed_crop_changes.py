"""Signed changes in recorded destruction, no claim about cultivation growth."""
from common import *
from linear import ols

def run():
    d=load();rows=[];fails=[]
    for crop in ['poppy','cannabis']:
        for measure in ['pp','asinh']:
            name=crop+'_'+measure;out=name+'_change'
            d[out]=d[name]-d.groupby('cvegeo')[name].shift(1)
            q=d[d.year.between(2012,2022)&d.population.gt(0)].copy()
            for trend in [False,True]:
                label='change_'+measure+('_trends' if trend else '')
                try:
                    xs=['agriculture_l1','logging_l1','complement_l1','burn_l1','logpop','log_legal_l2']
                    f=ols(q,out,xs,label,trend=trend,tests=['agriculture_l1'])
                    r=next(x for x in f['rows'] if x['term']=='agriculture_l1')
                    r.update(family='signed_crop_changes',effect_scale=.1,scaled_difference=.1*r['beta'],
                        scaled_lo=.1*r['lo'],scaled_hi=.1*r['hi'])
                    rows.append(r);print('SIGNED CHANGE',crop,measure,trend,r['scaled_difference'],r['score_p'],flush=True)
                except Exception as e:fails.append(dict(model=label,outcome=out,error=repr(e)))
    save(rows,'signed_crop_changes.csv');dump(fails,'signed_crop_change_failures.json')
if __name__=='__main__':run()
