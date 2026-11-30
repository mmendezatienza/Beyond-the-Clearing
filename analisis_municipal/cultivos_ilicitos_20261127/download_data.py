from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests,json,hashlib,zipfile
R=Path(__file__).resolve().parent;F=R/'fuentes'
jobs=[('antidrog_1990-2022_062023.csv','https://www.mucd.org.mx/wp-content/uploads/2023/06/antidrog_1990-2022_062023.csv'),
 ('Base_de_datos_MUCD.zip','https://www.mucd.org.mx/wp-content/uploads/2023/06/Base_de_datos_MUCD.zip'),
 ('mucd_metodologia.html','https://datosabiertosdrogas.mucd.org.mx/QueEs'),
 ('unodc_2022_2024.pdf','https://www.unodc.org/lpomex/uploads/documents/Publicaciones/Drogas/MEXICO_Monitoreo_de_plantios_de_amapola_2022-2023_y_2023-2024.pdf')]
def get(job):
    name,url=job
    try:
        r=requests.get(url,timeout=(10,45));row=dict(file=name,url=url,status=r.status_code,bytes=len(r.content),type=r.headers.get('content-type'))
        if r.ok:
            (F/name).write_bytes(r.content);row['sha256']=hashlib.sha256(r.content).hexdigest()
            if name.endswith('.zip'):
                with zipfile.ZipFile(F/name) as z:row['contents']=[dict(name=x.filename,size=x.file_size) for x in z.infolist()]
        return row
    except Exception as e:return dict(file=name,url=url,error=str(e))
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(get,jobs))
    (R/'download_audit.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    for row in rows:print(json.dumps(row,ensure_ascii=True)[:12000])
