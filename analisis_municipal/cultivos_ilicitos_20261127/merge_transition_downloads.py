from common import *
def run():
    a=pd.read_csv(R/'crop_land_transitions_2010_2022.csv.gz',dtype={'cvegeo':str})
    b=pd.read_csv(R/'crop_land_transitions_topup.csv.gz',dtype={'cvegeo':str})
    d=pd.concat([a,b],ignore_index=True).sort_values(['cvegeo','year'])
    assert not d.duplicated(['cvegeo','year']).any()
    expected=json.loads((R/'source_support_reconciliation.json').read_text())['union']
    assert len(d)==expected*13 and d.cvegeo.nunique()==expected and d.year.between(2010,2022).all()
    assert d.groupby('cvegeo').year.nunique().eq(13).all()
    cols=['mb_annual','mb_perennial','mb_pasture','mb_urban']
    assert d[cols].ge(0).all().all() and d[cols].sum(axis=1).le(100+1e-8).all()
    area=d.groupby('cvegeo').territory_area_ha.agg(['min','max'])
    relative_range=(area['max']-area['min'])/area['max']
    assert relative_range.max()<1e-9
    d['territory_area_ha']=d.groupby('cvegeo').territory_area_ha.transform('median')
    for col in cols:d[col]=100*d[col+'_ha']/d.territory_area_ha
    d.to_csv(R/'crop_land_transitions_union_2010_2022.csv.gz',index=False)
    dump(dict(municipalities=expected,rows=len(d),years=[2010,2022],key_unique=True,balanced=True,
        maximum_relative_area_rounding_range=float(relative_range.max()),area_normalization='Shared within-municipality median area; raw replies retained unchanged.',
        support='Union of both original-reply and curated outcome-positive units; all-zero outcome units would be absorbed/separated in municipality-FE PPML.',
        measurement='Explicit classified forest to annual crops, without crop identity. All causes; fire-loss covariates are included in the models.'),'mapped_conversion_download_validation.json')
    print('MERGED CONVERSIONS',len(d),expected,flush=True)
if __name__=='__main__':run()
