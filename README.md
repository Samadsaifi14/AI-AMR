# AI-AMR · AMR Research Lab

A browser-based research tool for exploring antibiotic resistance using laboratory data. The main workflow is simple: check the data, run the model, and review the results. Advanced research tools remain available separately.

Live workspace: https://ai-amr.vercel.app/ · [Simple user guide](https://ai-amr.vercel.app/guide.html) · [Free tools](https://ai-amr.vercel.app/resources.html).

**India accuracy and clinical validity are not established.** The public India BioSample cohort has one eligible resistant isolate and no eligible susceptible isolate. The current native public-source challenge misses 3 of 29 resistant isolates; browser RF misses 15. The earlier 29-miss failure is archived. The lab displays failed operating points rather than treating them as successful validation. It does not predict human genetics or ethnicity from location.

## Team workflow

Start with the generated practice example, or upload an authorized, de-identified laboratory CSV/Excel file. Check the data, run the analysis, review missed resistance and false alarms, then save the report. The browser keeps uploaded files on the user’s device.

The public page keeps only this simple flow visible: choose data, check it, run the analysis with recommended settings, review accuracy, save. Training/testing controls, model settings, batch tools, lab-bench tools, team tasks and the full benchmark evidence table are separated behind the **Research team tools** toggle and are hidden by default; the design is unchanged. After a run, an accuracy panel states how often the model was right on held-out isolates it had never seen, with the resistant-caught and missed counts first — never one headline percentage alone. The **random unseen sample** button draws at random from that run's held-out test isolates only; the browser bridge asserts zero overlap with training isolate IDs before presenting the pool, and the true laboratory result stays hidden until revealed.

