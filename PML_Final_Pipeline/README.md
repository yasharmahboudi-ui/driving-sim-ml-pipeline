# PML | Final End-to-End Feature-Level Classification Pipeline

## Purpose

Fully automated pipeline from **raw simulator recordings** to **THC vs placebo, one-feature-at-a-time classification**. Each record is segmented into **continuous scenario occurrences** and each occurrence is represented by statistical features computed over its **entire actual duration**. No sliding windows, no area-under-curve integration, and no combined channel-level classifier. By default processes **ALL available raw recordings** to create complete scenario features and quality reports, but uses **F1 only for classification**, consistent with the previously agreed research objective. The two timepoint settings can be changed independently in `config/settings.py`, but pooling timepoints changes the research population.

## Windows installation and one-command run

1. Extract the ZIP. Keep the included `data/FaSi_Zuweisung_matching_drive_substance.xlsx` intact; it provides real participant identities and treatment labels.
2. Copy your original `.xlsx` / `.csv` recordings into `Pipeline/data/raw/` (no subfolders).
3. Open **Anaconda Prompt**. Run `cd "C:\path\to\Pipeline"`.
4. Install dependencies ONCE with `python -m pip install -r requirements.txt` (if not already installed in your environment).
5. Run the entire project with **`python run_pipeline.py`**.
6. Outputs are saved to `data/interim/`, `data/processed/`, and `results/`. Nothing is overwritten in `data/raw/`.

## Optional commands

- `python run_pipeline.py --check` : checks raw filenames and treatment matching without training.
- `python run_pipeline.py --skip-ml` : processes original recordings and exports quality/features without training.
- `python run_pipeline.py --scenario S3 --models logistic --max-features 3` : short **test** of only three features on S3.
- `python -m unittest discover -s tests -v` : run unit tests.

## Project contents

- `config/settings.py`: change raw-processing timepoint (ALL) and ML timepoint (F1), quality limits, models, random seed, prediction export (enabled by default). No code change required.
- `config/channels.py`: 24 original VI-CarRealTime-to-standardized column mappings.
- `src/import_data.py`: Excel/CSV reader, **mandatory** study matching workbook, true Proband Code grouping.
- `src/processing.py`: continuous scenario segmentation; quality decisions; full-duration feature extraction.
- `src/modeling.py`: individual-feature Logistic Regression / Random Forest / RBF-SVM, five-fold participant-disjoint CV, fold statistics and rankings.
- `src/reporting.py`: heatmaps, concise findings and limitations.
- `run_pipeline.py`: single execution entry point.
- `notebooks/`: optional inspection notebook, not required for execution.
- `tests/`: quality and feature unit tests.

## Main result files

- `data/interim/scenario_boundaries.csv`: every uninterrupted scenario occurrence, start/end row.
- `data/processed/scenario_quality_report.csv`: approval / held with explanations and full scenario times.
- `data/processed/held_segments.csv`: held segments for review.
- `data/processed/full_duration_scenario_features.csv` and `.parquet`: 288 derived statistical measurements + segment metadata.
- `results/import_report.csv`: successful, empty, missing-schema, or failed input files.
- `results/scenario_full_duration_summary.csv`: start/end time, duration and quality decision for every occurrence.
- `results/quality_summary.csv`: approved / held counts by scenario.
- `results/feature_statistics.csv`: distributional summary of extracted features.
- `results/feature_fold_metrics.csv`: each individual-feature classifier evaluated separately on each held-out participant fold.
- `results/feature_ranking_by_scenario.csv`: mean cross-validated metrics and rankings across all statistical features.
- `results/best_feature_per_scenario_exploratory.csv`: selected winners; **selection-biased**, not external validation.
- `results/statistic_summary.csv`: exploratory pooled statistic comparisons.
- `results/participant_validation_checks.csv`: proves no participant overlap in each fold.
- `results/skipped_scenarios.csv`: scenarios without valid stratified participant folds.
- `results/feature_predictions.csv`: per-row predictions (enabled by default; can be large).
- `results/heatmap_*.png` and `heatmap_*_values.csv`: aggregated balanced-accuracy views; color is **mean across channels for a given statistic**, not individual-feature winning accuracy.
- `results/reproducibility.json`: settings, counts, filenames, SHA-256 file hashes.
- `results/REPORT.md`: interpretation and limitations.

## Validation and scientific guardrails

* The matching file's **Proband Code** is the participant group; P1/P2 codes in filenames are NOT globally unique. Conditions are taken from the matching workbook, NOT inferred from the constant `THC_` filename prefix.
* `STEP` must be finite and strictly increasing **within each scenario**. At most one interval with a non-standard positive STEP difference is allowed, as in the revised PML quality policy. The first STEP of a new segment is not counted against the previous segment.
* Any nonfinite signal value triggers hold; no interpolation is attempted. This is intentionally conservative, despite the separate percentage threshold.
* `no_Szenario` is included in segmentation/quality/full-duration feature exports, but excluded from ML by default.
* The model uses **exactly one statistical feature column** at a time. Scaling is fitted inside training folds only. No test participants are used for fitting.
* 5-fold stratified grouped CV requires both treatment classes in every test and training fold. An ineligible scenario is skipped, never silently evaluated with invalid folds.
* Per-scenario rows can include repeated occurrences by the same participant; these share a group in CV. Cross-session/crossover participant identity is protected.
* Multiple feature/model comparisons are exploratory. The highest-ranked feature is **not** an unbiased estimate of selected-model generalization. For firm claims, perform nested feature selection or independent external validation.
* Scenario completeness cannot be verified without a scenario protocol and verified start/end markers. Segment boundaries only reflect changes of scenario labels.
* Full-duration aggregation loses temporal ordering. Timepoints and segment durations are exported separately for examination but intentionally excluded from the classifier to retain the original 12-feature/channel schema.
* Outputs depend on correct signal units, provided schema, and calibration; there is no automatic unit conversion.
* The pipeline is configured to process all raw files in one invocation (and classify F1 only by default). Actual run time depends on file size/hardware and typically the Random Forest fits dominate.

## Study-specific note

The included study matching workbook was supplied in the PML project and has 216 indexed rows for original recordings; your local raw folder may contain fewer available recordings. Those absent are not manufactured or counted as processed. Inspect `results/import_report.csv` for errors and always report included/excluded counts honestly.
