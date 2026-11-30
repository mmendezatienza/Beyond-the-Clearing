from pathlib import Path
import subprocess,sys,shutil,gzip,hashlib
root=Path(__file__).resolve().parents[1];w=root/'working_paper'
geo=root/'analisis_municipal/segunda_fase/municipios_2025.gpkg'
if not geo.exists():
    with gzip.open(str(geo)+'.gz','rb') as src,geo.open('wb') as dst:shutil.copyfileobj(src,dst)
assert hashlib.sha256(geo.read_bytes()).hexdigest()=='0eee79e2404190e8639fcceb9d1b7fca0d085e71c18bbfe0cd828ad9d3df8736','Municipal geometry checksum mismatch'
for name in ['redesign_figure1.py','final_figures.py','build_regional_figure.py']:
    subprocess.run([sys.executable,str(w/name)],cwd=root,check=True)
for ext in ['png','pdf','svg']:
    shutil.copy2(w/'figures'/('figure3_recording_support.'+ext),w/'figures'/('figure4_recording_support.'+ext))
print('Current Figures 1–4 regenerated from saved inputs.')
