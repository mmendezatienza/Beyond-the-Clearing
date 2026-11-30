"""Outcome-blind adjacent matching and finer common-shock comparisons."""
from common import *
import networkx as nx

def prepare():
    d=load();ids=sorted(d.cvegeo.unique())
    b=d[d.year.eq(2011)][['cvegeo','state','land_area_ha','forest2000_pct']].copy()
    pop=pd.read_csv(T/'panel_temporal_espacial_2010_2025.csv.gz',dtype={'cvegeo':str},usecols=['cvegeo','year','population'])
    pop=pop[pop.year.eq(2010)][['cvegeo','population']].rename(columns={'population':'population2010'})
    b=b.merge(pop,on='cvegeo',validate='one_to_one').set_index('cvegeo').loc[ids]
    assert b.population2010.gt(0).all() and b.land_area_ha.gt(0).all()
    x=np.column_stack([np.log(b.population2010),np.log(b.land_area_ha),b.forest2000_pct])
    z=(x-x.mean(0))/x.std(0)
    geo=pd.read_csv(T/'soporte_geografico.csv',dtype={'cvegeo':str}).cvegeo.tolist()
    W=sparse.load_npz(T/'adyacencia_queen.npz').tocsr();lookup={c:i for i,c in enumerate(geo)}
    ix=[lookup[c] for c in ids];W=W[ix][:,ix].tocsr();a,c=W.nonzero()
    edges=[(int(i),int(j)) for i,j in zip(a,c) if i<j and b.state.iloc[i]==b.state.iloc[j]]
    pairs=[]
    for state in sorted(b.state.unique()):
        G=nx.Graph();nodes=np.flatnonzero(b.state.to_numpy()==state);G.add_nodes_from(nodes)
        for i,j in edges:
            if b.state.iloc[i]!=state:continue
            cost=float(np.sum((z[i]-z[j])**2))
            G.add_edge(i,j,weight=-cost-1e-12*(i*len(ids)+j),cost=cost)
        m=nx.max_weight_matching(G,maxcardinality=True,weight='weight')
        for i,j in sorted(tuple(sorted(e)) for e in m):
            pairs.append(dict(a=ids[i],b=ids[j],state=int(state),cost=float(np.sum((z[i]-z[j])**2))))
    pairs=pd.DataFrame(pairs).sort_values(['state','a','b']).reset_index(drop=True)
    pairs['pair']=np.arange(len(pairs))
    long=pd.concat([pairs[['pair','a']].rename(columns={'a':'cvegeo'}),pairs[['pair','b']].rename(columns={'b':'cvegeo'})],ignore_index=True)
    assert long.cvegeo.is_unique and len(long)==2*len(pairs)
    pairs.to_csv(R/'municipal_pairs.csv',index=False)
    b.reset_index().merge(long,on='cvegeo',how='left').to_csv(R/'matching_profiles.csv',index=False)
    out=d.merge(long,on='cvegeo',validate='many_to_one');out.to_csv(R/'paired_panel.csv.gz',index=False)
    dump(dict(pairs=len(pairs),municipalities=len(long),unmatched=len(ids)-len(long),
        states=pairs.state.nunique(),cost_median=float(pairs.cost.median()),cost_p95=float(pairs.cost.quantile(.95)),
        criteria='Maximum cardinality minimum standardized squared-distance matching along same-state queen edges, using log population in 2010, log fixed land area, and canopy cover in 2000. No violence outcomes, future loss or retrospective driver labels enter matching.',
        interpretation='Pair-year effects absorb shocks shared by each matched adjacent pair. This strengthens conditional comparisons without creating exogenous treatment assignment.'),'matching_audit.json')
    print('MATCHING',len(pairs),'pairs',len(long),'municipalities',flush=True)
    return out

def run():
    d=prepare();rows=[];coefs=[];diagnostics=[];support=[]
    for start,end in [(2018,2025),(2011,2025)]:
        q=d[d.year.between(start,end)].copy()
        for exposure,xs,test,scale in [('nonfire',AGGREGATE,'n_loss_lag',.1),('logging',ALIGNED,'n_timber_lag',.01)]:
            for y in ['homicide','firearm']:
                for family,trend in [('stateyear',False),('pairyear',False),('pairyear',True)]:
                    p=q.copy()
                    if family=='pairyear':p['fe_stateyear']=p.pair*10000+p.year
                    label=f'{exposure}_{start}_{end}_{family}'+('_trends' if trend else '')
                    f,r=collect(p,y,xs,label,test,trend=trend,scale=scale)
                    r.update(fe_family=family,start=start,end=end,pairs=f.data.pair.nunique())
                    rows.append(r);coefs+=f.rows
                    diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
                    # Refit broad state-year effects on exactly the fine-model rows.
                    if family=='pairyear':
                        matched=f.data.drop(columns='fe_stateyear')
                        mf=fit(matched,y,xs,label+'_matched_stateyear',check_lp=True)
                        a=next(v.copy() for v in mf.rows if v['term']==test)
                        a.update(effect_scale=scale,effect_pct=100*np.expm1(scale*a['beta']),
                            lo_pct=100*np.expm1(scale*a['lo']),hi_pct=100*np.expm1(scale*a['hi']))
                        support.append(a)
                    save(rows,'paired_models.csv')
                    pd.DataFrame(diagnostics).to_csv(R/'paired_convergence.csv',index=False)
    pd.DataFrame(coefs).to_csv(R/'paired_all_coefficients.csv',index=False)
    pd.DataFrame(support).to_csv(R/'paired_matched_support.csv',index=False)

if __name__=='__main__':run()
