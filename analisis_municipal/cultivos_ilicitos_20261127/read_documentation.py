from pathlib import Path
import pandas as pd,json
from pypdf import PdfReader
R=Path(__file__).resolve().parent;F=R/'fuentes'
for path in F.glob('*.pdf'):
    r=PdfReader(path);pages=[p.extract_text() or '' for p in r.pages]
    (F/(path.stem+'.txt')).write_text('\n\n'.join('PAGE '+str(i+1)+'\n'+t for i,t in enumerate(pages)),encoding='utf-8')
    print('PDF',path.name,'PAGES',len(pages))
for path in F.glob('mucd_*.xlsx'):
    sheets=pd.read_excel(path,sheet_name=None,header=None)
    for name,d in sheets.items():
        print('CATALOG',name,d.shape)
        (F/'mucd_variable_catalog.txt').write_text('\n\n'.join(n+'\n'+z.to_string(index=False,header=False) for n,z in sheets.items()),encoding='utf-8')
        print(d.to_string(index=False,header=False))
