"""Run a selected part of the reported analysis using the supplied panels."""
from pathlib import Path
import argparse,subprocess,sys,gzip,shutil
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('part',choices=['main','spatial','cultivation','figures','all']);a=p.parse_args()
F='analisis_municipal/quinta_fase_articulo/';C='analisis_municipal/curiosity_causal_20261127/';K='analisis_municipal/cultivos_ilicitos_20261127/'
if a.part in ['main','figures','all']:
    geo=R/'analisis_municipal/segunda_fase/municipios_2025.gpkg'
    if not geo.exists():
        with gzip.open(str(geo)+'.gz','rb') as src,geo.open('wb') as dst:shutil.copyfileobj(src,dst)
jobs={
 'main':[[F+'temporal.py'],[F+'aligned_main.py'],[F+'aligned_main.py','--context'],[F+'aligned_checks.py'],[F+'aligned_checks.py','--recording'],[F+'aligned_checks.py','--influence'],[F+'shape_contrasts.py'],[F+'reverse_logging.py']],
 'spatial':[[C+'paired_comparisons.py'],[C+'flexible_observational.py']],
 'cultivation':[[K+'official_crop_models.py'],[K+'crop_transition_models.py']],
 'figures':[['working_paper/redesign_figure1.py'],['working_paper/final_figures.py'],['working_paper/build_regional_figure.py']]}
for part in (list(jobs) if a.part=='all' else [a.part]):
    for script,*args in jobs[part]:subprocess.run([sys.executable,str(R/script),*args],cwd=R,check=True)
    if part=='figures':
        for i,stem in enumerate(['figure1_maps','figure2_regional_history','figure3_regional_comparisons','figure3_recording_support'],1):shutil.copy2(R/'working_paper/figures'/(stem+'.pdf'),R/'figures'/('Figure_'+str(i)+'.pdf'))
