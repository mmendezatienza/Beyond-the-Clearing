"""National crop hectares in the original FOI workbook versus released MUCD data."""
from pathlib import Path
from collections import defaultdict
import json,math,csv
from openpyxl import load_workbook
R=Path(__file__).resolve().parent
w=load_workbook(R/'fuentes/sedena_original_2023.xlsx',read_only=True,data_only=True)
totals=defaultdict(float);counts=defaultdict(int);unparsed=[]
for crop,sheet in [('poppy','HAS. AMAPOLA'),('cannabis','HAS. MARIGUANA')]:
    for row_number,row in enumerate(w[sheet].values,1):
        if row_number<=6:continue
        y=row[0]
        values=[row[j] for j in [5,7]]
        if isinstance(y,(int,float)) and 1990<=y<=2022 and y==int(y):
            for v in values:
                if v is None:continue
                try:totals[(crop,int(y))]+=float(v)
                except (ValueError,TypeError):unparsed.append(dict(crop=crop,row=row_number,year=y,value=str(v)))
            counts[(crop,int(y))]+=1
        elif any(isinstance(v,(int,float)) and v!=0 for v in values):
            unparsed.append(dict(crop=crop,row=row_number,year=str(y),values=values))
mu=defaultdict(float)
with (R/'fuentes/antidrog_1990-2022_062023.csv').open(encoding='cp1252',newline='') as file:
    for row in csv.DictReader(file):
        y=int(row['año'])
        for crop,tag in [('poppy','Ama'),('cannabis','Mar')]:
            mu[(crop,y)]+=sum(float(row['Hec'+tag+'_'+method+'_SEDENA'] or 0) for method in ['man','fum'])
rows=[dict(crop=c,year=y,raw_sedena_ha=totals[(c,y)],mucd_ha=mu[(c,y)],difference=mu[(c,y)]-totals[(c,y)],raw_records=counts[(c,y)]) for c in ['poppy','cannabis'] for y in range(1990,2023)]
with (R/'sedena_raw_total_comparison.csv').open('w',newline='',encoding='utf-8') as file:
    writer=csv.DictWriter(file,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
(R/'sedena_raw_unparsed.json').write_text(json.dumps(unparsed,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
print('RAW ORIGINAL TOTALS AUDIT',len(rows),'unparsed',len(unparsed),'max absolute difference',max(abs(x['difference']) for x in rows),flush=True)
