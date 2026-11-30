from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from zipfile import ZipFile
import requests,json,hashlib
R=Path(__file__).resolve().parent;F=R/'fuentes'
jobs=[('Respuestas_autoridades.zip','https://www.mucd.org.mx/wp-content/uploads/2023/06/Respuestas_autoridades.zip'),
      ('tamariz2023_fulltext.xml','https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9938696/fullTextXML')]
def get(job):
    name,url=job
    try:
        r=requests.get(url,timeout=40);row=dict(name=name,url=url,status=r.status_code,bytes=len(r.content))
        if r.ok:
            (F/name).write_bytes(r.content);row['sha256']=hashlib.sha256(r.content).hexdigest()
            if name.endswith('.zip'):
                with ZipFile(F/name) as z:
                    row['contents']=[dict(name=i.filename,size=i.file_size) for i in z.infolist()]
                    # Extract public reply documents for coverage metadata only.
                    for i in z.infolist():
                        if i.filename.lower().endswith('.pdf') and i.file_size<5_000_000:
                            (F/('reply_'+Path(i.filename).name)).write_bytes(z.read(i))
        return row
    except Exception as e:return dict(name=name,error=repr(e))
with ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(get,jobs))
(R/'additional_source_audit.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
for row in rows:print(json.dumps(row,ensure_ascii=True)[:12000])
