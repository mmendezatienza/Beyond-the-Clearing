# Reproducing the analysis

Work in a copy of the repository: estimation programs write their outputs beside the corresponding scripts. Preserve the original checkout to compare checksums and results.

## Environment

Use Python 3.12. `requirements.txt` records the installed versions used in the analysis environment. Raw-data acquisition tools can require additional packages or agency inputs; they are not part of the minimum estimation workflow. The main programs use NumPy, pandas, SciPy and threadpoolctl; the independent solver check also uses statsmodels. Maps use geopandas, shapely and pyproj; plots use matplotlib; adjacent matching uses networkx.

## Inspect saved results

Run `python tools/verify_release.py` and `python tools/export_reported_tables.py`. The exported CSV tables go to `reported_tables/`. `working_paper/paper_assets_final.json` contains the exact published-table text, reported values and notes. The saved estimates retain greater numerical precision than the rounded tables.

## Main and robustness models

```sh
python analisis_municipal/cuarta_fase_diagnosticos/verify_engine.py
python analisis_municipal/quinta_fase_articulo/temporal.py
python analisis_municipal/quinta_fase_articulo/aligned_main.py
python analisis_municipal/quinta_fase_articulo/aligned_main.py --context
python analisis_municipal/quinta_fase_articulo/aligned_checks.py
python analisis_municipal/quinta_fase_articulo/aligned_checks.py --recording
python analisis_municipal/quinta_fase_articulo/aligned_checks.py --influence
python analisis_municipal/quinta_fase_articulo/shape_contrasts.py
python analisis_municipal/quinta_fase_articulo/reverse_logging.py
python analisis_municipal/quinta_fase_articulo/finalize.py
```

The derived `aligned_panel_2011_2025.csv.gz` is supplied. Rebuilding it from the other enclosed municipal inputs is optional: `python analisis_municipal/quinta_fase_articulo/aligned_panel.py`.

The custom PPML estimator absorbs municipal and state-year effects and, where specified, municipal trends. It checks separation and both structural and nuisance convergence. Restricted score inference uses 19,999 state-level sign draws. Some full runs, especially trends, influence checks and bootstraps, can take substantial time. The small independent GLM check uses simulated validation data; it is not a new specification of the research question.

## Historical controls and adjacent pairs

```sh
python analisis_municipal/curiosity_causal_20261127/paired_comparisons.py
python analisis_municipal/curiosity_causal_20261127/flexible_observational.py
```

The archived `municipal_pairs.csv` and `paired_panel.csv.gz` preserve the original matching. Consult the program entry point before rebuilding matching if exact replication of the frozen comparison is required; software versions and tie-breaking can affect alternative reconstructed matchings.

## Cultivation diagnostic

```sh
python analisis_municipal/cultivos_ilicitos_20261127/official_crop_models.py
python analisis_municipal/cultivos_ilicitos_20261127/crop_transition_models.py
```

These programs use the enclosed derived analysis panel and independent SEDENA grid. Appendix G reports eight principal contrasts, extracted from the broader retained outputs. Recorded eradication combines cultivation and enforcement; a zero does not establish absence of cultivation. Source-extraction scripts require the original agency workbooks or satellite inputs, which are obtained from their providers.

## Figures

```sh
python tools/reproduce_figures.py
```

The wrapper first reconstructs the municipal GeoPackage from its lossless gzip copy and verifies the reconstructed checksum. The uncompressed GeoPackage is ignored by Git. This regenerates the four current figures from saved estimates and municipal geography, without re-estimation. Some original plotting scripts retain earlier figure filenames; the wrapper copies the recording-support graphic to the current Figure 4 name. Figure captions are in `working_paper/paper_assets_final.json`.

## Validation status

Release packaging checks verify file hashes, parse the retained programs, inspect the principal panels and export all reported tables. Earlier numerical validation and convergence reports are enclosed. Full model estimation is not automatically rerun by packaging or by opening the repository. This distinction separates release integrity checks from numerical re-estimation.
