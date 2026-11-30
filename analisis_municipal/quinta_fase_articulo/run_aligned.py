"""Execute the focused extension once the independently running raster audit finishes."""
from pathlib import Path
import subprocess,sys,time

R=Path(__file__).resolve().parent
while not (R/'logging_nonfire_audit.json').exists():time.sleep(3)
for script,args,log in [
    ('aligned_panel.py',[],'aligned_panel.log'),
    ('aligned_main.py',[],'aligned_main.log'),
    ('aligned_main.py',['--context'],'processing_context.log'),
    ('aligned_checks.py',[],'aligned_spatial.log'),
    ('aligned_checks.py',['--recording'],'aligned_recording.log'),
    ('aligned_checks.py',['--influence'],'aligned_influence.log')]:
    print('START',script,args,flush=True)
    with (R/log).open('w',encoding='utf-8') as out:
        result=subprocess.run([sys.executable,'-u',str(R/script)]+args,stdout=out,stderr=subprocess.STDOUT)
    if result.returncode:raise RuntimeError(f'{script} failed: see {log}')
    print('FINISHED',script,args,flush=True)
print('FOCUSED EXTENSION COMPLETE',flush=True)
