"""Clean crop-operation records, preserving source geography and measurement scope."""
from pathlib import Path
import json,re,unicodedata,shutil
import numpy as np,pandas as pd
R=Path(__file__).resolve().parent;A=R.parent;T=A/'tercera_fase_publica'
def norm(s):return re.sub('[^A-Z0-9]','', ''.join(x for x in unicodedata.normalize('NFKD',str(s).upper()) if not unicodedata.combining(x)))
def run():
    raw=pd.read_csv(R/'mucd_raw_normalized.csv.gz',low_memory=False)
    raw['record_id']=np.arange(len(raw));raw['state']=raw.clave_ent
    valid=raw.cvemunicipio.between(1001,32999)&raw.cvemunicipio.mod(1000).between(1,998)
    raw['cvegeo']=raw.cvemunicipio.map(lambda x:str(int(x)).zfill(5) if pd.notna(x) else pd.NA)
    assert raw.loc[valid,'cvegeo'].str[:2].astype(int).eq(raw.loc[valid,'state']).all()
    assert not raw.loc[valid].duplicated(['cvegeo','year','month']).any()
    for crop,short in [('poppy','Ama'),('cannabis','Mar')]:
        raw[crop+'_manual_ha']=raw['Hec'+short+'_man_SEDENA']
        raw[crop+'_fumigation_ha']=raw['Hec'+short+'_fum_SEDENA']
        raw[crop+'_ha']=raw[crop+'_manual_ha']+raw[crop+'_fumigation_ha']
        raw[crop+'_plots']=raw['Pla'+short+'_man_SEDENA']+raw['Pla'+short+'_fum_SEDENA']
        raw[crop+'_navy_ha']=raw['M2'+short+'_SEMAR']/10000
        raw[crop+'_agency_sum_ha']=raw[crop+'_ha']+raw[crop+'_navy_ha']
    raw['cocaine_kg']=raw.AseCoc_SEDENA;raw['meth_kg']=raw.AseMet_SEDENA
    raw['meth_labs']=raw.LabMet_SEDENA
    raw['cannabis_seized_kg']=raw.AseMar_SEDENA;raw['opium_seized_kg']=raw.AseGomOpio_SEDENA
    values=[c for c in raw if c.endswith(('_ha','_plots','_kg','_labs'))]
    assert raw[values].ge(0).all().all() and raw[values].notna().all().all()
    national=raw.groupby('year')[values].sum();national.to_csv(R/'national_drug_operations.csv')
    geo=pd.read_csv(A/'segunda_fase/auditoria_geografia.csv',dtype={'cvegeo':str})
    geo['state']=geo.cvegeo.str[:2].astype(int);geo['namekey']=geo.nomgeo.map(norm)
    dup=geo.duplicated(['state','namekey'],keep=False)
    lookup={(r.state,r.namekey):r.cvegeo for r in geo[~dup].itertuples()}
    raw['exact_recovered']=pd.NA
    for ix,r in raw.loc[~valid&raw.state.notna()].iterrows():
        key=(int(r.state),norm(r.municipio))
        if key in lookup:raw.loc[ix,'exact_recovered']=lookup[key]
    recover=raw[raw.exact_recovered.notna()][['record_id','year','month','state','municipio','exact_recovered']+values]
    recover.to_csv(R/'exact_name_recoveries.csv',index=False)
    strict=raw[valid].copy();annual=strict.groupby(['cvegeo','year'])[values].sum().reset_index()
    annual.to_csv(R/'crop_operations_observed_1990_2022.csv.gz',index=False)
    stateyears=pd.MultiIndex.from_product([range(1,33),range(1990,2023)],names=['state','year'])
    counts=strict.groupby(['state','year']).size().rename('source_rows').reindex(stateyears,fill_value=0).to_frame()
    for crop in ['poppy','cannabis']:
        den=raw[raw.state.notna()].groupby(['state','year'])[crop+'_ha'].sum().reindex(stateyears,fill_value=0)
        num=strict.groupby(['state','year'])[crop+'_ha'].sum().reindex(stateyears,fill_value=0)
        counts[crop+'_reported_ha']=den;counts[crop+'_located_ha']=num
        counts[crop+'_located_share']=np.where(den.reindex(counts.index).eq(0),1.,num/den)
    counts.to_csv(R/'crop_location_completeness.csv')
    # An empty municipality-year denotes no located operation in the released
    # national registry, not verified absence of illicit cultivation.
    ids=sorted(geo.cvegeo.unique());grid=pd.MultiIndex.from_product([ids,range(1990,2023)],names=['cvegeo','year']).to_frame(index=False)
    grid=grid.merge(annual,on=['cvegeo','year'],how='left',validate='one_to_one')
    grid[values]=grid[values].fillna(0.);grid['state']=grid.cvegeo.str[:2].astype(int)
    for crop in ['poppy','cannabis']:
        for version in ['ha','manual_ha','fumigation_ha','agency_sum_ha']:
            if version=='agency_sum_ha':grid.loc[grid.year.lt(2006),crop+'_'+version]=np.nan
        grid[crop+'_any']=grid[crop+'_ha'].gt(0).astype(int)
    grid.to_csv(R/'crop_operations_grid_1990_2022.csv.gz',index=False)
    profiles=grid.groupby('cvegeo').state.first().to_frame()
    pre=grid[grid.year.le(2000)]
    for crop in ['poppy','cannabis']:
        g=pre.groupby('cvegeo');profiles['history_'+crop]=g[crop+'_any'].max()
        profiles['history_'+crop+'_years']=g[crop+'_any'].sum()
        profiles['history_'+crop+'_ha']=g[crop+'_ha'].sum()
        profiles['first_'+crop]=grid[grid[crop+'_any'].eq(1)].groupby('cvegeo').year.min().reindex(profiles.index).fillna(9999)
        profiles['first_'+crop+'_1ha']=grid[grid[crop+'_ha'].ge(1)].groupby('cvegeo').year.min().reindex(profiles.index).fillna(9999)
    profiles.to_csv(R/'historical_crop_profiles.csv')
    old=pd.read_csv(A/'curiosity_causal_20261127/fuentes/mx_panel.tab',sep='\t',low_memory=False)
    old=old[old.inegi.between(1001,32999)].copy();old['cvegeo']=old.inegi.astype(int).astype(str).str.zfill(5)
    assert not old.duplicated(['cvegeo','year']).any()
    cal=grid.merge(old[['cvegeo','year','amapola_kghec','mariguana_kghec']],on=['cvegeo','year'],how='inner',validate='one_to_one')
    stats=[]
    for year,q in cal.groupby('year'):
        for crop,col in [('poppy','amapola_kghec'),('cannabis','mariguana_kghec')]:
            x=q[crop+'_ha'];y=q[col]
            stats.append(dict(year=year,crop=crop,n=len(q),source_total=float(x.sum()),old_total=float(y.sum()),
                correlation=float(x.corr(y)),log_correlation=float(np.log1p(x).corr(np.log1p(y))),
                source_positive=int(x.gt(0).sum()),old_positive=int(y.gt(0).sum()),
                exact_fraction=float(np.isclose(x,y,atol=.001).mean())))
    pd.DataFrame(stats).to_csv(R/'esberg_measure_calibration.csv',index=False)
    national_location=[]
    for crop in ['poppy','cannabis']:
        for year,q in raw.groupby('year'):
            total=q[crop+'_ha'].sum();loc=q.loc[valid.loc[q.index],crop+'_ha'].sum()
            national_location.append(dict(year=year,crop=crop,reported_ha=float(total),located_ha=float(loc),located_share=float(loc/total) if total else 1.))
    pd.DataFrame(national_location).to_csv(R/'national_location_completeness.csv',index=False)
    audit=dict(raw_rows=len(raw),located_rows=int(valid.sum()),valid_geographic_duplicates=0,
        unknown_municipality_rows=int((~valid).sum()),exact_recoverable_rows=len(recover),
        no_month_rows=int(raw.month.isna().sum()),no_month_rows_all_without_municipality=bool(raw.loc[raw.month.isna(),'cvegeo'].isna().all()),
        definition='Crop hectares are SEDENA manual plus fumigation destruction. SEMAR m2 are converted by /10000 only for secondary 2006+ sums; other agencies report plot counts, never converted to hectares.',
        zero_rule='No located action recorded in the released national registry. Never interpreted as absence of cultivation. Unlocated records are retained in national/state coverage audits, not assigned to municipalities.',
        agency_cautions=['National reply extends through December 2022. GN is not updated for 2022; primary outcomes use SEDENA consistently.',
            'Agency-summed destruction may duplicate interventions or repeatedly count physical plots/crop cycles; it is not a unique land footprint.',
            'The source cleaning log contains documented recodings and geographic ambiguities; exact codes are primary and name recoveries are retained separately.'],
        history='Recorded crop destruction during 1990–2000, fixed before the forest observation period. First detection is first registry record, not planting onset.',
        histogram=profiles[['history_poppy','history_cannabis']].sum().to_dict())
    (R/'drug_measure_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    print('DRUG MEASURES PREPARED',json.dumps(audit,ensure_ascii=True),flush=True)
    print('2020 CALIBRATION',pd.DataFrame(stats).query('year==2020').to_string(index=False),flush=True)
if __name__=='__main__':run()
