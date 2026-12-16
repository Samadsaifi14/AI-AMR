"""Experimental ANN challenger and grouped model explanations for an existing AMR run."""
from __future__ import annotations
from itertools import combinations
from math import factorial
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import log_loss
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .data import IntegrityError
from .modeling import ResearchModel, logit, metrics, threshold_for_sensitivity

MIN_TRAIN_PER_CLASS = 30
MIN_CALIBRATION_PER_CLASS = 5
MIN_TEST_PER_CLASS = 5
MAX_EXPLAINED_DRUGS = 8


def _probability(estimator, calibrator, frame):
    raw = estimator.predict_proba(frame)[:, 1]
    return calibrator.predict_proba(logit(raw))[:, 1]


def _groups(columns, drugs):
    result = {drug: [c for c in columns if c.startswith(drug + "__")] for drug in drugs}
    result = {drug: cols for drug, cols in result.items() if cols}
    if not result:
        raise IntegrityError("No measured predictor columns are available for ANN/XAI.")
    if len(result) > MAX_EXPLAINED_DRUGS:
        raise IntegrityError("Exact grouped SHAP supports at most 8 antibiotics; prespecify a smaller panel.")
    return result


def grouped_shapley_values(predict, row, background, groups):
    """Exact empirical interventional Shapley values over grouped drug features."""
    names = list(groups)
    m = len(names)
    if not m:
        raise IntegrityError("At least one feature group is required.")
    background = background.reset_index(drop=True)
    row = row.iloc[0]
    coalition_values = {}
    for size in range(m + 1):
        for subset in combinations(range(m), size):
            hybrid = background.copy()
            for index in subset:
                hybrid.loc[:, groups[names[index]]] = row[groups[names[index]]].to_numpy()
            coalition_values[frozenset(subset)] = float(np.mean(predict(hybrid)))
    contributions = {}
    for i, name in enumerate(names):
        value = 0.0
        others = [j for j in range(m) if j != i]
        for size in range(m):
            weight = factorial(size) * factorial(m-size-1) / factorial(m)
            for subset in combinations(others, size):
                value += weight * (coalition_values[frozenset((*subset, i))] -
                                   coalition_values[frozenset(subset)])
        contributions[name] = float(value)
    return float(coalition_values[frozenset()]), contributions


def lime_local_explanation(predict, row, background, groups, seed=42, samples=400):
    """Weighted local linear surrogate using empirical drug-group replacements."""
    names = list(groups)
    rng = np.random.default_rng(seed)
    background = background.reset_index(drop=True)
    n = max(int(samples), 100)
    indicators = np.zeros((n, len(names)), dtype=float)
    hybrids = []
    original = row.iloc[0]
    for k in range(n):
        hybrid = pd.DataFrame([original.copy()])
        for j, name in enumerate(names):
            keep = k == 0 or bool(rng.integers(0, 2))
            indicators[k, j] = float(keep)
            if not keep:
                source = background.iloc[int(rng.integers(0, len(background)))]
                hybrid.loc[:, groups[name]] = source[groups[name]].to_numpy()
        hybrids.append(hybrid)
    target = np.asarray(predict(pd.concat(hybrids, ignore_index=True)), dtype=float)
    distance = np.sqrt(np.mean((1.0-indicators)**2, axis=1))
    weights = np.exp(-(distance**2)/(0.25**2))
    surrogate = Ridge(alpha=1.0).fit(indicators, target, sample_weight=weights)
    return {"intercept": float(surrogate.intercept_),
            "local_r2": float(surrogate.score(indicators, target, sample_weight=weights)),
            "coefficients": {n: float(v) for n, v in zip(names, surrogate.coef_)},
            "note": "Local approximation, not a causal effect."}


