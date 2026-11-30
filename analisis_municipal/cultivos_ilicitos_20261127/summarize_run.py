"""Research note and reproducible scientific figures; never edits manuscript files."""
from common import *
import hashlib,platform,importlib.metadata as metadata
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter,MaxNLocator

FIG=R/'figures';FIG.mkdir(exist_ok=True)
BLUE='#245B78';ORANGE='#D17A3A';INK='#263743';MUTED='#5C6C75';GRID='#DFE5E8'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.labelcolor':INK,'text.color':INK,
    'xtick.color':MUTED,'ytick.color':INK,'axes.edgecolor':GRID,'axes.spines.top':False,
    'axes.spines.right':False,'axes.titleweight':'bold','savefig.facecolor':'white','figure.facecolor':'white',
    'pdf.fonttype':42,'ps.fonttype':42})
def read(name):return pd.read_csv(R/name)
def finish(fig,name,caption):
    fig.text(.075,.025,caption,fontsize=8,color=MUTED,va='bottom')
    fig.savefig(FIG/(name+'.png'),dpi=210,bbox_inches='tight')
    fig.savefig(FIG/(name+'.pdf'),bbox_inches='tight');plt.close(fig)
def tidy(ax):ax.grid(axis='x',color=GRID,lw=.6);ax.set_axisbelow(True)
def point(ax,r,y,color,label=None):
    ax.errorbar(r.effect_pct,y,xerr=[[max(0,r.effect_pct-r.lo_pct)],[max(0,r.hi_pct-r.effect_pct)]],fmt='o',
        color=color,ms=5.2,lw=1.5,capsize=2,label=label)

