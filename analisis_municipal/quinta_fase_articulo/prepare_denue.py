"""Pre-period economic context from the public January 2016 DENUE directory."""
from pathlib import Path
from zipfile import ZipFile
import json
import pandas as pd
import numpy as np
import geopandas as gpd

R=Path(__file__).resolve().parent;A=R.parent
path=R/'fuentes/denue_manufacturing_2016_01.zip'
with ZipFile(path) as z:
    name=next(n for n in z.namelist() if '/conjunto_de_datos/' in n and n.endswith('.csv'))
    with z.open(name) as f:
        d=pd.read_csv(f,encoding='utf-8-sig',dtype=str,
            usecols=['id','codigo_act','nombre_act','per_ocu','cve_ent','cve_mun','latitud','longitud','fecha_alta'])
    for name in z.namelist():
        if '/metadatos/' in name and name.endswith('.txt'):
            (R/'fuentes/denue2016_metadata.txt').write_bytes(z.read(name))
d['historical_code']=d.cve_ent.str.zfill(2)+d.cve_mun.str.zfill(3)
d['lon']=pd.to_numeric(d.longitud,errors='coerce');d['lat']=pd.to_numeric(d.latitud,errors='coerce')
d['mills']=d.codigo_act.str.startswith('3211').astype(int)
d['wood_other']=(d.codigo_act.str.startswith('321')&~d.codigo_act.str.startswith('3211')).astype(int)
d['other_manufacturing']=(~d.codigo_act.str.startswith('321')).astype(int)
dates=pd.to_datetime(d.fecha_alta,errors='coerce')
assert not dates.dropna().dt.year.gt(2016).any(),'Archived directory contains post-period records'
g=gpd.read_file(A/'segunda_fase/municipios_2025.gpkg')[['cvegeo','geometry']]
g.cvegeo=g.cvegeo.astype(str).str.zfill(5)
valid=d.lon.between(-119,-86)&d.lat.between(14,34)
points=gpd.GeoDataFrame(d[valid].copy(),geometry=gpd.points_from_xy(d.loc[valid,'lon'],d.loc[valid,'lat']),crs=4326)
joined=gpd.sjoin(points,g.to_crs(4326),how='left',predicate='within')
joined['matches_historical']=joined.cvegeo.eq(joined.historical_code)
ambiguous=int(joined.index.duplicated().sum())
joined=joined.sort_values(['matches_historical','cvegeo'],ascending=[False,True]).loc[lambda x:~x.index.duplicated(keep='first')]
d['cvegeo']=joined.cvegeo.reindex(d.index)
unmapped=d.cvegeo.isna()
fallback=unmapped&d.historical_code.isin(set(g.cvegeo))
d.loc[fallback,'cvegeo']=d.loc[fallback,'historical_code']
group=d.dropna(subset=['cvegeo']).groupby('cvegeo').agg(
    mills2016=('mills','sum'),wood_other2016=('wood_other','sum'),
    other_manufacturing2016=('other_manufacturing','sum'),manufacturing2016=('id','size'))
municipal=pd.DataFrame({'cvegeo':g.cvegeo}).merge(group,on='cvegeo',how='left',validate='one_to_one').fillna(0)
municipal['mill_present2016']=municipal.mills2016.gt(0).astype(int)
for x in ['mills2016','wood_other2016','other_manufacturing2016']:
    municipal['log_'+x]=np.log1p(municipal[x])
municipal.to_csv(R/'denue2016_municipal.csv',index=False)
d[d.mills.eq(1)][['id','codigo_act','per_ocu','cvegeo','lon','lat','fecha_alta']].to_csv(R/'denue2016_mill_points.csv.gz',index=False)
audit=dict(source_edition='January 2016',records=len(d),
    directory_date_max=str(dates.max()),sawmill_records=int(d.mills.sum()),
    manufacturing_geographic_fallback=int(fallback.sum()),
    sawmill_geographic_fallback=int((fallback&d.mills.eq(1)).sum()),
    unmapped_manufacturing=int(d.cvegeo.isna().sum()),
    unmapped_sawmills=int((d.cvegeo.isna()&d.mills.eq(1)).sum()),
    ambiguous_point_matches=ambiguous,
    municipalities_with_mills=int(municipal.mill_present2016.sum()),
    classes=d[d.mills.eq(1)].groupby(['codigo_act','nombre_act']).size().reset_index(name='establishments').to_dict('records'),
    definition='SCIAN 2013 group 3211: sawmilling and wood preservation. Municipal assignment uses fixed 2025 polygons; historical code is fallback when point assignment fails. Directory absence does not establish absence of informal or mobile operations.')
(R/'denue2016_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(audit,ensure_ascii=False,indent=2))
