"""Focused diagnostics added after aligned results: direct contrasts and extensive margin.

The direct contrasts evaluate differences claimed in interpretation; the indicator
check asks whether a continuous slope is proxying the presence of any annual loss.
These are adaptive follow-ups and are included in the full stage register.
"""
from aligned_panel import *
from scipy.spatial.distance import cdist
import geopandas as gpd

d=load();d=d[d.year.ge(2018)].copy();rows=[];diagnostics=[];matching=[];hac=[]
g=gpd.read_file(A/'segunda_fase/municipios_2025.gpkg').set_index('cvegeo')
points=g.to_crs(4326).geometry.representative_point()
for y in ['homicide','firearm']:
    for trend in [False,True]:
        label='aligned_diagnostic'+('_trends' if trend else '')
        f=fit(d,y,ALIGNED,label,trend=trend,check_lp=True)
        if trend:
            b=fit(f.data,y,ALIGNED,'aligned_matched_baseline')
            r=next(a.copy() for a in b.rows if a['term']=='n_timber_lag')
            for key,prefix in [('beta','effect'),('lo','lo'),('hi','hi')]:r[prefix+'_pct']=100*np.expm1(.01*r[key])
            matching.append(r)
        # A positive-semidefinite spatial kernel, with municipal scores summed over time.
        X=f.residual_x;U=pd.DataFrame(X*(f.data[y].to_numpy()-f.mu)[:,None],columns=ALIGNED).groupby(f.data.cvegeo.to_numpy()).sum()
        H=np.linalg.inv((X*f.mu[:,None]).T@X)
        loc=points.reindex(U.index);lat=np.deg2rad(loc.y);lon=np.deg2rad(loc.x)
        xyz=6371*np.column_stack([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
        distances=cdist(xyz,xyz)
        j=ALIGNED.index('n_timber_lag')
        for bw in [50,100,200]:
            K=np.exp(-.5*(distances/bw)**2);V=H@(U.to_numpy().T@K@U.to_numpy())@H
            se=float(np.sqrt(V[j,j]));b=float(f.beta[j])
            hac.append(dict(outcome=y,trend=trend,length_scale_km=bw,beta=b,se=se,
                effect_pct=100*np.expm1(.01*b),lo_pct=100*np.expm1(.01*(b-1.96*se)),
                hi_pct=100*np.expm1(.01*(b+1.96*se))))
        # beta_neighbor_timber minus beta_neighbor_other, reparameterized exactly.
        q=d.copy();q['n_loss_sum']=q.n_timber_lag+q.n_other_lag
        xs=[x for x in ALIGNED if x!='n_other_lag']+['n_loss_sum']
        f,r=record_fit(q,y,xs,'timber_minus_other'+('_trends' if trend else ''),['n_timber_lag'],trend=trend)
        for a in r:a['contrast']='Neighbor logging coefficient minus neighbor other-nonfire coefficient'
        rows+=r;diagnostics.append(dict(model=f.rows[0]['model'],outcome=y,**f.diagnostics))
        # Neighbor minus local logging at equal percentage-point increments.
        q=d.copy();q['timber_sum']=q.timber_lag+q.n_timber_lag
        xs=[x for x in ALIGNED if x!='timber_lag']+['timber_sum']
        f,r=record_fit(q,y,xs,'neighbor_minus_local'+('_trends' if trend else ''),['n_timber_lag'],trend=trend)
        for a in r:a['contrast']='Neighbor minus local logging coefficient; equal pp involve different land areas'
        rows+=r;diagnostics.append(dict(model=f.rows[0]['model'],outcome=y,**f.diagnostics))
        q=d.copy();q['n_timber_any']=q.n_timber_lag.gt(0).astype(int)
        f,r=record_fit(q,y,ALIGNED+['n_timber_any'],'logging_intensity'+('_trends' if trend else ''),
            ['n_timber_lag','n_timber_any'],trend=trend)
        for a in r:
            if a['term']=='n_timber_any':
                a.update(effect_scale=1.,effect_pct=100*np.expm1(a['beta']),
                    lo_pct=100*np.expm1(a['lo']),hi_pct=100*np.expm1(a['hi']))
        rows+=r;diagnostics.append(dict(model=f.rows[0]['model'],outcome=y,**f.diagnostics))
        save(rows,'shape_and_contrasts.csv')
pd.DataFrame(matching).to_csv(R/'aligned_matched_baseline.csv',index=False)
pd.DataFrame(hac).to_csv(R/'aligned_spatial_HAC.csv',index=False)
pd.DataFrame(diagnostics).to_csv(R/'shape_convergence.csv',index=False)
