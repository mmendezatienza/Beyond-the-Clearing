from pathlib import Path
import json,unicodedata,re
import pandas as pd
from openpyxl import load_workbook
R=Path(__file__).resolve().parent
def norm(v):return re.sub(r'[^A-Z0-9]','',unicodedata.normalize('NFKD',str(v).upper()).encode('ascii','ignore').decode())
w=load_workbook(R/'fuentes/sedena_original_2023.xlsx',read_only=True,data_only=True);rows=[]
for crop,sheet in [('poppy','HAS. AMAPOLA'),('cannabis','HAS. MARIGUANA')]:
    for i,row in enumerate(w[sheet].values,1):
        if i<=6:continue
        y=row[0]
        if isinstance(y,(int,float)) and 1990<=y<=2022:
            rows.append(dict(crop=crop,year=int(y),month=norm(row[1]),state_name=norm(row[2]),mun_name=norm(row[3]),fum=float(row[5] or 0),manual=float(row[7] or 0)))
d=pd.DataFrame(rows);d.to_csv(R/'sedena_raw_crop_records.csv.gz',index=False)
mu=pd.read_csv(R/'fuentes/antidrog_1990-2022_062023.csv',encoding='cp1252');mu['year']=mu['año'].astype(int)
mu['state_name']=mu.entidad.map(norm);mu['mun_name']=mu.municipio.map(norm)
months=['ENERO','FEBRERO','MARZO','ABRIL','MAYO','JUNIO','JULIO','AGOSTO','SEPTIEMBRE','OCTUBRE','NOVIEMBRE','DICIEMBRE'];lookup={i+1:s for i,s in enumerate(months)}
mu['month']=mu.mes.map(lookup);keys=['year','month','state_name','mun_name'];out=[]
for crop,tag in [('poppy','Ama'),('cannabis','Mar')]:
    g=d[d.crop.eq(crop)].groupby(keys).agg(fum_sum=('fum','sum'),fum_mean=('fum','mean'),manual_sum=('manual','sum'),manual_mean=('manual','mean'),records=('year','size')).reset_index()
    z=mu[keys+['Hec'+tag+'_fum_SEDENA','Hec'+tag+'_man_SEDENA']].rename(columns={'Hec'+tag+'_fum_SEDENA':'mucd_fum','Hec'+tag+'_man_SEDENA':'mucd_manual'})
    z=z.groupby(keys)[['mucd_fum','mucd_manual']].sum().reset_index();a=g.merge(z,on=keys)
    a['crop']=crop
    a['diff_sum']=a.mucd_fum+a.mucd_manual-a.fum_sum-a.manual_sum
    a['diff_mean']=a.mucd_fum+a.mucd_manual-a.fum_mean-a.manual_mean
    out.append(a)
    b=g.merge(z,on=keys,how='left',indicator=True)
    b=b[b._merge.eq('left_only')].copy();b['total']=b.fum_sum+b.manual_sum
    b[b.year.between(2011,2022)].sort_values('total',ascending=False).to_csv(R/('sedena_unmatched_'+crop+'.csv'),index=False)
    rawstate=g.groupby(['year','state_name'])[['fum_sum','manual_sum']].sum()
    mustate=z.groupby(['year','state_name'])[['mucd_fum','mucd_manual']].sum()
    rawstate.join(mustate,how='outer').to_csv(R/('sedena_state_comparison_'+crop+'.csv'))
all=pd.concat(out);all.to_csv(R/'sedena_aggregation_diagnostic.csv.gz',index=False)
for crop,a in all.groupby('crop'):
    print(crop,'matchedkeys',len(a),'sumexact',a.diff_sum.abs().lt(1e-4).mean(),'meanexact',a.diff_mean.abs().lt(1e-4).mean(),flush=True)
    print(a.reindex(a.diff_sum.abs().sort_values(ascending=False).index).head(8).to_string(index=False),flush=True)
