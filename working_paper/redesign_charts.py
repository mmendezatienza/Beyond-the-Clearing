"""Publication figures from saved estimates; this module never estimates models.

Legacy asset names are retained: figure4_drivers is manuscript Figure 3 and
figure3_robustness is manuscript Figure 4. All intervals are the original
state-clustered 95% confidence intervals, not score-bootstrap intervals.
"""
from pathlib import Path
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'analisis_municipal' / 'tercera_fase_publica'
FIGURES = ROOT / 'figures'
INK, MUTED = '#263638', '#5f7174'
COLORS = ['#276678', '#b05d3c']
MARKERS = ['o', 'D']
OUTCOMES = ['homicide', 'firearm']
LABELS = ['All homicides', 'Firearm homicides']


def style_axes(ax, limits, ticks, positions, labels):
    ax.set_xlim(*limits)
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:g}'))
    ax.set_yticks(positions, labels)
    ax.tick_params(axis='y', length=0, pad=9, labelcolor=INK)
    ax.tick_params(axis='x', length=3, width=.6, color='#aab8b8', pad=4,
                   labelcolor=MUTED)
    for side in ['top', 'left', 'right']:
        ax.spines[side].set_visible(False)
    ax.spines['bottom'].set_color('#c6d0cf')
    ax.spines['bottom'].set_linewidth(.6)
    ax.set_axisbelow(True)
    ax.grid(axis='x', color='#e5eae8', linewidth=.6)
    ax.axvline(0, color='#8c9b9c', linewidth=.9, linestyle=(0, (3, 3)), zorder=1)


def interval(ax, x, lo, hi, y, outcome):
    i = OUTCOMES.index(outcome)
    ax.errorbar(x, y, xerr=[[x-lo], [hi-x]], fmt=MARKERS[i],
                color=COLORS[i], markersize=4.7, markeredgewidth=.7,
                markeredgecolor='white', elinewidth=1.35, capsize=2.5,
                capthick=1, zorder=3)


def panel_heading(fig, x, y, letter, title, subtitle=None):
    fig.text(x, y, letter, fontsize=10.5, fontweight='bold', color=INK,
             va='top')
    fig.text(x+.035, y, title, fontsize=10, fontweight='bold', color=INK,
             va='top')
    if subtitle:
        fig.text(x+.035, y-.065, subtitle, fontsize=8.1, color=MUTED,
                 va='top')


def legend(fig, y=.98):
    handles = [Line2D([], [], marker=m, color=c, linewidth=1.2,
                      markersize=4.7, markeredgecolor='white',
                      markeredgewidth=.7, label=label)
               for m, c, label in zip(MARKERS, COLORS, LABELS)]
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.53, y),
               ncol=2, frameon=False, handlelength=1.8, handletextpad=.6,
               columnspacing=2.3, borderaxespad=0, fontsize=8.5,
               labelcolor=INK)


def save(fig, stem):
    # A fixed canvas keeps typography and panel placement identical in all formats.
    for ext in ['png', 'pdf', 'svg']:
        fig.savefig(FIGURES / f'{stem}.{ext}', dpi=600, facecolor='white',
                    bbox_inches=None, metadata={'Creator': 'Matplotlib'})
    plt.close(fig)


