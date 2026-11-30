"""Focused article figures, generated only from saved and audited estimates."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from redesign_charts import INK,interval,style_axes,panel_heading,legend,save,OUTCOMES

R=Path(__file__).resolve().parent
S=R.parent/'analisis_municipal';Q=S/'cuarta_fase_diagnosticos';F=S/'quinta_fase_articulo'
records=[]


def find(d,model,y,term=None):
    a=d[d.model.eq(model)&d.outcome.eq(y)]
    if term is not None:a=a[a.term.eq(term)]
    assert len(a)==1,(model,y,term)
    return a.iloc[0]


def draw(ax,r,k,y,fig,panel,scale):
    interval(ax,r.effect_pct,r.lo_pct,r.hi_pct,k+(OUTCOMES.index(y)-.5)*.25,y)
    records.append(dict(figure=fig,panel=panel,model=r.model,outcome=r.outcome,term=r.term,
        scale=scale,estimate=float(r.effect_pct),lower=float(r.lo_pct),upper=float(r.hi_pct)))


def render():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,
        'axes.labelsize':8.5,'xtick.labelsize':8.2,'ytick.labelsize':8.5,
        'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','savefig.bbox':None})
    history=pd.read_csv(F/'temporal_models.csv')
    trend=pd.read_csv(Q/'trend_models.csv')
    timber=pd.read_csv(F/'aligned_main.csv')
    fig=plt.figure(figsize=(7.2,3.55));legend(fig,y=.995)
    panel_heading(fig,.035,.865,'A','All non-fire loss','+0.1 percentage points of neighboring territory')
    panel_heading(fig,.535,.865,'B','Non-fire loss in logging settings','+0.01 percentage points of neighboring territory')
    axes=[fig.add_axes([.195,.22,.29,.46]),fig.add_axes([.695,.22,.29,.46])]
    labels=['2011–2017','2018–2025','2011–2025','2018–2025\nwith local trends']
    for k in range(4):
        for ax in axes:
            if k%2==0:ax.axhspan(k-.45,k+.45,color='#f3f7f5',zorder=0)
        for y in OUTCOMES:
            if k<3:
                period=['2011_2017','2018_2025','2011_2025'][k]
                r=find(history,'nonfire_'+period,y)
            else:r=find(trend,'municipal_logmean_trends',y,'n_loss_lag')
            draw(axes[0],r,k,y,2,'A',.1)
            model=['aligned_2011_2017','aligned_2018_2025','aligned_2011_2025','aligned_2018_2025_trends'][k]
            draw(axes[1],find(timber,model,y),k,y,2,'B',.01)
    style_axes(axes[0],(-12,11),[-10,-5,0,5,10],range(4),labels)
    style_axes(axes[1],(-13,7),[-10,-5,0,5],range(4),labels)
    for ax in axes:ax.set_ylim(3.7,-.65)
    fig.text(.55,.065,'Difference in expected homicides (%)',ha='center',fontsize=9,color=INK)
    save(fig,'figure2_regional_history')

    aggregate=pd.read_csv(Q/'location_models.csv');setting=pd.read_csv(F/'aligned_recording.csv')
    fig=plt.figure(figsize=(7.2,3.7));legend(fig,y=.995)
    panel_heading(fig,.035,.86,'A','All non-fire loss','+0.1 percentage points of neighboring territory')
    panel_heading(fig,.535,.86,'B','Non-fire loss in logging settings','+0.01 percentage points of neighboring territory')
    axes=[fig.add_axes([.175,.205,.31,.48]),fig.add_axes([.675,.205,.31,.48])]
    labels=['All records','Located','Unpaired','≥80% pairable','≥90% pairable']
    for k in range(5):
        for ax in axes:
            if k%2==0:ax.axhspan(k-.44,k+.44,color='#f3f7f5',zorder=0)
            if k==2:ax.axhline(2.5,color='#ced8d5',linewidth=.8)
        for y in OUTCOMES:
            if k<3:
                prefix=['all','located','unpaired'][k]
                a=find(aggregate,'shared_category_support',prefix+'_'+y,'n_loss_lag')
                b=find(setting,'aligned_shared_support',prefix+'_'+y,'n_timber_lag')
            else:
                threshold=[80,90][k-3]
                a=find(aggregate,f'coverage{threshold}_eligible20','all_'+y,'n_loss_lag')
                b=find(setting,f'aligned_coverage{threshold}','all_'+y,'n_timber_lag')
            draw(axes[0],a,k,y,3,'A',.1);draw(axes[1],b,k,y,3,'B',.01)
    style_axes(axes[0],(-10.5,25),[-10,0,10,20],range(5),labels)
    style_axes(axes[1],(-10.5,30),[-10,0,10,20,30],range(5),labels)
    for ax in axes:ax.set_ylim(4.65,-.6)
    fig.text(.55,.055,'Difference in expected homicides (%)',ha='center',fontsize=9,color=INK)
    save(fig,'figure3_recording_support')
    audit=pd.DataFrame(records)
    for (i,panel),a in audit.groupby(['figure','panel']):
        limits={(2,'A'):(-12,11),(2,'B'):(-13,7),(3,'A'):(-10.5,25),(3,'B'):(-10.5,30)}[(i,panel)]
        assert a.lower.min()>=limits[0] and a.upper.max()<=limits[1],(i,panel,a.lower.min(),a.upper.max())
    audit.to_csv(R/'figures/final_chart_estimates.csv',index=False)
    (R/'figures/final_chart_metadata.json').write_text(json.dumps(dict(estimates=len(audit),
        intervals='State-clustered 95% confidence intervals; restricted score p-values reported separately',
        figures=[2,3],formats=['600 dpi PNG','vector PDF','SVG']),indent=2),encoding='utf-8')
    print('FINAL FIGURES',len(audit),'estimates; no interval clipped')


if __name__=='__main__':render()