def registry():
    files=['aggregate_models.csv','crop_forest_models.csv','crop_linear_models.csv','signed_crop_changes.csv',
        'detection_profile_tests.csv','detection_profile_tests_late.csv','violence_history_models.csv','history_followup_models.csv',
        'official_crop_models.csv','official_incidence_change_models.csv','official_spatial_models.csv','official_history_models.csv',
        'detection_profile_tests_official.csv','detection_profile_tests_official_late.csv','mapped_conversion_models.csv','official_reverse_models.csv']
    frames=[]
    for file in files:
        a=read(file);a['result_file']=file;frames.append(a)
    d=pd.concat(frames,ignore_index=True)
    d['global_bh_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='bh')
    d['global_by_q']=stats.false_discovery_control(d.score_p.to_numpy(),method='by')
    d['stage']=np.where(d.result_file.str.startswith('official_')|d.result_file.str.contains('_official')|d.result_file.eq('mapped_conversion_models.csv'),
        'Original-source and measurement followups','Initial curated-source exploration')
    d.to_csv(R/'all_target_contrasts.csv',index=False)
    families=d.groupby(['result_file','family'],dropna=False).agg(contrasts=('score_p','size'),minimum_p=('score_p','min'),minimum_global_bh=('global_bh_q','min')).reset_index()
    families.to_csv(R/'model_family_registry.csv',index=False)
    return d

def source_figure():
    a=read('sedena_independent_coverage.csv');b=read('national_location_completeness.csv')
    fig,axes=plt.subplots(1,2,figsize=(10,4.2));fig.subplots_adjust(bottom=.24,wspace=.25,top=.82)
    for ax,crop,title in zip(axes,['poppy','cannabis'],['Opium poppy','Cannabis']):
        q=a[a.crop.eq(crop)&a.year.between(2011,2022)];z=b[b.crop.eq(crop)&b.year.between(2011,2022)]
        ax.plot(q.year,q.located/1000,color=BLUE,lw=2,label='Original SEDENA reply')
        ax.plot(z.year,z.located_ha/1000,color=ORANGE,lw=1.8,ls='--',label='Released MUCD CSV')
        ax.set_title(title,loc='left',fontsize=12);ax.set_ylabel('Located hectares destroyed (thousands)');ax.set_xlabel('Calendar year')
        ax.set_ylim(bottom=0);ax.xaxis.set_major_locator(MaxNLocator(integer=True,nbins=5));ax.grid(axis='y',color=GRID,lw=.6)
    axes[0].legend(frameon=False,fontsize=8,loc='lower left')
    fig.suptitle('Reconcile the records before testing the mechanism',x=.075,ha='left',fontsize=15,fontweight='bold')
    finish(fig,'01_source_reconciliation','Manual + fumigation destruction, independently geocoded from the official reply.\nThese are enforcement records, not the cultivated land stock; repeat crop cycles may be counted.')

def crop_figure():
    a=read('official_crop_models.csv');b=read('crop_forest_models.csv');m=read('mapped_conversion_models.csv')
    fig,axes=plt.subplots(2,2,figsize=(10.6,6.8));fig.subplots_adjust(left=.23,bottom=.22,top=.80,wspace=.22,hspace=.53)
    for i,crop in enumerate(['poppy','cannabis']):
        for j,measure in enumerate(['hansen','mapped']):
            ax=axes[i,j];ax.axvline(0,color=MUTED,lw=1,ls='--')
            for source,color,offset in [('original',BLUE,-.08),('curated',ORANGE,.08)]:
                for trend,y in [(False,1),(True,0)]:
                    if measure=='hansen':
                        table=a if source=='original' else b
                        label=('original_settings' if source=='original' else 'settings_legal')+('_trends' if trend else '')
                        outcome=('raw_' if source=='original' else '')+crop+'_ha'
                        z=table[table.model.eq(label)&table.outcome.eq(outcome)&table.term.eq('agriculture_l1')]
                    else:
                        label='mapped_conversion_lag'+('_trends' if trend else '')
                        outcome=('raw_' if source=='original' else '')+crop+'_ha'
                        z=m[m.model.eq(label)&m.outcome.eq(outcome)&m.term.eq('mb_annual_l1')]
                    if len(z)!=1:continue
                    r=z.iloc[0];point(ax,r,y+offset,color,'Original reply' if source=='original' and not trend else ('Curated CSV' if not trend else None))
            ax.set_yticks([1,0],['Municipality + state-year FE','+ municipality trends'] if j==0 else ['', '']);ax.set_ylim(-.4,1.45);tidy(ax)
            ax.set_title(('Opium poppy' if crop=='poppy' else 'Cannabis')+'\n'+('Loss in agricultural settings' if measure=='hansen' else 'Forest → annual cropland'),loc='left',fontsize=10)
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x:g}%'))
            if i==1:ax.set_xlabel('Associated change in recorded hectares (%)',fontsize=9)
    fig.legend(handles=[Line2D([0],[0],color=BLUE,marker='o',label='Original SEDENA reply'),Line2D([0],[0],color=ORANGE,marker='o',label='Released MUCD CSV')],
        loc='upper left',bbox_to_anchor=(.225,.90),ncol=2,frameon=False,fontsize=9)
    fig.suptitle('Clearing and subsequent recorded crop eradication',x=.075,ha='left',fontsize=15,fontweight='bold')
    finish(fig,'02_crop_mechanism','PPML; increase of 0.1 percentage points in the prior-year forest measure. Population and prior legal agriculture controlled.\nBars: conventional 95% state-cluster intervals; use the accompanying state sign-score p values with concentrated information.\nAgricultural settings are retrospective driver classes; mapped annual cropland does not identify illicit crops.')

def detection_figure():
    d=read('detection_profile_coefficients_official.csv');fig,axes=plt.subplots(1,2,figsize=(10,4.6))
    fig.subplots_adjust(bottom=.24,wspace=.25,top=.81)
    for ax,crop in zip(axes,['poppy','cannabis']):
        q=d[d.crop.eq(crop)&d.threshold.eq(0)&d.outcome.eq('agriculture')].copy()
        q['event']=q.term.str.replace('e_','').str.replace('m','-').astype(int);q=q.sort_values('event')
        ax.axhline(0,color=MUTED,lw=.8);ax.axvline(0,color=MUTED,lw=1,ls='--')
        ax.errorbar(q.event,q.beta,yerr=[q.beta-q.lo,q.hi-q.beta],color=BLUE,fmt='o-',lw=1.5,ms=5,capsize=3)
        ax.plot(-3,0,'o',mfc='white',mec=BLUE,ms=5);ax.set_xticks(range(-3,4));ax.grid(axis='y',color=GRID,lw=.6)
        ax.set_title(('Opium poppy' if crop=='poppy' else 'Cannabis')+f' · {int(q.treated.iloc[0])} detected municipalities',loc='left',fontsize=11)
        ax.set_xlabel('Years relative to first recorded eradication')
        if crop=='poppy':ax.set_ylabel('Agricultural-setting nonfire loss (pp)\nDifference relative to year −3')
    fig.suptitle('Detection does not show a clear prior clearing spike',x=.075,ha='left',fontsize=15,fontweight='bold')
    finish(fig,'03_detection_profiles','Original SEDENA reply; cohorts 2006–2019, seven-year windows; comparison units balanced within state,\npre-cohort forest cover and population bins. State-cluster 95% intervals. First recorded action is not planting onset.\nLate-cohort checks use windows fully within 2011–2022; estimates and cohort sign-score checks are in the result tables.')

