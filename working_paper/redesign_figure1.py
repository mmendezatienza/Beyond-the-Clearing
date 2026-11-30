"""Publication figure from the unchanged municipal data and quantile cut points."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from pyproj import Transformer

ROOT=Path(__file__).resolve().parent
ANALYSIS=ROOT.parent/'analisis_municipal'
FIGURES=ROOT/'figures'
INK='#263638'
MUTED='#5f7174'
OUTSIDE='#d9dddf'

def load_sample():
    data=pd.read_csv(ANALYSIS/'tercera_fase_publica/panel_temporal_espacial_2010_2025.csv.gz',dtype={'cvegeo':str})
    required=['homicide','firearm','loss','loss_lag','fire_lag','n_loss_lag','n_fire_lag','n_homicide_rate10_lag','n_firearm_rate10_lag']
    sample=data[data.year.between(2011,2025)&data.population.gt(0)].dropna(subset=required)
    ids=sample.groupby('cvegeo').year.nunique()
    return sample[sample.cvegeo.isin(ids[ids.eq(15)].index)&sample.year.ge(2018)].copy()

def render_figure1(sample=None):
    if sample is None:sample=load_sample()
    assert sample.cvegeo.nunique()==2456 and len(sample)==19648
    means=sample.groupby('cvegeo').agg(loss=('loss','mean'),deaths=('homicide','sum'),personyears=('population','sum'))
    means['rate']=1e5*means.deaths/means.personyears
    geometry=gpd.read_file(ANALYSIS/'segunda_fase/municipios_2025.gpkg')
    geometry.cvegeo=geometry.cvegeo.astype(str).str.zfill(5)
    geo=geometry.merge(means,on='cvegeo',how='left').to_crs(6372)
    states=geo.dissolve(by='cve_ent')
    country=geo.dissolve()
    xmin,ymin,xmax,ymax=geo.total_bounds
    width=xmax-xmin;height=ymax-ymin
    extent=(xmin-.025*width,xmax+.025*width,ymin-.035*height,ymax+.035*height)
    # At this figure scale, 300 m is well below one printed pixel; simplify only drawing paths.
    display=geo.copy();display.geometry=display.geometry.simplify(300,preserve_topology=True)
    states.geometry=states.geometry.simplify(300,preserve_topology=True)
    country.geometry=country.geometry.simplify(300,preserve_topology=True)
    transform=Transformer.from_crs(4326,6372,always_xy=True)
    colors={
        'loss':['#e5f1eb','#a9cfbf','#559d87','#165c4b'],
        'rate':['#fff0d9','#f0c597','#dc945f','#b45e3d','#713326'],
    }
    entries=[]
    with plt.rc_context({'font.family':'DejaVu Sans','font.size':8,'text.color':INK,
        'svg.fonttype':'none','pdf.fonttype':42,'axes.linewidth':.4}):
        fig=plt.figure(figsize=(7.2,3.8),facecolor='white')
        maps=[fig.add_axes([.025,.235,.46,.635]),fig.add_axes([.515,.235,.46,.635])]
        for k,(ax,variable,title,unit) in enumerate(zip(maps,['loss','rate'],
            ['Non-fire tree-cover loss','Homicide rate'],
            ['Percentage points of municipal land','Deaths per 100,000 person-years'])):
            left=.035+.49*k
            fig.text(left,.958,'AB'[k],fontsize=10.5,fontweight='bold',va='top',color=INK)
            fig.text(left+.034,.958,title,fontsize=10.5,fontweight='bold',va='top',color=INK)
            fig.text(left+.034,.902,'2018–2025',fontsize=8.0,va='top',color=MUTED)
            cuts=np.unique(np.quantile(means[variable],[0,.2,.4,.6,.8,1]))
            palette=colors[variable]
            assert len(palette)==len(cuts)-1
            values=geo[variable]
            bins=np.digitize(values,cuts[1:-1])
            fills=[palette[int(b)] if pd.notna(value) else OUTSIDE for b,value in zip(bins,values)]
            # White municipal boundaries provide detail without competing with the state outlines.
            display.plot(ax=ax,color=fills,edgecolor='white',linewidth=.035,zorder=2,rasterized=False)
            states.boundary.plot(ax=ax,color='#77827d',linewidth=.25,zorder=3)
            country.boundary.plot(ax=ax,color='#697672',linewidth=.36,zorder=4)
            ax.set_xlim(extent[:2]);ax.set_ylim(extent[2:]);ax.set_aspect('equal');ax.set_axis_off()

            # Ocean labels sit in open water; north direction is projected from geographic north.
            for label,lon,lat,rotation in [('Pacific Ocean',-109,18.6,-16),('Gulf of Mexico',-91,25.0,0)]:
                x,y=transform.transform(lon,lat)
                ax.text(x,y,label,ha='center',va='center',fontsize=6.5,fontstyle='italic',
                    color='#849596',rotation=rotation,zorder=5)
            nx,ny=transform.transform(-88,28)
            tx,ty=transform.transform(-88,29.5)
            ax.annotate('',xy=(tx,ty),xytext=(nx,ny),
                arrowprops={'arrowstyle':'-|>','color':INK,'linewidth':.7,'mutation_scale':8},zorder=5)
            ax.text(tx,ty+55000,'N',ha='center',va='bottom',fontsize=7.0,color=INK,zorder=5)

            # Identical extents and projection give both panels the same spatial scale.
            if k==0:
                sx=xmin+.075*width;sy=ymin+.04*height;barheight=23000
                for j,color in enumerate([INK,'white']):
                    ax.add_patch(Rectangle((sx+j*250000,sy),250000,barheight,
                        facecolor=color,edgecolor=INK,linewidth=.4,zorder=6))
                ax.text(sx,sy-40000,'0',fontsize=7.0,ha='center',va='top',color=MUTED)
                ax.text(sx+500000,sy-40000,'500 km',fontsize=7.0,ha='center',va='top',color=MUTED)

            # Discrete, equal-width swatches encode the same classes as the original map.
            legend=fig.add_axes([left,.075,.425,.105]);legend.set_xlim(0,1);legend.set_ylim(0,1);legend.set_axis_off()
            legend.text(0,1.32,unit,fontsize=8.0,color=MUTED,ha='left',va='bottom')
            n=len(palette)
            for j,color in enumerate(palette):
                legend.add_patch(Rectangle((j/n,.48),1/n,.29,facecolor=color,edgecolor='white',linewidth=.7))
            for j,cut in enumerate(cuts):
                label=f'{cut:.4f}' if variable=='loss' and cut else f'{cut:.1f}' if variable=='rate' and cut else '0'
                legend.text(j/n,.23,label,fontsize=7.8,ha='left' if j==0 else 'right' if j==n else 'center',va='top',color=INK)
            entries.append({'variable':variable,'cut_points':cuts.tolist(),'colors':palette})

        fig.patches.append(Rectangle((.366,.02),.017,.022,transform=fig.transFigure,
            facecolor=OUTSIDE,edgecolor='#bcc4c6',linewidth=.35))
        fig.text(.391,.031,'Outside analytical sample',fontsize=7.6,color=MUTED,va='center')
        FIGURES.mkdir(exist_ok=True)
        for suffix,options in [('png',{'dpi':600}),('pdf',{}),('svg',{})]:
            fig.savefig(FIGURES/f'figure1_maps.{suffix}',facecolor='white',**options)
        plt.close(fig)

    means.to_csv(FIGURES/'figure1_municipal_values.csv')
    metadata={'municipalities':len(means),'municipality_years':len(sample),'years':[2018,2025],
        'projection':'EPSG:6372','drawing_path_simplification_metres':300,
        'classification':'Original sample quantile cuts with tied zero-loss cuts merged',
        'missing_municipalities':int(geo.loss.isna().sum()),'panels':entries}
    (FIGURES/'figure1_map_metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(metadata,ensure_ascii=True))

if __name__=='__main__':render_figure1()
