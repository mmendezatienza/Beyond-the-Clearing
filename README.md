# Beyond the Clearing: replication data and code

Replication materials for *Beyond the Clearing: Regional Associations between Forest Loss and Lethal Violence in Mexico*.

**Marco Méndez-Atienza** — Tecnologico de Monterrey, School of Social Sciences and Government, Mexico City, Mexico.  
**Job Garcia-Vara** — Universidad Panamericana, Facultad de Ingeniería, Mexico City, Mexico.

Replication package **1.0.0**, prepared 30 November 2026. Correspondence: marco.mendez@tec.mx.

## Download and verify

Clone this repository or select **Code → Download ZIP** on GitHub and extract it. All replication inputs and programs are included directly in the repository; no separate release download is required. Preserve the directory structure.

From the repository's root directory:

```sh
python tools/verify_release.py
python tools/export_reported_tables.py
```

These commands use the Python standard library. The first checks every file against SHA-256 checksums; the second exports the four main tables and fifteen appendix tables from the saved article assets. Neither command re-estimates models.

For estimation and figure generation, use Python 3.12 and the environment listed in `requirements.txt`. See [REPLICATION.md](REPLICATION.md) for commands and their inputs.

## What is included

- Derived municipal panels with forest loss, fire attribution, loss settings, homicide outcomes, population and spatial exposures.
- PPML estimation programs, state-level score inference, spatial and measurement diagnostics, saved estimates and convergence checks.
- Historical-profile and adjacent-pair comparisons, including alternative specifications and retained exploratory results.
- Cultivation diagnostics using integrated and independently reconstructed eradication records and annual land transitions.
- The reported table assets, current figures, figure-generation programs and municipal geometry used in the maps, stored as a lossless gzip file and reconstructed automatically by the figure wrapper.
- Source references, variable inventories and checksums.

The principal balanced panel covers 2,473 municipalities in 2011–2025; complete neighboring exposures leave 2,456. Estimation samples vary with the specification and separation checks. The cultivation diagnostic covers 2011–2022. Read municipal identifiers as strings to preserve leading zeros.

## Scope of replication

This release supports re-estimation from the derived municipal inputs. It does not rebuild every raw satellite extraction or original agency release from the internet. Large source rasters, third-party full texts and individual mortality records are not redistributed. Source-acquisition programs retained in the archive may require additional original inputs. The included geometry supports regeneration of the maps.

The study reports observational associations. The archive preserves null and sensitivity results alongside the reported estimates. Saved outputs allow inspection without rerunning the computationally intensive inference procedures. No models were refitted merely to package this release.

## Files and provenance

See [DATA_SOURCES.md](DATA_SOURCES.md), [DATA_DICTIONARY.md](DATA_DICTIONARY.md), [FILE_INVENTORY.csv](FILE_INVENTORY.csv) and `docs/panel_columns.csv`. The inventory distinguishes new release documentation from the previously frozen scientific files. `SHA256_MANIFEST.json` verifies the complete extracted release; `SOURCE_SNAPSHOT_MANIFEST.json` records the earlier anonymous estimation package. Historical analysis audits concern their original computation dates.

Source data retain their providers' terms and attribution requirements. This repository does not grant rights over third-party inputs. Cite the source products as well as this replication package when using the derived data.

## Citation

Méndez-Atienza, Marco, and Job Garcia-Vara (2026). *Beyond the Clearing: Replication Data and Code*. Version 1.0.0. GitHub. https://github.com/mmendezatienza/Beyond-the-Clearing. See `CITATION.cff`.
