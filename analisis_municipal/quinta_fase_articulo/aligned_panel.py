"""Fire-aligned timber-setting exposures on the original geographic support."""
from common import *
from scipy import sparse

COMPONENTS=['timber','other','burn']
ALIGNED=[x+'_lag' for x in COMPONENTS]+['n_'+x+'_lag' for x in COMPONENTS]


def prepare():
    a=pd.read_csv(R/'logging_nonfire_2001_2025.csv.gz',dtype={'cvegeo':str})
    ids=pd.read_csv(T/'soporte_geografico.csv',dtype={'cvegeo':str}).cvegeo.tolist()
    matrices={'n':sparse.load_npz(T/'adyacencia_queen.npz').tocsr(),
              'rook':sparse.load_npz(Q/'adjacency_rook.npz').tocsr(),
              'ring2':sparse.load_npz(Q/'adjacency_second_order.npz').tocsr()}
    frames=[]
    sources=['logging_nonfire_ha','other_nonfire_ha','fire_tc30_ha']
    for year in range(2010,2026):
        v=a[a.year.eq(year)].set_index('cvegeo').reindex(ids)
        q=pd.DataFrame(dict(cvegeo=ids,year=year))
        for component,source in zip(COMPONENTS,sources):
            q[component]=100*v[source].to_numpy()/v.land_area_ha.to_numpy()
            for prefix,W in matrices.items():
                valid=v[source].notna()&v.land_area_ha.gt(0)
                den=W@v.land_area_ha.where(valid,0).to_numpy()
                z=np.divide(100*(W@v[source].fillna(0).to_numpy()),den,
                    out=np.full(len(ids),np.nan),where=den>0)
                z[W@(~valid).astype(int).to_numpy()>0]=np.nan
                q[prefix+'_'+component]=z
        frames.append(q)
    x=pd.concat(frames,ignore_index=True).sort_values(['cvegeo','year'])
    names=[c for c in x if c not in ['cvegeo','year']]
    for c in names:x[c+'_lag']=x.groupby('cvegeo')[c].shift(1)
    base=pd.read_csv(T/'panel_motores_2010_2025.csv.gz',dtype={'cvegeo':str})
    d=base.merge(x,on=['cvegeo','year'],validate='one_to_one')
    mills=pd.read_csv(R/'denue2016_municipal.csv',dtype={'cvegeo':str})
    d=d.merge(mills,on='cvegeo',validate='many_to_one')
    profile=pd.read_csv(A/'panel_municipal.csv.gz',dtype={'cvegeo':str})
    b=profile[profile.year.eq(2015)][['cvegeo','population','treecover2000_pct']].copy()
    b=b.rename(columns={'population':'population2015','treecover2000_pct':'forest2000_pct'})
    d=d.merge(b,on='cvegeo',validate='many_to_one')
    ids_common=set(common_sample().cvegeo)
    for source in ['log_other_manufacturing2016','forest2000_pct','population2015']:
        if source=='log_other_manufacturing2016':
            # Counts in the economic directory, including zeros, are fixed context.
            d[source]=np.log1p(d.other_manufacturing2016)
        z=np.log(d[source]) if source=='population2015' else d[source]
        # Center on the fixed recent municipality universe, once per municipality.
        u=d.loc[d.year.eq(2018)&d.cvegeo.isin(ids_common),['cvegeo']].copy()
        center=float(z.loc[u.index].mean());spread=float(z.loc[u.index].std())
        d['z_'+source]=(z-center)/spread
    for source in COMPONENTS:
        assert (d[source+'_lag']-d[source].groupby(d.cvegeo).shift(1)).abs().max()<1e-10
    e1=(d.timber_lag+d.other_lag-d.loss_lag).abs().max()
    e2=(d.n_timber_lag+d.n_other_lag-d.n_loss_lag).abs().max()
    e3=(d.n_burn_lag-d.n_fire_lag).abs().max()
    assert max(e1,e2,e3)<1e-6,(e1,e2,e3)
    d=d[d.cvegeo.isin(ids_common)&d.year.between(2011,2025)].copy()
    assert d[ALIGNED].notna().all().all()
    d.to_csv(R/'aligned_panel_2011_2025.csv.gz',index=False)
    audit=dict(municipalities=d.cvegeo.nunique(),years=15,n=len(d),
        own_decomposition_max_error=float(e1),neighbor_decomposition_max_error=float(e2),
        fire_replication_max_error=float(e3),
        mills_in_sample=int(d.loc[d.year.eq(2018),'mill_present2016'].sum()),
        description='Local and neighboring non-fire loss decomposed into retrospective logging and complementary settings; annual fire loss retained separately. All neighboring exposures formed before restricting the municipal sample.')
    dump(audit,'aligned_panel_audit.json');print(audit,flush=True)
    cols=ALIGNED+['n_loss_lag','homicide','firearm','homicide_rate','firearm_rate','population']
    desc=d[d.year.ge(2018)][cols].describe(percentiles=[.25,.5,.75,.95,.99]).T
    desc.to_csv(R/'descriptives.csv')
    return d


def load():return pd.read_csv(R/'aligned_panel_2011_2025.csv.gz',dtype={'cvegeo':str})


if __name__=='__main__':prepare()