def history_figure():
    d=read('official_history_models.csv');fig,axes=plt.subplots(1,2,figsize=(10.8,4.8));fig.subplots_adjust(left=.24,bottom=.24,wspace=.20,top=.81)
    models=['original_history_state_year','original_history_state_year_trends','original_history_state_history_year','original_history_state_history_year_trends']
    labels=['State × year FE','+ municipality trends','State × history × year FE','+ municipality trends']
    for j,(ax,outcome) in enumerate(zip(axes,['homicide','firearm'])):
        ax.axvline(0,color=MUTED,lw=1,ls='--')
        for i,model in enumerate(models):
            r=d[d.model.eq(model)&d.outcome.eq(outcome)&d.term.eq('n_agriculture_l1_group')].iloc[0]
            point(ax,r,3-i,BLUE if i<2 else ORANGE)
            ax.text(.98,3-i,f'p={r.score_p:.3f}',transform=ax.get_yaxis_transform(),fontsize=8,va='center',ha='right',bbox=dict(facecolor='white',edgecolor='none',pad=1.5))
        ax.set_yticks(range(4),labels[::-1] if j==0 else ['', '', '', '']);ax.set_ylim(-.5,3.5);tidy(ax);ax.set_title('All homicides' if outcome=='homicide' else 'Firearm homicides',loc='left',fontsize=12)
        ax.set_xlabel('Interaction contrast (%)',fontsize=9);ax.margins(x=.38)
    fig.suptitle('Regional poppy-history differences depend on calendar controls',x=.075,ha='left',fontsize=15,fontweight='bold')
    finish(fig,'04_history_calendar_controls','Original-source recurrent history: ≥3 years with a poppy operation in 2011–2017; homicide panel 2018–2025.\nInteraction = 100 × [RR(history)/RR(comparison) − 1], for +0.1 pp prior-year neighboring agricultural-setting nonfire loss.\nBars: conventional state-cluster 95% intervals; labels: restricted state sign-score p values. No cartel-actor attribution.')

def main_results():
    a=read('official_crop_models.csv');m=read('mapped_conversion_models.csv');rows=[]
    for crop,spanish in [('poppy','Amapola'),('cannabis','Marihuana')]:
        for measure,models,table,term in [('Pérdida sin fuego en entornos agrícolas',['original_settings','original_settings_trends'],a,'agriculture_l1'),
            ('Transición bosque a cultivos anuales',['mapped_conversion_lag','mapped_conversion_lag_trends'],m,'mb_annual_l1')]:
            for model in models:
                r=table[table.model.eq(model)&table.outcome.eq('raw_'+crop+'_ha')&table.term.eq(term)].iloc[0]
                rows.append(dict(cultivo=spanish,medida_forestal=measure,tendencias_municipales=bool(r.trend),
                    diferencia_porcentual_por_01pp=r.effect_pct,ic95_estado_inferior=r.lo_pct,ic95_estado_superior=r.hi_pct,
                    p_puntuacion_estatal=r.score_p,q_familia_BH=r.bh_q,municipios=int(r.municipalities),observaciones=int(r.n),
                    fuente='Excel original SEDENA; geocodificación independiente',modelo=model))
    d=pd.DataFrame(rows);d.to_csv(R/'RESULTADOS_PRINCIPALES.csv',index=False,encoding='utf-8-sig');return d

