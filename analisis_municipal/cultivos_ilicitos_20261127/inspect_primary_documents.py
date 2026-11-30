from pathlib import Path
import json,zipfile,xml.etree.ElementTree as ET
from pypdf import PdfReader
from openpyxl import load_workbook
R=Path(__file__).resolve().parent;S=R/'fuentes'
member='Respuestas autoridades/330026423000179_SEDENA/ANEXO FOLIO 330026423000179.xlsx'
out=S/'sedena_original_2023.xlsx'
if not out.exists():
    with zipfile.ZipFile(S/'Respuestas_autoridades.zip') as z:out.write_bytes(z.read(member))
w=load_workbook(out,read_only=True,data_only=True)
metadata=[]
for s in w:
    rows=[]
    for i,row in enumerate(s.values):
        rows.append(list(row))
        if i>=9:break
    metadata.append(dict(sheet=s.title,rows=s.max_row,columns=s.max_column,first_rows=rows))
(R/'sedena_workbook_metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
reader=PdfReader(S/'reply_330026423000179.pdf')
(S/'sedena_reply.txt').write_text('\n'.join(p.extract_text() or '' for p in reader.pages),encoding='utf-8')
root=ET.parse(S/'tamariz2023_fulltext.xml').getroot();paras=[]
for e in root.findall('.//body//p'):
    text=''.join(e.itertext())
    if any(s in text.lower() for s in ['hectare','clearing','deforest','forest','reuse','abandon','price','small']):paras.append(text)
(S/'tamariz_mechanism_excerpts.txt').write_text('\n\n'.join(paras),encoding='utf-8')
for i,p in enumerate(PdfReader(S/'unodc_2022_2024.pdf').pages):
    text=p.extract_text() or ''
    if any(s in text for s in ['11,095','8,028','100 celdas','900 celdas','municipal']):
        with (S/'unodc_comparability_excerpts.txt').open('a',encoding='utf-8') as f:f.write(f'\nPDF PAGE {i+1}\n'+text+'\n')
print('PRIMARY DOCUMENT AUDIT',[(a['sheet'],a['rows'],a['columns']) for a in metadata])
