from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from threading import local
import time,json,sys
import requests,pandas as pd
R=Path(__file__).resolve().parent;A=R.parent;S=A/'segunda_fase';C=R/'fuentes/mapbiomas_transitions';C.mkdir(exist_ok=True)
BASE='https://prd.plataforma.mapbiomas.org/api/v1/mexico/'
CLASSES=[88,89,3,5,66,45,11,15,36,19,9,21,24,25,33,34,27];FOREST={88,89,3,5};LOCAL=local()
def get(t,year):
    code=t['geocode'].zfill(5);a=year-1;b=year;path=C/f'{code}_{a}_{b}.json'
    old=S/'fuentes/mapbiomas_transiciones'/path.name
    if path.exists():j=json.loads(path.read_text(encoding='utf-8'))
    elif old.exists():j=json.loads(old.read_text(encoding='utf-8'))
    else:
        params=[('subthemeKey','coverage_lclu_transitions'),('legendKey','default'),('territoryId',t['id']),('year',a),('year',b)]
        params += [('fromPixelValue',c) for c in CLASSES]+[('toPixelValue',c) for c in CLASSES]
        for retry in range(3):
            try:
                if not hasattr(LOCAL,'s'):LOCAL.s=requests.Session()
                response=LOCAL.s.get(BASE+'statistics/transitions/area',params=params,headers={'tenant-id':'mapbiomas'},timeout=(10,35))
                response.raise_for_status();j=response.json()
                assert j['unit']=='ha' and len(j['statistic'])==1 and j['statistic'][0]['year']==[a,b]
                tmp=path.with_suffix('.part');tmp.write_text(response.text,encoding='utf-8');tmp.replace(path);break
            except Exception:
                if retry==2:raise
                time.sleep(1+retry)
    area=j['territoryAreaHa'];fallback=False
    if area is None:
        cov=json.loads((S/'fuentes/mapbiomas_coverage'/f'{code}.json').read_text(encoding='utf-8'));area=cov['territoryAreaHa'];fallback=True
    assert area and area>0
    entries=j['statistic'][0]['items'];assert abs(sum(x['value'] for x in entries)-j['statistic'][0]['total'])<1
    out=dict(cvegeo=code,year=year,start=a,territory_area_ha=area,area_from_coverage=fallback)
    for name,dest in [('annual',19),('perennial',36),('pasture',15),('urban',24)]:
        hectares=sum(x['value'] for x in entries if x['fromPixelValue'] in FOREST and x['toPixelValue']==dest)
        out['mb_'+name+'_ha']=hectares;out['mb_'+name]=100*hectares/area
    return out
def run():
    crops=pd.read_csv(R/'crop_operations_grid_1990_2022.csv.gz',dtype={'cvegeo':str})
    ids=set(crops[crops.year.between(2011,2022)&(crops.poppy_ha.gt(0)|crops.cannabis_ha.gt(0))].cvegeo)
    official=R/'sedena_independent_grid.csv.gz'
    if official.exists():
        raw=pd.read_csv(official,dtype={'cvegeo':str})
        rawids=set(raw[raw.year.between(2011,2022)&(raw.raw_poppy_ha.gt(0)|raw.raw_cannabis_ha.gt(0))].cvegeo)
        ids=(rawids-ids) if '--topup' in sys.argv else (ids|rawids)
    catalog=json.loads((S/'fuentes/mapbiomas_municipios.json').read_text(encoding='utf-8'))
    territories=[t for t in catalog if t['geocode'].zfill(5) in ids]
    if '--probe' in sys.argv:
        start=time.monotonic();print(get(territories[0],2010));print('PROBE SECONDS',time.monotonic()-start);return
    tasks=[(t,year) for t in territories for year in range(2010,2023)];rows=[];fails=[];start=time.monotonic()
    suffix='_topup' if '--topup' in sys.argv else ''
    with ThreadPoolExecutor(max_workers=3 if suffix else 6) as pool:
        futures={pool.submit(get,*task):task for task in tasks}
        for i,f in enumerate(as_completed(futures),1):
            try:rows.append(f.result())
            except Exception as e:
                t,year=futures[f];fails.append(dict(cvegeo=t['geocode'],year=year,error=repr(e)))
            if i%300==0 or i==len(tasks):
                pd.DataFrame(rows).to_csv(R/('crop_land_transitions_partial'+suffix+'.csv.gz'),index=False)
                print('MAPBIOMAS',i,'/',len(tasks),'seconds',round(time.monotonic()-start),'failures',len(fails),flush=True)
    (R/('crop_transition_download_failures'+suffix+'.json')).write_text(json.dumps(fails,indent=2),encoding='utf-8')
    d=pd.DataFrame(rows).sort_values(['cvegeo','year']);assert not d.duplicated(['cvegeo','year']).any()
    d.to_csv(R/('crop_land_transitions_topup.csv.gz' if suffix else 'crop_land_transitions_2010_2022.csv.gz'),index=False)
    (R/('crop_transition_audit'+suffix+'.json')).write_text(json.dumps(dict(expected_municipalities=len(territories),expected_rows=len(tasks),observed_rows=len(d),failures=len(fails),
        retrieval='Crop-positive-outcome support needed for municipality-FE PPML, not a population incidence sample',
        definition='Explicit mapped forest-to-annual/perennial/pasture/urban transitions; masks are not interpreted as complete forest-loss/gain matrices and crop identity is unobserved.'),indent=2),encoding='utf-8')
    print('CROP LAND TRANSITIONS COMPLETE',len(d),flush=True)
if __name__=='__main__':run()
