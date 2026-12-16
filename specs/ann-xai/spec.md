# ANN + explainability challenger

## Goal
Add a small-cohort-gated tabular ANN challenger and understandable explanations to AI-AMR without replacing the current selected model or weakening the evidence contract.

## Decisions
- Reuse the existing frozen train/calibration/test split and verify patient/duplicate group disjointness.
- Require at least 30 measured examples per class in training and 5 per class in calibration and test. Otherwise return a clear blocked message.
- Use a compact scikit-learn MLP (16, 8), median/constant imputation as appropriate to existing feature encoding, scaling, fixed seed and sigmoid calibration from calibration data only.
- Never select/promote the ANN using the reused test partition. Keep the baseline model unchanged.
- Explain antibiotic groups with exact empirical interventional Shapley values, local weighted LIME surrogates, and grouped permutation reliance. Cap exact Shapley at eight predictor groups.
- Grad-CAM is out of scope because the ANN consumes tabular AST features, not images.
- Unlabelled data are not training labels and are not used to calculate accuracy.

## Acceptance
- Shapley contributions reconstruct the prediction relative to the empirical background.
- LIME produces finite local coefficients.
- Group overlap or insufficient class counts block ANN/XAI.
- Output includes metrics, model artifact, global/local SHAP, local LIME, permutation importance and an interpretation report.
- No baseline artifact is modified and no clinical validity is claimed.
