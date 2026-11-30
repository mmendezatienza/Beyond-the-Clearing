# Municipal panels and variable conventions

Each principal panel contains municipality–year observations. Identifiers `cvegeo` are five-character municipal codes; `state` groups municipalities for fixed effects and clustered inference; `year` is the observation year. Read `cvegeo` as text. The full column inventory is `docs/panel_columns.csv`.

| Variable or convention | Interpretation |
|---|---|
| `homicide`, `firearm` | Registered homicide deaths, all and firearm-related, as defined in the article |
| `population` | Municipal population exposure used in the count models |
| `land_area_ha` | Fixed municipal land area, hectares |
| `loss` | Non-fire tree-cover loss as percentage points of land area |
| `timber` | Non-fire loss in retrospective logging-setting cells, percentage points of land area |
| `other` | Complementary non-fire loss, same denominator |
| `burn`, `fire` | Tree-cover loss attributed to fire, same denominator |
| `n_` prefix | Combined-area-weighted exposure among queen-contiguous municipalities; excludes the municipality itself |
| `rook_` prefix | Exposure among shared-edge neighbors |
| `ring2_` prefix | Exposure among second-order neighbors, excluding immediate neighbors and the focal municipality |
| `_lag` suffix | Previous year's exposure |
| `mills2016`, `mill_present2016` | Listed January 2016 sawmilling/wood-preservation establishments and presence indicator |
| `forest2000_pct` | Baseline tree cover used in historical-profile comparisons |
| `_ha` suffix | Area in hectares; inspect the specific variable's source and aggregation |
| `raw_poppy_ha`, `raw_cannabis_ha` | Independently reconstructed original SEDENA eradication totals, merged by the cultivation program |
| `model`, `outcome`, `term` | Specification, dependent variable and coefficient identifiers in saved estimates |
| `beta`, `se` | Raw coefficient and conventional clustered standard error |
| `effect_scale`, `effect_pct` | Reported exposure increment and `100[exp(effect_scale × beta) − 1]` |
| `lo_pct`, `hi_pct` | Conventional clustered interval transformed to percentages |
| `score_p` | Restricted state-level score-bootstrap p-value |
| `bh_q`, `by_q` | Multiple-testing sensitivity within the recorded family; broader registers use additional labels |

Aggregate non-fire effects normally use +0.10 percentage points; logging-setting effects use +0.01. The cultivation table uses +0.1 percentage points. Do not compare coefficients or transformed effects without checking their increment and outcome. Counts, hectares and rate projections use different outcome scales. Confidence intervals and score p-values use different reference calculations.

Missing source coverage is not imputed as zero. Separation changes the model sample; the estimation-support and convergence outputs document the retained observations. The retrospective logging class describes a forest-loss setting, not an annual legal status or an identification of criminal actors.
