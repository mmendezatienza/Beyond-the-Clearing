# Beyond the Clearing

Replication materials for **Beyond the Clearing: Regional Associations between Forest Loss and Lethal Violence in Mexico**.

Marco Méndez-Atienza — Tecnologico de Monterrey, School of Social Sciences and Government.  
Job Garcia-Vara — Universidad Panamericana, Facultad de Ingeniería.  
Correspondence: marco.mendez@tec.mx.

## Contents

- `analisis_municipal/`: prepared municipal data and estimation code for the reported models and robustness checks. Original folder names are retained because the programs resolve their inputs relative to these folders.
- `tables/`: the four main tables and fifteen appendix tables, in CSV format.
- `figures/`: the four article figures, in PDF format.
- `working_paper/`: programs that draw the figures from saved estimates.

## Run

Use Python 3.12. From the repository root:

```sh
python -m pip install -r requirements.txt
python replicate.py main
python replicate.py spatial
python replicate.py cultivation
python replicate.py figures
```

Each command can be run separately. `main` estimates the historical, logging-setting, processing, geographic, recording and reverse-direction models; `spatial` estimates the adjacent-pair and historical-profile comparisons; `cultivation` estimates the eradication checks. These programs write unrounded estimates beside the corresponding scripts. `tables/` contains the formatted tables reported in the article. Figure generation uses saved coefficient outputs and does not require refitting all models first. State-level score inference uses 19,999 draws, so full estimation can take substantial time.

The prepared panels preserve five-digit municipality identifiers (`cvegeo`), which should be read as strings. The balanced spatial panel covers 2,456 municipalities in 2011–2025; the wider temporal universe contains 2,473. Estimation samples vary with the specification and separation checks. Cultivation comparisons cover 2011–2022. Loss measures are percentage points of fixed land area; `n_` denotes neighboring exposure and `_lag` the previous year. The compressed municipal geometry is unpacked automatically when needed.

## Sources

The panels combine [Hansen Global Forest Change](https://glad.earthengine.app/view/global-forest-change), [GLAD fire attribution](https://glad.umd.edu/dataset/landsat-based-forest-loss-due-fire), [WRI forest-loss drivers](https://datasets.wri.org/datasets/dominant-drivers-of-tree-cover-loss-at-1km), [INEGI mortality records](https://www.inegi.org.mx/programas/mortalidad/), [SESNSP](https://www.gob.mx/sesnsp/acciones-y-programas/datos-abiertos-de-incidencia-delictiva), [CONAPO](https://www.gob.mx/conapo), the [January 2016 DENUE directory](https://www.inegi.org.mx/rnm/index.php/catalog/335), [SEDENA records distributed by MUCD](https://datosabiertosdrogas.mucd.org.mx/descarga), [MapBiomas México](https://mexico.mapbiomas.org/descargas/mapas-de-la-coleccion/) and [SIAP](https://nube.agricultura.gob.mx/datosAbiertos/Agricola.php). Product versions and harmonization are described in the article and appendices.

Replication starts from the prepared municipal panels. Large source rasters, individual mortality records, internal audits and the broader exploratory work are not included. Original inputs retain their providers' terms. The estimates describe observational associations; mapped logging settings do not identify illegal harvesting or criminal actors.
