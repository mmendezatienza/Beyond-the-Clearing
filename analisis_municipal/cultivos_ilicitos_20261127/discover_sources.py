from pathlib import Path
import requests,re,json
from urllib.parse import urljoin
R=Path(__file__).resolve().parent;F=R/'fuentes';F.mkdir(exist_ok=True)
url='https://datosabiertosdrogas.mucd.org.mx/descarga'
r=requests.get(url,timeout=30);(F/'mucd_descarga.html').write_text(r.text,encoding='utf-8')
links=re.findall(r'''(?:src|href)=["']([^"']+)''',r.text)
print('STATUS',r.status_code,'BYTES',len(r.content))
print('LINKS',json.dumps(links[-55:]))
for link in links:
    if '.js' in link and not any(x in link for x in ['googletag','jquery','bootstrap','fontawesome']):
        u=urljoin(url,link)
        z=requests.get(u,timeout=30)
        if z.ok:
            name=u.split('/')[-1].split('?')[0];(F/name).write_text(z.text,encoding='utf-8')
            print('SCRIPT',name,len(z.content))
print('INLINE CANDIDATES', '\n'.join(x[:450] for x in r.text.splitlines() if any(t in x.lower() for t in ['csv','zip','api/','descarg','json'])))
