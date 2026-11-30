"""Re-estimate using frozen processed inputs. No downloads or manuscript edits.

Usage: python replicate_estimates.py [--all]
Default: original-source mechanism tests and final figures/note.
--all: also re-estimate the initial curated-source exploration.
"""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parent
core=[['official_crop_models.py'],['official_additional_models.py'],['official_reverse_models.py'],
    ['official_history_models.py'],['detection_profiles.py','--official'],['detection_profiles.py','--official','--late'],['crop_transition_models.py']]
extra=[['run_crop_models.py','--base-only'],['run_crop_models.py'],['detection_profiles.py'],['detection_profiles.py','--late'],
    ['signed_crop_changes.py'],['violence_history.py'],['history_followups.py']]
for args in (extra if '--all' in sys.argv else [])+core+[['summarize_run.py']]:
    print('REPLICATE',' '.join(args),flush=True)
    subprocess.run([sys.executable,str(R/args[0]),*args[1:]],cwd=R,check=True)