def verify():
    # Initial records are preserved even where later numerical revisions succeeded.
    baseline=json.loads((R/'paper_unchanged_baseline.json').read_text(encoding='utf-8'))
    hashes=[]
    entries=baseline.get('files',baseline) if isinstance(baseline,dict) else baseline
    if isinstance(entries,dict):entries=[dict(path=k,sha256=v) for k,v in entries.items()]
    for item in entries:
        path=Path(item.get('path',item.get('file','')))
        if not path.is_absolute():path=R.parent.parent/'working_paper'/path
        actual=hashlib.sha256(path.read_bytes()).hexdigest()
        expected=item['sha256'];hashes.append(dict(path=str(path),sha256=actual,unchanged=actual==expected))
    assert hashes and all(x['unchanged'] for x in hashes)
    d=load();assert not d.duplicated(['cvegeo','year']).any()
    assert d.loc[d.year.gt(2022),'poppy_ha'].isna().all() and d.loc[d.year.gt(2022),'cannabis_ha'].isna().all()
    convergence=[]
    for file in ['aggregate_convergence.csv','crop_model_convergence.csv','violence_history_convergence.csv','official_crop_convergence.csv','official_history_convergence.csv','official_spatial_convergence.csv','mapped_conversion_convergence.csv','official_reverse_convergence.csv']:
        q=read(file)
        for key in ['structural_score','effect_score','trend_score']:
            assert q[key].max()<2e-6,(file,key,q[key].max())
        convergence.append(dict(file=file,accepted_fits=len(q),maximum_score=float(q[['structural_score','effect_score','trend_score']].max().max())))
    versions={package:metadata.version(package) for package in ['numpy','pandas','scipy','matplotlib','statsmodels','threadpoolctl']}
    audit=dict(paper_files=hashes,paper_unchanged=True,post2022_not_zero_imputed=True,panel_keys_unique=True,
        accepted_model_score_checks=convergence,packages=versions,python=platform.python_version(),
        numerical_validation=json.loads((R/'fractional_engine_validation.json').read_text()),
        inference='State-cluster covariance and restricted state-level Rademacher sign scores; these are not treatment-assignment randomization tests.',
        caveat='Score p values and conventional cluster intervals can disagree with concentrated state information. Failed fits are retained separately and never interpreted as null effects.')
    dump(audit,'final_validation.json');return audit

