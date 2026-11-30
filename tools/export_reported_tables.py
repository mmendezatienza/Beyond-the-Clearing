from pathlib import Path
import csv,json,re
root=Path(__file__).resolve().parents[1];out=root/'reported_tables';out.mkdir(exist_ok=True)
a=json.loads((root/'working_paper/paper_assets_final.json').read_text(encoding='utf-8'))
tables=list(a['main_tables'].values())+[b['value'] for p in a['appendix_pages'] for b in p['blocks'] if b['kind']=='table']
for t in tables:
    name=re.match(r'Table ([A-Z]?\d+)',t['caption']).group(1)
    with (out/('Table_'+name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(t['headers']);w.writerows(t['rows'])
    (out/('Table_'+name+'_notes.txt')).write_text(t['caption']+'\n\n'+t['notes'],encoding='utf-8')
print('Exported',len(tables),'tables, preserving reported values and notes.')
