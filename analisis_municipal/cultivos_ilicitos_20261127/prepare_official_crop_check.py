"""Independently geocode the official SEDENA reply, without fuzzy assignments.

The released curated CSV and original FOI workbook differ in some national
hectare totals. Keep both series, do not overwrite either version or choose a
version on the basis of the resulting association.
"""
from common import *
from prepare_drugs import norm
import re

def run():
    raw=pd.read_csv(R/'sedena_raw_crop_records.csv.gz');mu=pd.read_csv(R/'mucd_raw_normalized.csv.gz')
    geo=pd.read_csv(A/'segunda_fase/auditoria_geografia.csv',dtype={'cvegeo':str});geo['state']=geo.cvegeo.str[:2].astype(int)
    states={norm(r.entidad):int(r.clave_ent) for r in mu[mu.clave_ent.notna()].itertuples()}
    states.update(MICHOACAN=16,VERACRUZ=30,COAHUILA=5,ESTADODEMEXICO=15,DISTRITOFEDERAL=9,DF=9)
    candidates={}
    for r in geo.itertuples():candidates.setdefault((r.state,norm(r.nomgeo)),set()).add(r.cvegeo)
    for r in mu[mu.cvemunicipio.between(1001,32999)&mu.cvemunicipio.mod(1000).between(1,998)].itertuples():
        candidates.setdefault((int(r.clave_ent),norm(r.municipio)),set()).add(str(int(r.cvemunicipio)).zfill(5))
    lookup={k:next(iter(v)) for k,v in candidates.items() if len(v)==1}
    text=(R/'fuentes/mucd_20320611_Registro de limpieza de datos.txt').read_text(encoding='utf-8')
    pattern=r'replace\s+municipio\s*=\s*"([^"]+)"\s*(?:///\s*)?if\s+municipio\s*==\s*"([^"]+)"\s*&\s*(?:clave_ent\s*==\s*(\d+)|entidad\s*==\s*"([^"]+)")'
    aliases={}
    for new,old,number,name in re.findall(pattern,text):
        if norm(old).startswith(('NOESPECIFIC','SINESPECIFIC')):continue
        state=int(number) if number else states.get(norm(name))
        target=lookup.get((state,norm(new)))
        if state and target:aliases.setdefault((state,norm(old)),set()).add(target)
    aliases={k:next(iter(v)) for k,v in aliases.items() if len(v)==1}
    rec=[]
    for r in raw.itertuples():
        state=states.get(r.state_name);name=r.mun_name;method='unresolved';code=None
        if state and (state,name) in lookup:code=lookup[(state,name)];method='unique_exact_name'
        elif state and (state,name) in aliases:code=aliases[(state,name)];method='documented_source_alias'
        elif state and name.startswith('GRAL') and (state,'GENERAL'+name[4:]) in lookup:
            code=lookup[(state,'GENERAL'+name[4:])];method='general_abbreviation'
        elif name in states and (states[name],r.state_name) in lookup:
            state=states[name];code=lookup[(state,r.state_name)];method='exact_state_municipality_swap'
        rec.append(dict(cvegeo=code,state=state,method=method))
    raw=pd.concat([raw,pd.DataFrame(rec)],axis=1);raw['ha']=raw.fum+raw.manual
    assert raw.loc[raw.mun_name.str.startswith(('NOESPECIFIC','SINESPECIFIC')),'cvegeo'].isna().all()
    raw.to_csv(R/'sedena_independent_geocoding.csv.gz',index=False)
    unresolved=raw[raw.cvegeo.isna()].groupby(['crop','state_name','mun_name'],dropna=False).agg(ha=('ha','sum'),rows=('ha','size')).sort_values('ha',ascending=False)
    unresolved.to_csv(R/'sedena_unresolved_names.csv')
    coverage=[]
    for (crop,year),z in raw.groupby(['crop','year']):
        total=z.ha.sum();located=z.loc[z.cvegeo.notna(),'ha'].sum()
        coverage.append(dict(crop=crop,year=year,total=total,located=located,located_share=located/total if total else 1.))
    pd.DataFrame(coverage).to_csv(R/'sedena_independent_coverage.csv',index=False)
    z=raw[raw.cvegeo.notna()].groupby(['cvegeo','year','crop']).ha.sum().unstack('crop',fill_value=0).reset_index()
    grid=pd.MultiIndex.from_product([sorted(geo.cvegeo.unique()),range(1990,2023)],names=['cvegeo','year']).to_frame(index=False)
    grid=grid.merge(z,on=['cvegeo','year'],how='left',validate='one_to_one');grid[['poppy','cannabis']]=grid[['poppy','cannabis']].fillna(0)
    grid=grid.rename(columns={'poppy':'raw_poppy_ha','cannabis':'raw_cannabis_ha'})
    grid.to_csv(R/'sedena_independent_grid.csv.gz',index=False)
    audit=dict(document='ANEXO FOLIO 330026423000179.xlsx',matching='Unique exact municipality/state names; unique documented source aliases; General abbreviation; exact state-municipality swaps. No fuzzy geography.',
        parsed_source_aliases=len(aliases),records=len(raw),located_records=int(raw.cvegeo.notna().sum()),
        unresolved_ha=float(raw.loc[raw.cvegeo.isna(),'ha'].sum()),amounts='All original fumigation+manual hectares summed; no scaling to the curated CSV.',
        reason='Original national totals differ from curated CSV. This measurement followup was initiated from source reconciliation, before viewing its model estimates.')
    dump(audit,'sedena_independent_audit.json');print(json.dumps(audit),flush=True)
    print('LARGEST UNRESOLVED\n',unresolved.head(20).to_string(),flush=True)
    print('2011+ MIN LOCATION\n',pd.DataFrame(coverage).query('year>=2011').groupby('crop').located_share.min().to_string(),flush=True)
if __name__=='__main__':run()
