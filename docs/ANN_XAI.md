# ANN challenger and Explainable AI (XAI)

## What this adds

AI-AMR now has an optional native-Python experiment that fits a compact tabular artificial neural network (ANN / scikit-learn MLP) as a **challenger** to the model already selected by the normal pipeline. It also generates:

1. **SHAP** — exact empirical interventional Shapley contributions, grouped by antibiotic. Global mean absolute values show broad model reliance; signed local values explain individual held-out predictions.
2. **LIME** — a weighted local linear surrogate for an individual prediction. Its coefficients approximate the model near that isolate.
3. **Feature importance** — grouped permutation importance, measured as the increase in held-out log loss after permuting an antibiotic's complete feature group.
4. **Grad-CAM** — not implemented because the ANN uses tabular AST features, not medical images or a convolutional network. Grad-CAM should only be added with a separate image model.

The normal baseline run, selected model and browser workflow are not changed. ANN results are never automatically promoted.

## Run it

First create a normal completed native run:

```bash
python -m amr_discovery run \
  --data data/raw/ncbi_kp_human/observations.csv \
  --config configs/public_source_holdout.json \
  --out results/BASELINE_RUN
```

Then run the ANN challenger into a **new** output folder:

```bash
python scripts/run_ann_xai.py \
  --run results/BASELINE_RUN \
  --out results/BASELINE_RUN/ann_xai
```

Optional controls:

```bash
python scripts/run_ann_xai.py --run results/BASELINE_RUN --out results/BASELINE_RUN/ann_xai --seed 42 --max-explanations 20
```

No additional package is required beyond the existing scikit-learn, pandas, numpy and joblib dependencies.

## Data and evaluation gates

- The ANN requires at least **30 measured isolates per class in training**, and at least **5 per class** in calibration and test.
- Patient/duplicate groups must remain disjoint across all three partitions.
- Only the prespecified, measured predictor antibiotics are used. The target antibiotic remains excluded.
- Missing values remain missing in the source cohort; the model's documented imputer is fitted on training data only.
- Calibration and the resistance threshold are fitted using the existing calibration partition only.
- The ANN is evaluated on the run's existing test partition. Since that partition may already have been inspected for the baseline, this is a descriptive paired comparison, **not independent confirmation** and not a valid basis for choosing a production winner.
- If a gate fails, the script exits with a clear blocked reason. It does not alter or delete the baseline run.
- Exact grouped SHAP is capped at eight predictor antibiotics to keep the calculation tractable.

## Output files

| File | Contents |
|---|---|
| `ann_xai_metrics.json` | ANN and baseline test metrics, model settings, gates and limitations |
| `ann_xai_model.joblib` | Experimental ANN and calibration artifact |
| `ann_xai_shap_global.csv` | Mean absolute grouped SHAP values |
| `ann_xai_shap_local.csv` | Signed per-isolate grouped SHAP values and additivity check |
| `ann_xai_lime_local.csv` | Local surrogate coefficients and local R-squared |
| `ann_xai_permutation_importance.csv` | Grouped permutation reliance |
| `ann_xai_report.md` | Human-readable summary and interpretation limits |

## How to read the explanations

- A positive SHAP value moves the ANN's estimated resistance probability upward relative to the empirical training background; a negative value moves it downward.
- The global SHAP ranking describes which antibiotic groups the fitted ANN relies on most across the explained isolates. It does not show which antibiotics biologically cause resistance.
- LIME coefficients describe a local approximation and can be unstable when predictors are correlated or the local surrogate fits poorly. Check `local_r2`.
- Permutation importance can be affected by correlated antibiotics: when two predictors carry similar information, permuting one may understate their shared reliance.
- None of these explanations establish causal mechanisms, clinical suitability or transportability to another hospital, country or laboratory.

## Scientific boundary

The ANN is an experimental comparison, not a replacement for the selected baseline. The project must not claim ANN superiority from the reused test partition. A future model promotion requires a prespecified comparison on fresh, independent, sufficiently powered data with the same provenance, isolate-group and laboratory-comparability controls. Unlabelled observations remain outside supervised training and accuracy calculations.
