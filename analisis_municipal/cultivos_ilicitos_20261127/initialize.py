"""Initialize a separate, exploratory illicit-cultivation mechanism audit."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent;R.mkdir(exist_ok=True);(R/'fuentes').mkdir(exist_ok=True)
root=R.parent.parent
plan=dict(date='2026-11-27',objective='Evaluate the hypothesis that forest removal precedes expansion of illicit plant crops in Mexico, separately from the existing forest–homicide paper.',
    status='Exploratory; recorded before new estimates, after previous forest–violence results and initial source screening were known.',
    primary_crops=['opium poppy','cannabis'],
    measurement_gates=['Separate crop destruction hectares from seizures, plant counts and inferred production. Audit geographical identifiers, source years and missingness.',
        'National all-zero years in a secondary merged panel are not automatically genuine zeros. Validate against underlying crop-operation sources.',
        'No operation recorded is not evidence of no crop cultivation. Eradication depends on cultivation and enforcement.',
        'Prefer direct geolocated cultivation observations if publicly available; do not reconstruct protected or anonymous study locations.',
        'Forest driver classes describe retrospective settings, not annual crop identity. Gross annual loss is not net canopy change.'],
    planned_tests=[
        'Forest loss in previous/same/following years versus recorded crop destruction, separately by crop; municipality and state-year effects, state-cluster inference and municipal slopes.',
        'Distinguish agriculture-setting loss from logging, fire and complementary loss. Examine both detection incidence and recorded destroyed area.',
        'Use audited legal crop-area series as comparators and lagged contextual controls, distinguishing these from post-treatment conditioning.',
        'Describe forest-loss trajectories around first recorded crop detection with pre-history checks and clean comparison windows, conditional on adequate support; do not label detection as cultivation onset or random treatment.',
        'Assess forest–violence heterogeneity by crop-operation history measured before the outcome window, with direct coefficient-difference tests rather than comparing significance levels.',
        'Audit concentration, influential municipalities/states, geographical matching and sensitivity to enforcement proxies and temporal aggregation.'],
    analysis_families='Crop–forest panels, detection-time diagnostics, legal-crop comparators and violence heterogeneity are reported as separate exploratory families, with BH/BY and a full register.',
    guardrails=['Do not modify manuscript, bibliography, paper figures or existing replication package.',
        'No author contacts or administrative requests. Only public downloads and local analyses.',
        'Retain both positive and null estimates and all focused specifications. Label adaptive extensions after observing results.'])
if not (R/'analysis_plan.json').exists():(R/'analysis_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
files=['Beyond_the_Clearing.docx','Beyond_the_Clearing.pdf','manuscript.md','references.json','paper_assets_final.json','replication_focused_estimation.zip']
if not (R/'paper_unchanged_baseline.json').exists():
    (R/'paper_unchanged_baseline.json').write_text(json.dumps({n:hashlib.sha256((root/'working_paper'/n).read_bytes()).hexdigest() for n in files},indent=2),encoding='utf-8')
print('ILLICIT-CROP RUN INITIALIZED; PAPER FROZEN')
