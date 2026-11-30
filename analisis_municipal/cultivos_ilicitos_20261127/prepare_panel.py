from common import *

def run():
    base=pd.read_csv(A/'panel_municipal.csv.gz',dtype={'cvegeo':str},usecols=['cvegeo','year','population','treecover2000_pct'])
    forest=pd.read_csv(F/'logging_nonfire_2001_2025.csv.gz',dtype={'cvegeo':str})
    d=forest.merge(base,on=['cvegeo','year'],validate='one_to_one')
    d['state']=d.cvegeo.str[:2].astype(int);d['forest2000_pct']=d.treecover2000_pct
    drugs=pd.read_csv(R/'crop_operations_grid_1990_2022.csv.gz',dtype={'cvegeo':str}).drop(columns='state')
    d=d.merge(drugs,on=['cvegeo','year'],how='left',validate='one_to_one')
    history=pd.read_csv(R/'historical_crop_profiles.csv',dtype={'cvegeo':str}).drop(columns='state')
    d=d.merge(history,on='cvegeo',validate='many_to_one')
    hist=drugs[drugs.year.between(2011,2017)].groupby('cvegeo')[['poppy_any','cannabis_any']].sum()
    for crop in ['poppy','cannabis']:
        d[crop+'_history_pre2001']=d['history_'+crop+'_years'].ge(3).astype(int)
        d[crop+'_history_pre2018']=d.cvegeo.map(hist[crop+'_any']).ge(3).astype(int)
    legal=pd.read_csv(A/'segunda_fase/siap_municipal_2003_2025.csv.gz',dtype={'cvegeo':str})
    d=d.merge(legal[['cvegeo','year','gross_sown_ha','maizegrain_sown_ha','avocado_sown_ha','pasture_sown_ha','perennial_sown_ha','annual_sown_ha','agricola_available']],on=['cvegeo','year'],how='left',validate='one_to_one')
    thresholds=pd.read_csv(A/'segunda_fase/hansen_auditoria_umbrales_2001_2025.csv.gz',dtype={'cvegeo':str},usecols=['cvegeo','year','loss_tc10_ha','loss_tc50_ha'])
    d=d.merge(thresholds,on=['cvegeo','year'],validate='one_to_one')
    geo=pd.read_csv(T/'soporte_geografico.csv',dtype={'cvegeo':str}).cvegeo.tolist()
    W=sparse.load_npz(T/'adyacencia_queen.npz').tocsr()
    extra=R/'agriculture_nonfire_2001_2025.csv.gz'
    if extra.exists():
        new=pd.read_csv(extra,dtype={'cvegeo':str})
        cols=['permanent_nonfire_ha','shifting_nonfire_ha','agriculture_nonfire_ha','complement_nonfire_ha']
        d=d.merge(new[['cvegeo','year']+cols],on=['cvegeo','year'],validate='one_to_one')
    else:cols=[]
    exposures={'nonfire':'nonfire_tc30_ha','burn':'fire_tc30_ha','logging':'logging_nonfire_ha',
        'loss10':'loss_tc10_ha','loss50':'loss_tc50_ha'}
    exposures.update({x.replace('_nonfire_ha',''):x for x in cols})
    frames=[]
    for year,q in d.groupby('year'):
        v=q.set_index('cvegeo').reindex(geo);f=pd.DataFrame(dict(cvegeo=geo,year=year))
        for name,col in exposures.items():
            f[name]=100*v[col].to_numpy()/v.land_area_ha.to_numpy()
            ok=v[col].notna()&v.land_area_ha.gt(0);den=W@v.land_area_ha.where(ok,0).to_numpy()
            value=np.divide(100*(W@v[col].fillna(0).to_numpy()),den,out=np.full(len(v),np.nan),where=den>0)
            value[W@(~ok).astype(int).to_numpy()>0]=np.nan
            f['n_'+name]=value
        frames.append(f)
    d=d.merge(pd.concat(frames),on=['cvegeo','year'],validate='one_to_one').sort_values(['cvegeo','year'])
    d['logpop']=np.log(d.population.where(d.population.gt(0)))
    d['log_legal']=np.log1p(d.gross_sown_ha)
    for crop in ['poppy','cannabis']:
        d[crop+'_pp']=100*d[crop+'_ha']/d.land_area_ha
        d[crop+'_asinh']=np.arcsinh(d[crop+'_ha'])
        d[crop+'_log1p']=np.log1p(d[crop+'_ha'])
    d['cocaine_asinh']=np.arcsinh(d.cocaine_kg)
    d['meth_asinh']=np.arcsinh(d.meth_kg)
    shifts=list(exposures)+['n_'+x for x in exposures]+['poppy_pp','cannabis_pp','poppy_asinh','cannabis_asinh','log_legal','cocaine_asinh','meth_asinh']
    for name in shifts:
        for k in [1,2]:d[name+'_l'+str(k)]=d.groupby('cvegeo')[name].shift(k)
        if name in exposures:d[name+'_f1']=d.groupby('cvegeo')[name].shift(-1)
    coverage=pd.read_csv(R/'crop_location_completeness.csv')
    d=d.merge(coverage[['state','year','poppy_located_share','cannabis_located_share']],on=['state','year'],how='left',validate='many_to_one')
    mortality=pd.read_csv(T/'panel_temporal_espacial_2010_2025.csv.gz',dtype={'cvegeo':str},usecols=['cvegeo','year','homicide','firearm'])
    d=d.merge(mortality,on=['cvegeo','year'],how='left',validate='one_to_one')
    d.to_csv(R/('analysis_panel.csv.gz' if extra.exists() else 'analysis_panel_base.csv.gz'),index=False)
    audit=dict(rows=len(d),municipalities=d.cvegeo.nunique(),years=[int(d.year.min()),int(d.year.max())],
        crop_intersection_available=extra.exists(),drug_data_end=2022,drug_years_after_2022_remain_missing=bool(d.loc[d.year.gt(2022),'poppy_ha'].isna().all()),
        primary_window=[2011,2022],sensitivity_window=[2005,2022],crop_positive_municipalities={c:int(d[d.year.between(2011,2022)&d[c+'_ha'].gt(0)].cvegeo.nunique()) for c in ['poppy','cannabis']},
        source='SEDENA located manual+fumigation hectares; zeros are no released located action, not no cultivation.')
    dump(audit,'panel_audit.json');print(json.dumps(audit,ensure_ascii=True),flush=True)
if __name__=='__main__':run()
