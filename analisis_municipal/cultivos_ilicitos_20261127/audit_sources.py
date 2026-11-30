from pathlib import Path
from zipfile import ZipFile
import pandas as pd,numpy as np,json,re
from difflib import SequenceMatcher
R=Path(__file__).resolve().parent;A=R.parent;F=R/'fuentes'
def normalize(s):
    import unicodedata
    return re.sub('[^A-Z0-9]','', ''.join(x for x in unicodedata.normalize('NFKD',str(s).upper()) if not unicodedata.combining(x)))
def run():
    with ZipFile(F/'Base_de_datos_MUCD.zip') as z:
        print('ZIP CONTENTS',[(i.filename,i.file_size) for i in z.infolist()])
        for item in z.infolist():
            if item.filename.lower().endswith(('.pdf','.txt','.xlsx','.do','.md')):
                target=F/('mucd_'+Path(item.filename).name);target.write_bytes(z.read(item))
    for enc in ['utf-8-sig','cp1252','latin1']:
        try:d=pd.read_csv(F/'antidrog_1990-2022_062023.csv',encoding=enc,low_memory=False);break
        except UnicodeDecodeError:continue
    print('ENCODING',enc,'SHAPE',d.shape,'COLUMNS',list(d))
    print('YEAR',d['año'].value_counts().sort_index().to_string())
    print('KEY MISSING',d[['clave_ent','cvemunicipio','año','mes']].isna().sum().to_dict())
    print('DUPKEY',d.duplicated(['cvemunicipio','año','mes']).sum(),'FULLDUP',d.duplicated().sum())
    measures=[c for c in d if c not in ['clave_ent','entidad','cvemunicipio','municipio','Añomensual','año','mes']]
    print('UNKNOWN GEO',d[~d.cvemunicipio.between(1001,32999)][['clave_ent','entidad','cvemunicipio','municipio']].drop_duplicates().head(15).to_string(index=False))
    print('CROP TOTALS',d.groupby('año')[[c for c in d if any(c.startswith(x) for x in ['Hec','M2','gn_','pf_'])]].sum().round(4).to_string())
    d.rename(columns={'año':'year','mes':'month'}).to_csv(R/'mucd_raw_normalized.csv.gz',index=False)
    print('NEGATIVE',[(c,int((d[c]<0).sum())) for c in measures if pd.api.types.is_numeric_dtype(d[c]) and (d[c]<0).any()])
    geo=pd.read_csv(A/'segunda_fase/auditoria_geografia.csv',dtype={'cvegeo':str})
    g=d[['clave_ent','cvemunicipio','municipio','entidad']].drop_duplicates().copy()
    valid=g.cvemunicipio.between(1001,32999)&g.cvemunicipio.mod(1000).gt(0)&g.cvemunicipio.mod(1000).lt(999)
    g['cvegeo']=g.cvemunicipio.map(lambda x:str(int(x)).zfill(5) if pd.notna(x) else pd.NA)
    g=g.merge(geo[['cvegeo','nomgeo']],on='cvegeo',how='left',validate='many_to_one')
    g['name_similarity']=[SequenceMatcher(None,normalize(x),normalize(y)).ratio() for x,y in zip(g.municipio,g.nomgeo)]
    g['numeric_valid']=valid.to_numpy();g.to_csv(R/'mucd_geographic_audit.csv',index=False)
    print('GEOGRAPHIC FLAGS',g[g.numeric_valid&(g.nomgeo.isna()|g.name_similarity.lt(.55))].to_string(index=False))
    out=dict(encoding=enc,rows=len(d),years=[int(d['año'].min()),int(d['año'].max())],
        duplicated_keys=int(d.duplicated(['cvemunicipio','año','mes']).sum()),missing={c:int(d[c].isna().sum()) for c in d},
        columns=list(d),strict_code_rows=int((d.cvemunicipio.between(1001,32999)&d.cvemunicipio.mod(1000).between(1,998)).sum()))
    (R/'mucd_initial_audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':run()
