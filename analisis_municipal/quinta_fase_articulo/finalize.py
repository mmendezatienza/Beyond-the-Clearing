"""Archive the whole focused extension, its inference scope, and numerical audits."""
from common import *
import hashlib

files={'historical_comparisons':'temporal_models.csv',
    'aligned_logging_history':'aligned_main.csv',
    'processing_context':'processing_context.csv',
    'spatial_and_sources':'aligned_spatial.csv',
    'recording_support':'aligned_recording.csv',
    'direct_and_intensity':'shape_and_contrasts.csv',
    'reverse_logging':'reverse_logging.csv'}
frames=[]
for family,name in files.items():
    q=pd.read_csv(R/name);q['family']=family;q['source_file']=name
    q=q.rename(columns={'bh_q':'family_bh_q','by_q':'family_by_q'})
    frames.append(q)
d=pd.concat(frames,ignore_index=True)
assert len(d)==108 and d.score_p.notna().all()
d['stage_bh_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='bh')
d['stage_by_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='by')
d.to_csv(R/'full_inference_register.csv',index=False)
convergence=[]
for f in R.glob('*convergence.csv'):
    a=pd.read_csv(f)
    for col in ['structural_score','effect_score','trend_score']:
        if col in a:assert a[col].max()<2e-6,(f.name,col,a[col].max())
    convergence.append(dict(file=f.name,models=len(a),max_score=float(a[[c for c in ['structural_score','effect_score','trend_score'] if c in a]].max().max())))
influence=pd.read_csv(R/'aligned_state_influence.csv');assert len(influence)==128
assert influence.effect_pct.gt(0).all()
p=pd.read_csv(R/'aligned_panel_2011_2025.csv.gz',dtype={'cvegeo':str})
assert not p.duplicated(['cvegeo','year']).any()
assert p.groupby('cvegeo').year.nunique().eq(15).all()
assert p.homicide.ge(p.firearm).all()
assert p.mill_present2016.eq(p.mills2016.gt(0).astype(int)).all()
assert p[['z_log_other_manufacturing2016','z_forest2000_pct','z_population2015']].notna().all().all()
audit=dict(score_contrasts=len(d),state_omission_fits=len(influence),
    convergence=convergence,analysis_is_exploratory=True,
    counts_by_family=d.family.value_counts().to_dict(),
    role='The complete current-stage register includes replications of previously observed baseline associations as well as new follow-ups. Family and stage adjustments are sensitivity summaries, not a correction for every adaptive decision in the research process.',
    sources=[])
for f in [R/'fuentes/denue_manufacturing_2016_01.zip',R/'logging_nonfire_2001_2025.csv.gz',
    R/'denue2016_municipal.csv',R/'aligned_panel_2011_2025.csv.gz',R/'full_inference_register.csv']:
    if not f.exists() and f.name=='denue_manufacturing_2016_01.zip':
        audit['sources'].append(dict(file=str(f.relative_to(A.parent)),
            status='Raw archive omitted from portable estimation package; URL and original hash in fuentes/denue_source.json'))
        continue
    audit['sources'].append(dict(file=str(f.relative_to(A.parent)),bytes=f.stat().st_size,
        sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
dump(audit,'final_audit.json')
print('FOCUSED EXTENSION AUDITED',audit['counts_by_family'],flush=True)
print(d[d.source_file.eq('aligned_main.csv')][['model','outcome','score_p','family_bh_q','stage_bh_q','stage_by_q']].to_string(index=False))
