from common import *
from linear import ols
import traceback

def run(base_only=False):
    d=pd.read_csv(R/('analysis_panel_base.csv.gz' if base_only else 'analysis_panel.csv.gz'),dtype={'cvegeo':str})
    q=d[d.year.between(2011,2022)&d.population.gt(0)].copy()
    rows=[];coefs=[];diagnostics=[];failures=[]
    def pp(s,y,xs,label,targets,trend=False,family='crop_forest'):
        try:
            f,r=record_ppml(s,y,xs,label,targets,trend=trend,family=family)
            rows.extend(r);coefs.extend(f.rows);diagnostics.append(dict(model=label,outcome=y,**f.diagnostics))
            save(rows,('aggregate_models.csv' if base_only else 'crop_forest_models.csv'))
            return f
        except Exception as e:
            failures.append(dict(model=label,outcome=y,error=repr(e),traceback=traceback.format_exc()))
            dump(failures,('aggregate_failures.json' if base_only else 'crop_model_failures.json'))
            print('MODEL FAILED',label,y,repr(e),flush=True)
    for crop in ['poppy','cannabis']:
        for trend in [False,True]:
            if base_only:
                for legal in [False,True]:
                    xs=['nonfire_l1','burn_l1','logpop']+(['log_legal_l2'] if legal else [])
                    pp(q,crop+'_ha',xs,'aggregate'+('_legal' if legal else '')+('_trends' if trend else ''),{'nonfire_l1':.1},trend)
                continue
            xs=['agriculture_l1','logging_l1','complement_l1','burn_l1','logpop']
            for legal in [False,True]:
                terms=xs+(['log_legal_l2'] if legal else [])
                pp(q,crop+'_ha',terms,'settings'+('_legal' if legal else '')+('_trends' if trend else ''),{'agriculture_l1':.1,'logging_l1':.01},trend)
            split=['permanent_l1','shifting_l1','logging_l1','complement_l1','burn_l1','logpop']
            pp(q,crop+'_ha',split,'agricultural_components'+('_trends' if trend else ''),{'permanent_l1':.1,'shifting_l1':.1},trend,'crop_components')
            timed=[]
            for suffix in ['_l2','_l1','','_f1']:
                timed += [x+suffix for x in ['agriculture','logging','complement','burn']]
            pp(q,crop+'_ha',timed+['logpop','log_legal_l2'],'joint_timing'+('_trends' if trend else ''),
                {x:.1 for x in ['agriculture_l2','agriculture_l1','agriculture','agriculture_f1']},trend,'timing')
            # Observed operation incidence and transformed intensity retain zero-event units.
            for outcome in [crop+'_any',crop+'_asinh']:
                try:
                    f=ols(q,outcome,xs,'linear_settings'+('_trends' if trend else ''),trend=trend,tests=['agriculture_l1'])
                    r=next(x.copy() for x in f['rows'] if x['term']=='agriculture_l1')
                    r.update(family='incidence_and_transform',model_type='LPM' if outcome.endswith('_any') else 'IHS OLS',effect_scale=.1,
                        scaled_difference=.1*r['beta'],scaled_lo=.1*r['lo'],scaled_hi=.1*r['hi'])
                    linear_rows.append(r);save(linear_rows,'crop_linear_models.csv')
                except Exception as e:failures.append(dict(model='linear_settings',outcome=outcome,error=repr(e)))
    if not base_only:
        # Measurement and enforcement sensitivity of the same crop-setting contrast.
        xs=['agriculture_l1','logging_l1','complement_l1','burn_l1','logpop']
        for crop in ['poppy','cannabis']:
            variants=[('location95',q[q[crop+'_located_share'].ge(.95)],crop+'_ha',xs),
                ('extended_2005_2022',d[d.year.between(2005,2022)&d.population.gt(0)],crop+'_ha',xs),
                ('agency_sum',q,crop+'_agency_sum_ha',xs),
                ('enforcement_context',q,crop+'_ha',xs+['cocaine_asinh_l1','meth_asinh_l1']),
                ('manual_only',q,crop+'_manual_ha',xs),
                ('fumigation_only',q,crop+'_fumigation_ha',xs),
                ('canopy10_total',q,crop+'_ha',['loss10_l1','logpop'])]
            for name,s,y,terms in variants:
                test='loss10_l1' if name=='canopy10_total' else 'agriculture_l1'
                pp(s,y,terms,name,{test:.1},False,'crop_measurement_sensitivity')
        # Legal production and trafficking measurements are specificity comparators,
        # not outcomes known to have zero connection with forest economies.
        for y in ['gross_sown_ha','maizegrain_sown_ha','cocaine_kg']:
            for trend in [False,True]:
                pp(q,y,xs,'comparator'+('_trends' if trend else ''),{'agriculture_l1':.1},trend,'specificity_comparators')
        for y in ['agriculture_nonfire_ha','logging_nonfire_ha','nonfire_tc30_ha']:
            for trend in [False,True]:
                pp(q,y,['poppy_pp_l1','cannabis_pp_l1','burn_l1','logpop','log_legal_l2'],
                    'crop_precedes_loss'+('_trends' if trend else ''),{'poppy_pp_l1':.01,'cannabis_pp_l1':.01},trend,'reverse_ordering')
    pd.DataFrame(coefs).to_csv(R/('aggregate_all_coefficients.csv' if base_only else 'crop_all_coefficients.csv'),index=False)
    pd.DataFrame(diagnostics).to_csv(R/('aggregate_convergence.csv' if base_only else 'crop_model_convergence.csv'),index=False)
    dump(failures,('aggregate_failures.json' if base_only else 'crop_model_failures.json'))
    print('CROP MODEL RUN COMPLETE',len(rows),'PPML target contrasts;',len(failures),'failures',flush=True)

linear_rows=[]
if __name__=='__main__':run('--base-only' in sys.argv)