def run_ann_xai(run_dir, output_dir, seed=42, max_explanations=20):
    run, out = Path(run_dir).resolve(), Path(output_dir).resolve()
    if not run.is_dir():
        raise IntegrityError(f"Run directory does not exist: {run}")
    if out.exists():
        raise IntegrityError(f"Output already exists; choose a new directory: {out}")
    required = ["cohort_with_splits.csv", "configuration.json", "research_model.joblib"]
    missing = [x for x in required if not (run/x).is_file()]
    if missing:
        raise IntegrityError("Completed baseline run required; missing " + ", ".join(missing))
    cfg = json.loads((run/"configuration.json").read_text(encoding="utf-8"))
    cohort = pd.read_csv(run/"cohort_with_splits.csv")
    if "partition" not in cohort or not {"train", "calibration", "test"} <= set(cohort.partition):
        raise IntegrityError("Frozen train/calibration/test partitions are required.")
    train, cal, test = [cohort.loc[cohort.partition.eq(p)].copy()
                        for p in ("train", "calibration", "test")]
    for frame, minimum, label in [(train, MIN_TRAIN_PER_CLASS, "training"),
                                  (cal, MIN_CALIBRATION_PER_CLASS, "calibration"),
                                  (test, MIN_TEST_PER_CLASS, "test")]:
        counts = frame.y.value_counts()
        if set(counts.index) != {0, 1} or int(counts.min()) < minimum:
            raise IntegrityError(f"ANN {label} needs at least {minimum} measured isolates per class; found {counts.to_dict()}. Baseline remains unchanged.")
    if any(set(a.group_id) & set(b.group_id) for a,b in [(train,cal),(train,test),(cal,test)]):
        raise IntegrityError("Patient/duplicate groups overlap across frozen partitions.")
    baseline = joblib.load(run/"research_model.joblib")
    if not isinstance(baseline, ResearchModel):
        raise IntegrityError("Unsupported saved baseline model artifact.")
    drugs = list(cfg.get("features", []))
    selection_path = run/"feature_selection.json"
    if selection_path.is_file():
        drugs = json.loads(selection_path.read_text(encoding="utf-8")).get("selected_drugs", drugs)
    suffixes = (["S","I","R","SDD","missing"] if cfg.get("representation") == "categorical_ast"
                else ["log2_bound","left_censored","right_censored","strict_bound","missing"])
    columns = [f"{d}__{s}" for d in drugs for s in suffixes if f"{d}__{s}" in train]
    groups = _groups(columns, drugs)
    columns = [c for d in groups for c in groups[d]]
    if any(not set(columns) <= set(f.columns) for f in (train,cal,test)):
        raise IntegrityError("Selected predictors are absent from a frozen partition.")
    if not np.isin(train.y, [0,1]).all():
        raise IntegrityError("ANN requires measured binary resistance labels.")
    out.mkdir(parents=True, exist_ok=False)
    estimator = Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value=0, keep_empty_features=True)),
        ("scale", StandardScaler()),
        ("ann", MLPClassifier(hidden_layer_sizes=(16,8), activation="relu", solver="adam",
                              alpha=0.05, learning_rate_init=0.001, max_iter=500,
                              early_stopping=False, random_state=seed, tol=1e-4)),
    ])
    estimator.fit(train[columns], train.y.astype(int))
    cal_raw = estimator.predict_proba(cal[columns])[:,1]
    calibrator = LogisticRegression(C=1.0, max_iter=1000).fit(logit(cal_raw), cal.y.astype(int))
    cal_prob = calibrator.predict_proba(logit(cal_raw))[:,1]
    threshold = threshold_for_sensitivity(cal.y.astype(int), cal_prob, cfg.get("sensitivity_target",0.95))
    ann_prob = _probability(estimator, calibrator, test[columns])
    ann_metrics = metrics(test.y.astype(int), ann_prob, threshold)
    base_prob = baseline.predict_proba(test)
    base_metrics = metrics(test.y.astype(int), base_prob, getattr(baseline,"threshold",0.5))
    ann_metrics.update(threshold_source="calibration_partition_only", clinical_validation=False,
                       model_promotion=False)
    background = train[columns].sample(n=min(25,len(train)), random_state=seed).reset_index(drop=True)
    def predict_matrix(matrix):
        return _probability(estimator, calibrator, matrix[columns])
    local_rows, lime_rows, abs_shap = [], [], {d: [] for d in groups}
    for idx, (_, sample) in enumerate(test.head(max(1,min(int(max_explanations),len(test)))).iterrows()):
        row = sample[columns].to_frame().T
        expected, phi = grouped_shapley_values(predict_matrix,row,background,groups)
        prediction = float(predict_matrix(row)[0])
        local_rows.append({"isolate_id":sample.get("isolate_id",str(idx)),
                           "background_expected_probability":expected,
                           "predicted_probability":prediction,
                           **{f"shap_{k}":v for k,v in phi.items()},
                           "shap_sum_check":expected+sum(phi.values())})
        for name,value in phi.items():
            abs_shap[name].append(abs(value))
        lime = lime_local_explanation(predict_matrix,row,background,groups,seed+idx)
        lime_rows.append({"isolate_id":sample.get("isolate_id",str(idx)),
                          "predicted_probability":prediction,"local_r2":lime["local_r2"],
                          **{f"lime_{k}":v for k,v in lime["coefficients"].items()}})
    global_rows = [{"drug":d,"mean_absolute_shap":float(np.mean(v)),
                    "explained_isolates":len(v),
                    "method":"exact empirical interventional grouped Shapley"}
                   for d,v in abs_shap.items()]
    pd.DataFrame(global_rows).sort_values("mean_absolute_shap",ascending=False).to_csv(out/"ann_xai_shap_global.csv",index=False)
    pd.DataFrame(local_rows).to_csv(out/"ann_xai_shap_local.csv",index=False)
    pd.DataFrame(lime_rows).to_csv(out/"ann_xai_lime_local.csv",index=False)
    rng = np.random.default_rng(seed)
    base_loss = log_loss(test.y,ann_prob,labels=[0,1])
    perm_rows = []
    for drug,cols in groups.items():
        losses=[]
        for _ in range(10):
            altered=test[columns].copy()
            altered.loc[:,cols]=altered[cols].to_numpy()[rng.permutation(len(altered))]
            losses.append(log_loss(test.y,predict_matrix(altered),labels=[0,1])-base_loss)
        perm_rows.append({"drug":drug,"mean_log_loss_increase":float(np.mean(losses)),
                          "repeat_sd":float(np.std(losses)),
                          "meaning":"test-set predictive reliance; not causal importance"})
    pd.DataFrame(perm_rows).sort_values("mean_log_loss_increase",ascending=False).to_csv(out/"ann_xai_permutation_importance.csv",index=False)
    result = {
        "schema_version":1,"status":"EXPERIMENTAL_CHALLENGER_NOT_PROMOTED",
        "target":cfg.get("target"),"representation":cfg.get("representation","mic"),
        "predictor_drugs":list(groups),
        "partitions":{"train":len(train),"calibration":len(cal),"test":len(test),"group_overlap":False},
        "ann":{"architecture":"MLPClassifier(16, 8)","alpha":0.05,"max_iter":500,
               "iterations":int(estimator.named_steps["ann"].n_iter_),
               "converged":bool(estimator.named_steps["ann"].n_iter_ < 500),
               "threshold":float(threshold)},
        "ann_test_metrics":ann_metrics,"baseline_model":baseline.name,
        "baseline_test_metrics":base_metrics,
        "comparison_note":"Same frozen test partition as the existing baseline; descriptive exploratory comparison only, not independent confirmation or model selection.",
        "xai":{"global":"exact empirical interventional grouped Shapley",
               "local":"per-isolate grouped Shapley","lime":"weighted local linear surrogate",
               "feature_importance":"grouped permutation predictive reliance",
               "explained_test_isolates":len(local_rows),"grad_cam":"not_applicable_to_tabular_ann"},
        "limitations":["No independent external or clinical validation.",
                       "ANN gate: >=30 training, >=5 calibration and >=5 test isolates per class.",
                       "Explanations describe model behaviour, not biological causality.",
                       "Fresh independent data are required for confirmatory comparison."]
    }
    (out/"ann_xai_metrics.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    joblib.dump({"estimator":estimator,"calibrator":calibrator,"columns":columns,
                 "groups":groups,"threshold":threshold,"seed":seed},out/"ann_xai_model.joblib")
    report = ["# ANN challenger and explainability report","",
        f"**Status:** {result['status']}","",
        "The ANN is an experimental challenger; the baseline is unchanged and no model is promoted.",
        "This reuses the existing test partition, so the comparison is exploratory, not independent confirmation.","",
        f"- Target: {result['target']}",f"- Predictor antibiotics: {', '.join(groups)}",
        f"- ANN test sensitivity: {ann_metrics.get('sensitivity')}",
        f"- ANN test specificity: {ann_metrics.get('specificity')}",
        f"- Baseline: {baseline.name}",
        f"- Baseline sensitivity: {base_metrics.get('sensitivity')}",
        f"- Baseline specificity: {base_metrics.get('specificity')}","",
        "## Explanations","",
        "Global and local SHAP values are exact empirical interventional Shapley contributions grouped by antibiotic. Local LIME is a weighted linear approximation. Permutation importance measures predictive reliance, not causal mechanism.","",
        "## Limitations","",
        "SHAP/LIME explain this fitted model relative to the supplied background; they do not establish causality, transportability or clinical utility. Grad-CAM is not applicable to tabular ANN. Fresh independent cohorts are required for confirmatory evaluation."]
    (out/"ann_xai_report.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    return result