New visitors get an **introduction and feature guide** on the home page (what AI-AMR is, who it is for, what it does not do, and a feature-by-feature "what / why / when" guide) plus a **guided tour**: a dismissible, keyboard-accessible, step-by-step walkthrough that highlights each user-facing feature in order and explains what it is, why to use it and exactly what to click. The tour is offered once to first-time visitors, remembers dismissal in the browser, and can be restarted anytime from the "Take the tour" buttons; the written [simple user guide](https://ai-amr.vercel.app/guide.html) remains the reference.

The model learns from records with known laboratory outcomes. Data without known S/I/R outcomes can be explored for patterns, but cannot be used to calculate prediction accuracy. Unlabelled pattern discovery remains separate from the prediction model until it has been independently checked.

[Team instructions](docs/TEAM_LAB.md) · [Data dictionary](docs/DATA_DICTIONARY.md) · [Implementation plan](docs/ORIGINAL_IMPLEMENTATION_PLAN.md) · [ANN + XAI guide](docs/ANN_XAI.md)

Design polish (clarity only, design and accuracy panel unchanged): every page carries a description, canonical link, theme colour, favicon and Open Graph/Twitter share-preview tags; the layout uses the existing green design tokens throughout (same-hue eased gradients, green-tinted shadows), a visible keyboard focus ring, one-line button labels, no sideways page scrolling (wide tables scroll inside their own panel), a stable `svh` height for the side rail, a higher floor for small text, slashed-zero/tabular numerals in mono and metric figures, and run/autosave status stated in words (including the current run step) rather than colour alone. Tour-highlight motion is transform-only and animation-frame throttled, and still respects reduced-motion settings. There are no avatar groups or pull-quotes in this interface, so those patterns do not apply.

Performance: the app is static and browser-local (no database, so there are no N+1 queries or table indexes to add). Bundled dataset CSVs and configs are fetched once per page session and memoised, so repeat check/train/validate runs do not re-download them (the public cohort CSV is about 5.7 MB); Vercel serves data/config files with a one-hour cache and scripts/styles with a short cache, both with stale-while-revalidate because filenames are not content-hashed. The Excel unzip library loads only when an `.xlsx` file is chosen, the Python analysis engine still downloads only when a run starts, and the held-out curves image lazy-loads. Toggles and the random held-out sample respond instantly from in-memory state; predictions are never shown optimistically — the panel shows a computing state until the real model result returns, and an error state if it fails.

## Build the website

Requires Node 20 or newer. The build uses the pinned fflate package to produce the current source download; no frontend framework is required.

```sh
npm ci --ignore-scripts
npm run build
npm run test:web
```

The build generates `dist/python-sources.json` from the canonical Python modules; it does not maintain a second handwritten implementation. It copies source-derived public data and the synthetic fixture into static assets. `vercel.json` specifies the static output directory. Uploads remain in browser worker memory. Scientific packages download from the pinned Pyodide distribution on jsDelivr.

The website's source ZIP is generated from the current implementation at build time and checked against the browser's canonical Python modules. Historical ZIPs under downloads/ remain archived releases.

## Test the actual browser Python runtime

```sh
npm install --prefix test-runtime pyodide@0.29.3
npm run build
npm run test:runtime
```

This executes the same WebAssembly Python engine used by the browser, under Node. It tests synthetic training, source-derived reports and ZIP exports, test predictions, unknown gene calls, India sample gates and the public source holdout. It does not establish browser visual or click-through correctness.

## Run the local Python pipeline

Python 3.12 was used for the local pilot. Browser and local package versions are recorded separately; selection and numeric outputs can differ.

```sh
python -m pip install -r requirements-local.lock.txt
python -m pip install -e . --no-deps
python -m pip install pytest
python -m pytest -q
python scripts/materialize_data.py
python -m amr_discovery run --data data/raw/ncbi_kp_human/observations.csv --config configs/public_source_holdout.json --out results/NEW_SOURCE_RUN
```

Do not reuse a test set to tune model selection or thresholds. A new independently recruited cohort is required for confirmatory validation. Joblib files should only be loaded from trusted experiments with compatible package versions; the web app does not accept model-file uploads.

## ANN challenger + Explainable AI

The optional native-Python workflow adds a compact artificial neural network (MLP) as an experimental challenger and produces global/local SHAP, local LIME and grouped permutation explanations. It does not replace the selected baseline or change the browser prediction model. See [docs/ANN_XAI.md](docs/ANN_XAI.md) for the data gates, output files and limitations.

## GitHub and Vercel

GitHub repository: https://github.com/Samadsaifi14/AI-AMR. The public repository was supplied by the project owner. The tested source has been pushed. The Vercel project is connected at https://ai-amr.vercel.app/.

After the tested source has been pushed, link that repository in the existing Vercel Hobby workspace, with repository root as the project root. The build and output settings are already in `vercel.json`. Do not select paid add-ons or change the account's plan. A production deployment should only be reported as live after Vercel returns READY and the final URL is verified.

## Source provenance

`data/raw/` contains publicly retrieved BioSample records and Indian study supplements with request details and SHA-256 manifests. Original user-uploaded source documents and account credentials are not included. The Indian ICU candidates remain quarantined pending interpretation-standard/units and identity-link review; see their curation summary. No gene absence, patient coordinates or collection dates were invented.

Cached BioSample XML and redundant input copies are retained in `downloads/AMR_Discovery_Source.zip`. The main AST table is committed once as deterministic gzip; the web build expands it without modifying its contents. The original query and SHA-256 manifests remain in the repository.

## Full-cohort validation update

See [audit and ordered team tasks](docs/AUDIT_V03.md). Run `python -m amr_discovery validate --data <observations.csv> --config <reviewed.json> --out <new-folder>` to audit every source without subsampling. The website now provides **Validate all sources** and simple split controls. Complete wide CSV files can be normalized with `import-wide`; see the reviewed-mapping instructions. India accuracy is still unestablished.

## Independent India challenge

See [complete India acquisition and frozen-model challenge](docs/INDIA_VALIDATION_V04.md). All 266 rows of a newly acquired Indian supplement were audited; categorical AST cannot substitute for numeric MICs in that frozen model; the separate v0.5 categorical model now accepts it directly. The unchanged source model missed the sole eligible India BioSample isolate. `freeze-external` and `external` now evaluate a complete fresh compatible cohort without refitting, with artifact hashes, overlap checks, exact intervals, cluster bootstrap and source/species strata. These commands operate on trusted local fitted models. India accuracy remains unestablished.

## India categorical model revision

[Audit against the supplied brief and full papers](docs/INDIA_MODEL_AUDIT_V05.md). The brief permits MIC **or** categorical AST. `representation: categorical_ast` now preserves S/I/R/SDD/missing without inventing MICs. Complete India curation retains 266 isolates / 2,128 observations; meropenem eligibility is 213 (198 R / 15 S), imipenem 186 (177 R / 9 S). All internal/source/region challenges were attempted; training remains blocked by insufficient susceptible outcomes. The strict confirmed NDM/OXA-48 cohort currently has zero eligible isolates because gene calls are uncurated. Run `scripts/curate_india_categorical.py` to regenerate the complete import; use the separate target configs. Browser dataset selection, input format and target controls expose this workflow.

## Laboratory comparability

[Laboratory harmonization decision](docs/LAB_HARMONIZATION_V06.md): categorical AST under a documented, pinned EUCAST/CLSI version is the primary India research path. `comparability_policy: strict` filters unknown labs, QC and methods; mismatched predictor interpretations become missing, and target-version mismatches exclude the isolate. MICs retain censoring and actual dilution-panel metadata; no lab-specific scaling is applied. Laboratory holdout uses real `lab_id` values. Use the revised CSV and `configs/india_strict_categorical.json` template after replacing its placeholders with documented metadata. Full public Indian inputs were audited; strict comparability eligibility is zero. This revision adds provenance checks, not proof of India accuracy.

## Whole-project audit v0.7

[Audit, fixes, full reevaluation and remaining requirements](docs/AUDIT_V07.md). The native rerun compares actual XGBoost, Random Forest, histogram gradient boosting and logistic controls. The internal test has sensitivity 100% / specificity 79.6%, but **all three evaluable source holdouts fail the preset operating targets**. India training remains blocked by class coverage and provenance; no accuracy or clinical validation claim is established.

New safeguards reject placeholder provenance and unsupported inference, group recorded hospital-patient links across sources, retain exact confidence intervals, and defer decisions from failed models. The wide importer accepts categorical AST without MIC fabrication. The strict quick-prediction form is intentionally unavailable because it cannot verify per-observation lab metadata.

For the native-only XGBoost comparison, install `python -m pip install -e '.[xgboost]'` and explicitly set `include_xgboost: true`. Browser models continue to use the available scikit-learn candidates; histogram gradient boosting is not XGBoost. `scripts/reevaluate_v07.py` reproduces the full retrospective audit in a new output directory.

## Collaborator framework (v0.9)

The MIC framework now supports antibiotic-specific resistance endpoints, broad prespecified panels, optional species encoding and whole-drug feature selection fitted inside every training fold. Mechanisms remain annotations. Native RF/XGBoost and explicit browser RF presets, run instructions, dilution/combination contracts and validation limits are in [docs/FRAMEWORK_V09.md](docs/FRAMEWORK_V09.md). Use **Load broad MIC framework** in the app; archived v0.7 metrics do not establish performance of this new design.

## Dynamic workflow (v0.10)

Editable panel and operating settings, fresh retraining, ungated labelled research predictions, and automatic external-evaluation snapshots replace the manual freezing workflow. Source-robust development thresholds reduce the recorded source-challenge false negatives from 29 to 3; remaining misses and false positives are retained. See [docs/DYNAMIC_V10.md](docs/DYNAMIC_V10.md) for the method and limits.

## Add new development data

Use the checked batch preparation in the upload workspace or `python -m amr_discovery prepare-batch --data new.csv --base earlier.csv --out new-batch`. Exact duplicate rows are removed, conflicting identities rejected, and hashes recorded. Audit the combined observations before retraining. Keep a fresh independent evaluation cohort outside this merge. See the Pune guide for Windows/Linux commands and troubleshooting.

Project-local Spec Kit Codex skills are in `.agents/skills`. Follow `AGENTS.md` and `specs/001-pune-workflow` for the completed specification and evidence.

## Controlled learning

See [the controlled-learning guide](docs/CONTROLLED_LEARNING.md) for original NCBI export import, versioned training, drift monitoring, reserved independent evaluation, paired comparison and explicit research promotion. Run `python -m amr_discovery --help` for commands. Browser versions and drift reports use the same canonical Python modules. Uploaded patient data and trained models remain private; no clinical validation is inferred from internal performance.
