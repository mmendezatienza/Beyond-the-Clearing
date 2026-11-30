"""Publication-sized rendering of the approved saved exposure contrasts."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent;C=R.parent/'analisis_municipal/curiosity_causal_20261127'
def read(name):
    with (C/name).open(encoding='utf-8') as f:return list(csv.DictReader(f))
d=read('paired_models.csv');f=read('flexible_profile_models.csv')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#bcc5cb'})
fig,axs=plt.subplots(1,2,figsize=(8.6,4.5),sharex=True,sharey=True)
labels=['State–year','+ Historical\nprofiles × year','+ Municipal\nlinear trends','Pair–year','+ Municipal\nlinear trends']
models=[(d,'logging_2018_2025_stateyear'),(f,'logging_profile_year'),(f,'logging_profile_year_trends'),(d,'logging_2018_2025_pairyear'),(d,'logging_2018_2025_pairyear_trends')]
for ax,y,title in zip(axs,['homicide','firearm'],['All homicides','Firearm homicides']):
    for i,(data,model) in enumerate(models):
        r=next(a for a in data if a['model']==model and a['outcome']==y)
        point,lo,hi=[float(r[k]) for k in ['effect_pct','lo_pct','hi_pct']]
        color=['#28557a','#087f83','#087f83','#bb772a','#bb772a'][i]
        ax.errorbar(point,i,xerr=[[point-lo],[hi-point]],fmt='s' if i in [2,4] else 'o',color=color,capsize=3,lw=1.5,ms=5)
        ax.annotate(f'{point:+.2f}%',(point,i),xytext=(0,10),textcoords='offset points',ha='center',fontsize=10,color=color)
    ax.set_title(title,fontweight='bold',pad=16);ax.axvline(0,ls='--',lw=.9,color='#84939f')
    ax.set_yticks(range(5),labels);ax.tick_params(axis='y',length=0,pad=12)
    ax.set_ylim(4.5,-.65);ax.set_xlim(-4.6,8.6);ax.set_xticks([-4,0,4,8]);ax.grid(axis='x',alpha=.15)
fig.supxlabel('Difference in expected homicides (%)',fontsize=11,y=.025)
fig.subplots_adjust(left=.26,right=.985,top=.88,bottom=.15,wspace=.18)
for ext in ['png','svg','pdf']:fig.savefig(R/'figures'/('figure3_regional_comparisons.'+ext),dpi=300)
plt.close(fig)
