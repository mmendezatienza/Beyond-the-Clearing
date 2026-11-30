from common import *
q=pd.read_csv(R/'analysis_panel_base.csv.gz',dtype={'cvegeo':str})
q=q[q.year.between(2011,2022)&q.population.gt(0)].copy()
checks=[]
for scale in [1.,100.]:
    q['scaled_area']=scale*q.cannabis_ha
    try:
        f=fit(q,'scaled_area',['nonfire_l1','burn_l1','logpop'],'fractional_diagnostic',trend=True,offset='land_area_ha',check_lp=True,maxiter=1500)
        checks.append(dict(scale=scale,beta=f.beta.tolist(),diagnostics=f.diagnostics))
        print('FRACTIONAL CHECK',scale,checks[-1],flush=True)
    except Exception as e:
        import estimator
        if not hasattr(estimator,'_last_failed_fit'):
            checks.append(dict(scale=scale,error=repr(e)));continue
        z=estimator._last_failed_fit;Y=z['data'].scaled_area.to_numpy();mu=z['mu'];eta=z['eta']
        checks.append(dict(scale=scale,error=repr(e),eta_min=float(eta.min()),eta_max=float(eta.max()),
            positive_eta_min=float(eta[Y>0].min()),max_working_response=float(np.abs(eta+(Y-mu)/mu-z['offset']).max())))
        print('FAILED DIAGNOSTICS',checks[-1],flush=True)
dump(checks,'fractional_fit_diagnostics.json')