def render_charts():
    FIGURES.mkdir(exist_ok=True)
    records = []
    plt.rcParams.update({
        'font.family': 'DejaVu Sans', 'font.size': 8.5,
        'axes.labelsize': 8.5, 'xtick.labelsize': 8.2,
        'ytick.labelsize': 8.5, 'pdf.fonttype': 42, 'ps.fonttype': 42,
        'svg.fonttype': 'none', 'savefig.bbox': None,
    })
    tables = {name: pd.read_csv(SOURCE / f'{name}.csv') for name in [
        'resultados_temporales_espaciales', 'espacial_validacion',
        'ponderacion_tendencias', 'motores_modelos']}
    r = tables['resultados_temporales_espaciales']
    v = tables['espacial_validacion']
    w = tables['ponderacion_tendencias']
    drivers = tables['motores_modelos']

    def estimate(table, model, term, outcome, figure, panel, scale=.1,
                 units='percent', source_outcome=None):
        rows = table[table.model.eq(model) & table.term.eq(term)
                     & table.outcome.eq(source_outcome or outcome)]
        if len(rows) != 1:
            raise ValueError(f'Expected one estimate: {model}, {term}, {outcome}')
        row = rows.iloc[0]
        if units == 'rate':
            values = scale * row[['beta', 'lo', 'hi']].to_numpy(dtype=float)
        else:
            values = 100 * np.expm1(scale * row[['beta', 'lo', 'hi']].to_numpy(dtype=float))
            if scale == .1:
                # Check transformed coefficients against the already saved effects.
                np.testing.assert_allclose(values, row[['effect_pct', 'lo_pct', 'hi_pct']].to_numpy(dtype=float), rtol=1e-10, atol=1e-10)
        records.append(dict(figure=figure, panel=panel, outcome=outcome,
                            model=model, term=term, increment_pp=scale,
                            units=units, estimate=values[0], lower=values[1],
                            upper=values[2], beta=row.beta, lo=row.lo, hi=row.hi))
        return values

    # Figure 2: identical scales for the same exposure increment in both panels.
    fig = plt.figure(figsize=(7.2, 3.15))
    legend(fig)
    panel_heading(fig, .035, .845, 'A', 'Local loss across periods',
                  'Common municipal sample')
    panel_heading(fig, .535, .845, 'B', 'Local and neighboring loss',
                  '2018–2025 · joint spatial model')
    axa = fig.add_axes([.15, .225, .31, .47])
    axb = fig.add_axes([.66, .225, .31, .47])
    for i, y in enumerate(OUTCOMES):
        for k, model in enumerate(['temporal_2011_2017', 'temporal_2018_2025', 'temporal_2011_2025']):
            values = estimate(r, model, 'loss_lag', y, 2, 'A')
            interval(axa, *values, k + (i-.5)*.23, y)
        for k, term in enumerate(['loss_lag', 'n_loss_lag']):
            values = estimate(r, 'spatial_2018_2025', term, y, 2, 'B')
            interval(axb, *values, .5+k + (i-.5)*.23, y)
    style_axes(axa, (-5, 10), [-5, 0, 5, 10], [0, 1, 2],
               ['2011–2017', '2018–2025', '2011–2025'])
    style_axes(axb, (-5, 10), [-5, 0, 5, 10], [.5, 1.5],
               ['Local loss', 'Neighbor loss'])
    for ax in [axa, axb]:
        ax.set_ylim(2.5, -.5)
    fig.text(.55, .065, 'Change in expected homicides (%)', ha='center',
             fontsize=9, color=INK)
    save(fig, 'figure2_main')

    # Figure 3: driver increments differ and are displayed immediately below titles.
    fig = plt.figure(figsize=(7.2, 2.65))
    panel_heading(fig, .035, .965, 'A', 'Permanent agriculture',
                  'Per +0.10 pp of loss')
    panel_heading(fig, .535, .965, 'B', 'Logging',
                  'Per +0.01 pp of loss')
    axes = [fig.add_axes([.175, .25, .285, .47]),
            fig.add_axes([.685, .25, .285, .47])]
    for ax, term, scale, panel in zip(axes, ['n_d1_lag', 'n_d4_lag'], [.1, .01], ['A', 'B']):
        for i, y in enumerate(OUTCOMES):
            values = estimate(drivers, 'drivers_spatial_recent', term, y,
                              3, panel, scale=scale)
            interval(ax, *values, i, y)
        style_axes(ax, (-.3, 8), [0, 2, 4, 6, 8], [0, 1], LABELS)
        ax.set_ylim(1.55, -.55)
    fig.text(.55, .055, 'Change in expected homicides (%)', ha='center',
             fontsize=9, color=INK)
    save(fig, 'figure4_drivers')

    # Figure 4: stacking panels gives long specification labels enough room.
    fig = plt.figure(figsize=(7.2, 4.3))
    legend(fig, y=.995)
    panel_heading(fig, .035, .91, 'A', 'PPML specifications')
    axa = fig.add_axes([.34, .505, .625, .335])
    choices = [(r, 'spatial_2018_2025', 'n_loss_lag'),
               (v, 'geography_recent', 'n_loss_lag'),
               (v, 'without_pandemic', 'n_loss_lag'),
               (w, 'equal_neighbour_mean', 'mean_n_loss_lag'),
               (w, 'neighbour_population_control', 'n_loss_lag')]
    for k, (table, model, term) in enumerate(choices):
        if k % 2 == 0:
            axa.axhspan(k-.47, k+.47, color='#f4f7f6', zorder=0)
        for i, y in enumerate(OUTCOMES):
            values = estimate(table, model, term, y, 4, 'A')
            interval(axa, *values, k + (i-.5)*.28, y)
    style_axes(axa, (-.5, 14), [0, 4, 8, 12], range(5), [
        'Baseline', 'Geographic restriction', 'Without 2020–2021',
        'Equal neighbor weights', 'Neighbor population control'])
    axa.set_ylim(4.6, -.6)
    axa.set_xlabel('Change in expected homicides (%)', labelpad=5, color=INK)
    panel_heading(fig, .035, .345, 'B', 'Linear rate models')
    axb = fig.add_axes([.34, .10, .625, .18])
    for k, (table, model) in enumerate([(v, 'spatial_rate_OLS'), (w, 'municipal_linear_trends')]):
        if k % 2 == 0:
            axb.axhspan(k-.43, k+.43, color='#f4f7f6', zorder=0)
        for i, y in enumerate(OUTCOMES):
            values = estimate(table, model, 'n_loss_lag', y, 4, 'B',
                              units='rate', source_outcome=y+'_rate')
            interval(axb, *values, k + (i-.5)*.28, y)
    style_axes(axb, (-.3, .9), [-.25, 0, .25, .5, .75], [0, 1],
               ['Fixed effects', 'Fixed effects and trends'])
    axb.set_ylim(1.55, -.55)
    axb.set_xlabel('Rate difference (deaths per 100,000/year)', labelpad=5, color=INK)
    save(fig, 'figure3_robustness')

    audit = pd.DataFrame(records)
    assert len(audit) == 28
    assert (audit.lower <= audit.estimate).all() and (audit.estimate <= audit.upper).all()
    bounds = {2: (-5, 10), 3: (-.3, 8)}
    for f, (lo, hi) in bounds.items():
        assert audit[audit.figure.eq(f)].lower.min() > lo
        assert audit[audit.figure.eq(f)].upper.max() < hi
    for panel, lo, hi in [('A', -.5, 14), ('B', -.3, .9)]:
        subset = audit[audit.figure.eq(4) & audit.panel.eq(panel)]
        assert subset.lower.min() > lo and subset.upper.max() < hi
    audit.to_csv(FIGURES / 'chart_estimates.csv', index=False)
    (FIGURES / 'chart_metadata.json').write_text(json.dumps({
        'estimates': len(audit), 'intervals': 'Original state-clustered 95% confidence intervals',
        'models_rerun': False, 'formats': ['600 dpi PNG', 'vector PDF', 'SVG'],
        'figure3_note': 'Agriculture and logging use different increments, explicitly labeled.',
    }, indent=2), encoding='utf-8')
    print('Figures 2–4 exported in PNG, PDF, and SVG. All 28 plotted estimates verified against saved coefficients.')


if __name__ == '__main__':
    render_charts()
