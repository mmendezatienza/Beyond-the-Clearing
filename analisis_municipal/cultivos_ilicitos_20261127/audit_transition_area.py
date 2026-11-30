from common import *
d=pd.concat([pd.read_csv(R/n,dtype={'cvegeo':str}) for n in ['crop_land_transitions_2010_2022.csv.gz','crop_land_transitions_topup.csv.gz']])
g=d.groupby('cvegeo').territory_area_ha.agg(['min','max','nunique']);g['relative_range']=(g['max']-g['min'])/g['max']
g.to_csv(R/'mapbiomas_territory_area_variation.csv')
print(g.sort_values('relative_range',ascending=False).head(10).to_string())
