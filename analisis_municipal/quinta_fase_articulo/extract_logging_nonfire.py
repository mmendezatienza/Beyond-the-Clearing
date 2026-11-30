"""Pixel-level intersection of logging settings, Hansen loss, and annual fire loss."""
from pathlib import Path
import sys,tempfile,json
sys.path.insert(0,str(Path(tempfile.gettempdir())/'forest-violence-geo'))
from contextlib import ExitStack
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.features import rasterize
from rasterio.windows import Window,bounds,transform
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from pyproj import Geod
from shapely.geometry import box

R=Path(__file__).resolve().parent;A=R.parent;S=A/'segunda_fase';T=A/'tercera_fase_publica'
C=R/'fuentes/logging_nonfire_tiles';C.mkdir(exist_ok=True)
g=gpd.read_file(S/'municipios_2025.gpkg').sort_values('zone_id').reset_index(drop=True)
assert (g.zone_id.to_numpy()==np.arange(1,len(g)+1)).all()
n=len(g)+1;geod=Geod(ellps='WGS84');parts=[]
fire_paths=[S/'fuentes/incendios'/f'{region}_fire_forest_loss_2001-25_annual.tif' for region in ['NAM','LAM']]
assert all(p.exists() for p in fire_paths)
with rasterio.Env(GDAL_CACHEMAX=256*1024*1024):
    for lp in sorted((S/'fuentes/hansen_native').glob('*lossyear*.tif')):
        tile='_'.join(lp.stem.split('_')[-2:]);out=C/(tile+'.csv.gz')
        if out.exists():parts.append(pd.read_csv(out,dtype={'cvegeo':str}));continue
        total=np.zeros((n,26,5),float)
        mismatch=0;processed=0
        with ExitStack() as stack:
            ly=stack.enter_context(rasterio.open(lp))
            tc=stack.enter_context(rasterio.open(lp.with_name(lp.name.replace('lossyear','treecover2000'))))
            dm=stack.enter_context(rasterio.open(lp.with_name(lp.name.replace('lossyear','datamask'))))
            driver_source=stack.enter_context(rasterio.open(T/'fuentes/wri_drivers_mexico_v1_3.tif'))
            driver=stack.enter_context(WarpedVRT(driver_source,crs=ly.crs,transform=ly.transform,
                width=ly.width,height=ly.height,resampling=Resampling.nearest,src_nodata=255,nodata=255))
            fire=[]
            for path in fire_paths:
                source=stack.enter_context(rasterio.open(path))
                fire.append(stack.enter_context(WarpedVRT(source,crs=ly.crs,transform=ly.transform,
                    width=ly.width,height=ly.height,resampling=Resampling.nearest,src_nodata=0,nodata=0)))
            tr=ly.transform;lats=tr.f+np.arange(ly.height)*tr.e
            area=np.array([abs(geod.polygon_area_perimeter([0,tr.a,tr.a,0],
                 [lat,lat,lat+tr.e,lat+tr.e])[0])/1e4 for lat in lats])
            for r0 in range(0,ly.height,1024):
                for c0 in range(0,ly.width,1024):
                    win=Window(c0,r0,min(1024,ly.width-c0),min(1024,ly.height-r0))
                    hits=g.sindex.query(box(*bounds(win,tr)),predicate='intersects')
                    if not len(hits):continue
                    yr=ly.read(1,window=win)
                    if not ((yr>0)&(yr<=25)).any():continue
                    shape=yr.shape
                    zone=rasterize([(g.geometry.iloc[i],int(g.zone_id.iloc[i])) for i in hits],
                        out_shape=shape,transform=transform(win,tr),fill=0,dtype='uint16')
                    tree=tc.read(1,window=win);land=dm.read(1,window=win)
                    keep=(zone>0)&(land==1)&(tree>=30)&(tree<=100)&(yr>0)&(yr<=25)
                    if not keep.any():continue
                    cls=driver.read(1,window=win)
                    f1,f2=[v.read(1,window=win) for v in fire]
                    overlap=(f1>0)&(f2>0)
                    assert np.array_equal(f1[overlap],f2[overlap])
                    fy=np.maximum(f1,f2);burn=(fy>=1)&(fy<=25)
                    mismatch+=int(np.sum(keep&burn&(fy!=yr)))
                    masks=[keep,keep&(cls==4),keep&(cls==4)&~burn,
                           keep&(cls==4)&burn,keep&burn]
                    weights=np.broadcast_to(area[r0:r0+shape[0],None],shape)
                    for k,mask in enumerate(masks):
                        key=zone[mask].astype(np.int64)*26+yr[mask]
                        total[:,:,k]+=np.bincount(key,weights=weights[mask],minlength=n*26).reshape(n,26)
                    processed+=1
                if r0%8192==0:print('LOGGING/FIRE',tile,'row',r0,'of',ly.height,'blocks',processed,flush=True)
        rows=[]
        for i in range(1,n):
            if total[i].sum()==0:continue
            for year in range(1,26):
                row=dict(cvegeo=g.cvegeo.iloc[i-1],year=year+2000)
                row.update({name:total[i,year,k] for k,name in enumerate([
                    'loss_pixel_ha','logging_total_ha','logging_nonfire_ha','logging_fire_ha','fire_pixel_ha'])})
                rows.append(row)
        part=pd.DataFrame(rows);part.to_csv(out,index=False);parts.append(part)
        (C/(tile+'_audit.json')).write_text(json.dumps(dict(tile=tile,
            fire_year_mismatch_pixels=mismatch,processed_blocks=processed),indent=2),encoding='utf-8')
        print('TILE COMPLETE',tile,'fire-year mismatches',mismatch,flush=True)

