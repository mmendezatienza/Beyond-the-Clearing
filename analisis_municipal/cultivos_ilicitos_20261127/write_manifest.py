from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
paths=[p for p in R.iterdir() if p.is_file() and p.suffix in {'.py','.json','.csv','.gz','.txt'} and p.name!='artifact_manifest.json']
paths+=list((R/'figures').glob('*.png'))+list((R/'figures').glob('*.pdf'))
paths += [R/'fuentes'/n for n in ['antidrog_1990-2022_062023.csv','Respuestas_autoridades.zip','sedena_original_2023.xlsx','unodc_2022_2024.pdf','tamariz2023_fulltext.xml']]
out=[]
for p in sorted(set(paths)):
    out.append(dict(path=p.relative_to(R).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
manifest=dict(completed='2026-11-28',files=out,cache_note='Raw MapBiomas replies and native raster inputs remain in their source caches; processed input hashes are included. The manuscript baseline and final_validation record its separate hashes.')
(R/'artifact_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print('MANIFEST',len(out),'files',sum(r['bytes'] for r in out),'bytes')
