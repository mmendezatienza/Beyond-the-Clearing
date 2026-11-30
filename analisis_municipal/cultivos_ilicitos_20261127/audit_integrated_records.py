"""Locate exact original-vs-curated discrepancies without guessing their cause."""
from common import *
def run():
    d=pd.read_csv(R/'sedena_independent_geocoding.csv.gz',dtype={'cvegeo':str})
    months=['ENERO','FEBRERO','MARZO','ABRIL','MAYO','JUNIO','JULIO','AGOSTO','SEPTIEMBRE','OCTUBRE','NOVIEMBRE','DICIEMBRE']
    d['month']=d.month.map({s:i+1 for i,s in enumerate(months)});keys=['cvegeo','year','month']
    raw=d[d.cvegeo.notna()].groupby(keys+['crop']).ha.sum().unstack('crop',fill_value=0).reset_index()
    mu=pd.read_csv(R/'mucd_raw_normalized.csv.gz');mu=mu[mu.cvemunicipio.between(1001,32999)&mu.cvemunicipio.mod(1000).between(1,998)].copy()
    mu['cvegeo']=mu.cvemunicipio.astype(int).astype(str).str.zfill(5)
    mu['curated_poppy']=mu.HecAma_man_SEDENA+mu.HecAma_fum_SEDENA
    mu['curated_cannabis']=mu.HecMar_man_SEDENA+mu.HecMar_fum_SEDENA
    z=raw.merge(mu[keys+['curated_poppy','curated_cannabis']],on=keys,how='outer',indicator=True,validate='one_to_one')
    z['curated_row_present']=z._merge.ne('left_only');z['original_row_present']=z._merge.ne('right_only')
    for c in ['poppy','cannabis']:
        z['difference_'+c]=z[c].fillna(0)-z['curated_'+c].fillna(0)
    z.to_csv(R/'official_curated_monthly_reconciliation.csv.gz',index=False)
    out=[]
    for crop in ['poppy','cannabis']:
        for year,q in z[z.year.between(2011,2022)].groupby('year'):
            p=q[q[crop].gt(0)];missing=p[~p.curated_row_present];zero=p[p.curated_row_present&p['curated_'+crop].eq(0)]
            out.append(dict(crop=crop,year=int(year),original_positive_months=len(p),
                missing_curated_months=len(missing),missing_curated_ha=float(missing[crop].sum()),
                zero_curated_months=len(zero),zero_curated_ha=float(zero[crop].sum()),
                original_ha=float(q[crop].sum()),curated_ha=float(q['curated_'+crop].sum()),
                discrepancy_ha=float(q['difference_'+crop].sum())))
    pd.DataFrame(out).to_csv(R/'source_reconciliation_by_year.csv',index=False)
    muids=set(mu.loc[mu.year.between(2011,2022)&(mu.curated_poppy.gt(0)|mu.curated_cannabis.gt(0)),'cvegeo'])
    rawids=set(raw.loc[raw.year.between(2011,2022)&(raw.poppy.gt(0)|raw.cannabis.gt(0)),'cvegeo'])
    dump(dict(curated_positive_units=len(muids),original_positive_units=len(rawids),union=len(muids|rawids),new_original_units=sorted(rawids-muids),
        explanation='Monthly differences are localized, but the exact integration step causing them is not established from the public cleaning log. Neither version is rescaled.'),'source_support_reconciliation.json')
    print(pd.DataFrame(out).query("crop=='poppy'").to_string(index=False),flush=True)
    print('UNITS',len(muids),len(rawids),len(muids|rawids),flush=True)
if __name__=='__main__':run()