def note(primary,allresults):
    a=read('official_crop_models.csv');h=read('official_history_models.csv');ev=read('detection_profile_tests_official.csv')
    reverse=read('official_reverse_models.csv')
    recon=read('source_reconciliation_by_year.csv');r2018=recon[recon.crop.eq('poppy')&recon.year.eq(2018)].iloc[0]
    lines=['CURIOSITY RUN — DESMONTE, CULTIVOS ILÍCITOS Y VIOLENCIA','Iniciado el 27 de noviembre de 2026; concluido el 28 de noviembre de 2026','',
    'Objeto: evaluar predicciones observables de la hipótesis de apertura de bosque para sembrar amapola o marihuana. Esta nota y sus pruebas se conservan por separado del manuscrito.',
    '', '1. Respuesta sustantiva',
    'Las pruebas disponibles no ofrecen una asociación positiva estable entre desmonte municipal y erradicación posterior de cultivos ilícitos. La conclusión integra la serie pública depurada y una reconstrucción independiente del Excel original de SEDENA; pérdida de bosque en entornos agrícolas y transiciones cartográficas a cultivos anuales; magnitudes, incidencia, cambios firmados, orden temporal, detecciones y vecindad.',
    'Esto no descarta desmontes concretos destinados a cultivos ilícitos. Las variables observan pérdida de arbolado y operativos, no la identidad del cultivo en la parcela despejada ni a sus responsables. Tampoco demuestran ausencia de relación: la información independiente se concentra en pocos estados y algunos intervalos siguen admitiendo asociaciones moderadas.',
    '', '2. Datos y auditoría',
    'MUCD publica registros mensuales de acciones antidrogas 1990–2022, desagregados por municipio y agencia. Se descargaron la base, el catálogo, el registro de limpieza y las respuestas originales de transparencia. El indicador de área es hectáreas destruidas por SEDENA, manualmente más fumigación. Los m² de SEMAR se convierten por 10,000 únicamente en una sensibilidad; los conteos de plantíos de otras agencias nunca se convierten en hectáreas.',
    'Se reconstruyó además el Excel original ANEXO FOLIO 330026423000179.xlsx. La geocodificación usa nombres únicos dentro del estado, alias documentados, abreviatura General y cambios exactos entre columnas estado/municipio. No se usan coincidencias difusas ni se asigna un municipio a registros No especificado. Todos los montos originales se conservan; los no localizables quedan en la auditoría nacional.',
    f'En 2018, entre los registros localizados reconciliados, la versión original suma {r2018.original_ha:,.1f} ha de amapola y el CSV depurado {r2018.curated_ha:,.1f}. Hay {int(r2018.missing_curated_months)} registros municipales mensuales originales sin fila correspondiente en el CSV, equivalentes a {r2018.missing_curated_ha:,.1f} ha. El paso exacto de integración que genera la discrepancia no se puede establecer con el registro público de limpieza; no se atribuye una causa específica.',
    'La proporción geocodificada calculada dentro de una base ya integrada no detecta registros ausentes de esa integración. Por eso se mantienen ambas versiones y se privilegia su concordancia sustantiva, sin escoger por significación. Como segunda alerta, el panel previo de Esberg tenía ceros nacionales de ambos cultivos en 2020; no se interpretan como ausencia de actividad y no se empalman con la nueva serie.',
    'La ventana principal es 2011–2022; 2005–2022 es sensibilidad. El recorte evita los mayores huecos de localización de 2007–2010. En 2011–2022 se localiza más del 99% de las hectáreas del Excel original en cada año y cultivo. Los años posteriores a 2022 quedan como faltantes en variables de operativos.',
    'El cruce forestal usa Hansen/GLAD, dosel basal ≥30%, píxel nativo y separación de pérdida con/sin fuego. Se calculó una intersección nueva entre pérdida sin fuego y las clases WRI de agricultura permanente y cultivo itinerante. Son clases retrospectivas del entorno, no una causa anual ni un identificador de siembra ilícita.',
    'Se descargaron las transiciones anuales MapBiomas para 2010–2022 en los 885 municipios con alguna acción en cualquiera de las dos fuentes. Esta selección cubre el soporte necesario de los PPML con efectos municipales: los municipios con resultado cero todos los años son absorbidos/separados. No se usa esta submuestra para calcular incidencia poblacional ni para afirmar que sea un panel cartográfico nacional completo.',
    'Las transiciones explícitas bosque→cultivos anuales, perennes, pastos y urbano sí son utilizables; el producto enmascara otras transiciones y no constituye una matriz completa de pérdida/recuperación forestal. La colección no identifica amapola o marihuana y su ATBD no aporta todavía una evaluación estadística rigurosa de exactitud nacional. Se utiliza como medición independiente, con esa limitación.',
    '', '3. Modelos principales',
    'E[Hectáreas erradicadas_it | X, FE] = superficie_i × exp(α_i + γ_estado,año + β AgriculturaSinFuego_i,t−1 + θ OtrosComponentes_i,t−1 + δ log(Población_it) + λ log(1+SiembraLegal_i,t−2)).',
    'Se estimó PPML con efectos municipales y estado×año, y después con tendencias municipales. Los componentes incluyen tala, pérdida restante sin fuego y fuego. La superficie legal es siembra bruta SIAP, no una huella física única. Los modelos cartográficos sustituyen el contexto agrícola por conversión explícita a cultivos anuales, controlando otros destinos y pérdida con fuego.',
    'Un aumento de 0.1 pp equivale a 10 ha de pérdida en un municipio de 10,000 ha. Las diferencias siguientes se refieren a hectáreas esperadas registradas por el modelo, no a cultivos reales o efectos causales:', '']
    for row in primary.itertuples():
        lines.append(f'{row.cultivo}; {row.medida_forestal}; tendencias={row.tendencias_municipales}: {row.diferencia_porcentual_por_01pp:+.2f}%; p de puntuación por estado={row.p_puntuacion_estatal:.4f}; municipios={row.municipios}; n={row.observaciones}.')
    lines+=['','Los intervalos de las tablas y figuras son intervalos convencionales agrupados por estado. Los p principales provienen de pruebas de puntuación restringida con cambios de signo por estado. Con concentración regional, ambos pueden discrepar; no se interpreta un intervalo convencional que excluye cero como evidencia suficiente si la prueba de puntuación es débil.',
    '', '4. Orden temporal, cambios y detección',
    'Los modelos conjuntos incluyen pérdida agrícola t−2, t−1, t y t+1. La secuencia no ofrece un aumento positivo estable previo a la erradicación. Se estudiaron también pérdida posterior a operativos previos, incidencia de acción, transformación IHS y cambios firmados en intensidad/área. Los cambios 2012–2022 evitan cruzar el principal salto de cobertura geográfica de 2010–2011.',
    'Los perfiles de detección comparan cohortes con municipios todavía sin registro, dentro de estado y categorías de bosque/población anteriores al evento; usan el año −3 como referencia para no ocultar el año inmediatamente anterior. La primera acción registrada puede ser una primera detección y no el comienzo de la siembra. Las cohortes 2014–2019 aportan un control con todas sus ventanas dentro de 2011–2022, aunque con muy pocos municipios nuevos.', '']
    for crop,spanish in [('poppy','Amapola'),('cannabis','Marihuana')]:
        r=ev[ev.crop.eq(crop)&ev.threshold.eq(0)&ev.outcome.eq('agriculture')&ev.term.eq('e_m1')].iloc[0]
        lines.append(f'{spanish}, pérdida agrícola el año −1 frente al −3: {r.beta:+.5f} pp; p estatal={r.score_p:.4f}; p por cohorte={r.cohort_score_p:.4f}; {int(r.treated)} municipios detectados.')
    rr=reverse[reverse.outcome.eq('agriculture_nonfire_ha')&reverse.term.eq('raw_poppy_pp_l1')&reverse.trend.eq(True)].iloc[0]
    lines+=['',f'En el orden inverso aparece una señal aislada: la densidad de hectáreas de amapola erradicadas precede mayor pérdida agrícola sin fuego con tendencias municipales ({rr.effect_pct:+.3f}% por 0.01 pp adicionales de erradicación; p={rr.score_p:.4f}; BH q={rr.bh_q:.4f}). Sin tendencias, el contraste correspondiente tiene p=0.6473. No sobrevive la corrección de su familia de contrastes y no identifica siembra nueva ni efecto causal. Se conserva como indicio exploratorio, junto con los contrastes restantes, en lugar de presentarlo como corroboración del mecanismo.']
    lines+=['','5. La señal regional con violencia',
    'La interacción de pérdida agrícola vecina con historial recurrente de amapola aparece positiva en algunas especificaciones sencillas de homicidio. No se sostiene al permitir shocks anuales diferentes entre territorios con y sin historial dentro de cada estado. Por tanto, no se interpreta como evidencia de apertura de bosque por carteles ni como validación del mecanismo.', '']
    for outcome,spanish in [('homicide','Homicidios totales'),('firearm','Homicidios con arma de fuego')]:
        for calendar,desc in [('state_year','FE estado×año'),('state_history_year','FE estado×historial×año')]:
            for trend in [False,True]:
                label='original_history_'+calendar+('_trends' if trend else '')
                r=h[h.model.eq(label)&h.outcome.eq(outcome)&h.term.eq('n_agriculture_l1_group')].iloc[0]
                lines.append(f'{spanish}; {desc}; tendencias={trend}: interacción {r.effect_pct:+.2f}%; p={r.score_p:.4f}.')
    lines+=['','La interacción es una razón de razones de tasas, no la diferencia directa entre porcentajes de homicidio. La versión depurada concentra cerca de dos tercios de la información en Guerrero; las exclusiones informativas se eligieron por información del modelo, no por su p posterior. Sus resultados completos se conservan. Se exploraron también marihuana e historial previo a 2001; no se selecciona únicamente el contraste favorable.',
    '', '6. Qué permiten inferir las fuentes y qué falta',
    'La fuente SEDENA observa cultivo detectado y destruido, condicionados por despliegue, acceso y prioridades operativas. No observar un operativo no equivale a ausencia de siembra. Destruir el mismo terreno en varios ciclos tampoco equivale a una expansión de la huella cultivada.',
    'El nuevo informe UNODC/Gobierno de México, publicado el 19 de noviembre de 2026, estima 11,095 ha de amapola en 2022–2023 y 8,028 ha en 2023–2024. Son estimaciones muestrales nacionales, con años julio–junio, no el panel municipal de parcelas requerido. La metodología pasó de 300 celdas de 10×10 km a 900 de 5×5 km, con comparación de una submuestra común; el informe también advierte falta de comparabilidad de 2014–2015 con los años posteriores. No se empalma mecánicamente con erradicación anual municipal.',
    'Tamariz, Zimmerer y Hultquist (2023) estudian cambios agrarios tras el colapso de la amapola con Sentinel-2 y entrevistas en Oaxaca. Documentan sustitución, abandono y recuperaciones heterogéneas, compatibles con que la actividad ilícita cambie en parcelas agrícolas existentes sin un nuevo desmonte anual. La evidencia es contextual, no identifica el mecanismo de este panel. Se mantienen anónimos sus municipios A/B/C.',
    'Las parcelas pequeñas, los píxeles mixtos y la poda/degradación que no elimina el arbolado son otro límite. Una prueba directa del mecanismo necesita el cultivo identificado en la parcela y la fecha en que se abrió, idealmente con información sobre los actores. No se encontró una capa pública nacional municipal anual de parcelas de amapola/marihuana que reúna esos atributos.',
    '', '7. Integridad, alcance y recomendación',
    'Todas las pruebas son exploratorias, con hipótesis y decisiones de medición registradas antes de sus ajustes correspondientes. Hay familias de contrastes y ajustes BH/BY; el registro conserva también resultados contrarios a la hipótesis. No son un diseño preregistrado ni una identificación causal. Los seguimientos adaptativos se distinguen del plan inicial.',
    'El estimador de resultados fraccionarios se validó contra una proyección densa de rango completo, tanto PPML como mínimos cuadrados, con y sin tendencias. Se corrigió un problema de tolerancia numérica que afectaba respuestas de trabajo grandes con pesos casi nulos. Todos los resultados aceptados superan verificaciones de momentos; los ajustes que no convergieron quedan separados y no se tratan como resultados nulos.',
    'Recomendación para el paper: mantener el cultivo ilícito como mecanismo posible y no probado. Estos resultados delimitan lo que sí está identificado por los datos y evitan presentar la asociación bosque–violencia como evidencia de narcoagricultura. Cualquier incorporación debe ser breve y reconocer la concordancia entre mediciones, la incertidumbre de los operativos y la fragilidad de la heterogeneidad regional.',
    'Los seis archivos del manuscrito y paquete previo mantienen exactamente sus hashes iniciales. Esta ejecución no incorporó contenido al paper.',
    '', 'Archivos de consulta',
    'RESULTADOS_PRINCIPALES.csv: ocho contrastes centrales con la fuente original.',
    'all_target_contrasts.csv y model_family_registry.csv: inventario íntegro de contrastes, fuentes, familias y multiplicidad.',
    'source_reconciliation_by_year.csv y official_curated_monthly_reconciliation.csv.gz: discrepancias de versiones, sin inventar una explicación.',
    'final_validation.json: hashes del paper, controles de datos, convergencia, versiones y validación numérica.',
    'figures/: cuatro gráficos científicos PNG y PDF.',
    '', 'Fuentes primarias',
    'MUCD: https://datosabiertosdrogas.mucd.org.mx/QueEs',
    'Descargas y originales: https://datosabiertosdrogas.mucd.org.mx/descarga',
    'UNODC: https://mexico.un.org/es/326419-m%C3%A9xico-monitoreo-de-plant%C3%ADos-de-amapola-2022-2023-y-2023-2024',
    'Informe UNODC: https://www.unodc.org/lpomex/uploads/documents/Publicaciones/Drogas/MEXICO_Monitoreo_de_plantios_de_amapola_2022-2023_y_2023-2024.pdf',
    'MapBiomas: https://mexico.mapbiomas.org/',
    'ATBD: https://mexico.mapbiomas.org/wp-content/uploads/sites/2/2026/10/ATBD-General-MapBiomas-Mexico-Coleccion-1.0-1.pdf',
    'Tamariz et al. (2023): https://pmc.ncbi.nlm.nih.gov/articles/PMC9938696/',
    'SIAP: https://nube.agricultura.gob.mx/datosAbiertos/Agricola.php']
    (R/'RESUMEN_RESULTADOS_ES.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def run():
    allresults=registry();primary=main_results();source_figure();crop_figure();detection_figure();history_figure()
    validation=verify();note(primary,allresults)
    print('PRIMARY RESULTS\n'+primary.to_string(index=False),flush=True)
    print('COMPLETE',len(allresults),'contrasts; manuscript unchanged:',validation['paper_unchanged'],flush=True)
if __name__=='__main__':run()