values=pd.concat(parts,ignore_index=True).groupby(['cvegeo','year'],as_index=False).sum()
reference=pd.read_csv(S/'hansen_incendio_y_otras_perdidas_2001_2025.csv.gz',dtype={'cvegeo':str})
driver_reference=pd.read_csv(T/'perdida_anual_por_motor_dominante.csv.gz',dtype={'cvegeo':str})
d=reference[['cvegeo','year','land_area_ha','loss_tc30_ha','fire_tc30_ha','nonfire_tc30_ha']].merge(
    values,on=['cvegeo','year'],how='left',validate='one_to_one')
cols=['loss_pixel_ha','logging_total_ha','logging_nonfire_ha','logging_fire_ha','fire_pixel_ha']
d[cols]=d[cols].fillna(0);d.loc[d.loss_tc30_ha.isna(),cols]=np.nan
d=d.merge(driver_reference[['cvegeo','year','driver4_ha']],on=['cvegeo','year'],validate='one_to_one')
errors=dict(loss_max_error_ha=float((d.loss_pixel_ha-d.loss_tc30_ha).abs().max()),
    logging_max_error_ha=float((d.logging_total_ha-d.driver4_ha).abs().max()),
    fire_max_error_ha=float((d.fire_pixel_ha-d.fire_tc30_ha).abs().max()))
assert errors['loss_max_error_ha']<1e-5 and errors['logging_max_error_ha']<1e-5,errors
assert errors['fire_max_error_ha']<.1,errors
d['other_nonfire_ha']=d.nonfire_tc30_ha-d.logging_nonfire_ha
assert d.other_nonfire_ha.dropna().min()>-.1
d['other_nonfire_ha']=d.other_nonfire_ha.clip(lower=0)
d.to_csv(R/'logging_nonfire_2001_2025.csv.gz',index=False)
audit=dict(**errors,logging_loss_ha=float(d.logging_total_ha.sum()),
    logging_nonfire_ha=float(d.logging_nonfire_ha.sum()),logging_fire_ha=float(d.logging_fire_ha.sum()),
    description='Gross tree-cover loss in retrospective logging-setting cells, baseline canopy >=30%, fixed municipal geography; non-fire excludes the existing annual GLAD fire footprint.')
(R/'logging_nonfire_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
print('LOGGING NON-FIRE EXTRACTION COMPLETE',audit,flush=True)
