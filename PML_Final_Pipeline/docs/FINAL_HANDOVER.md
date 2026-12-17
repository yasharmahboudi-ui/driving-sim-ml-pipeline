# Final PML project handover

## Research question
Which **individual statistical features** derived from full-duration driving-scenario occurrences have predictive utility for THC vs placebo at the F1 measurement timepoint?

## Data hierarchy
Real participant (`Proband Code`) -> recording -> uninterrupted scenario occurrence -> full-duration 24 driving signals -> 12 statistics per signal -> **one feature per separately trained classifier**.

## Full-duration scenario analysis
For each contiguous scenario occurrence (e.g., one stretch labelled S3), take every sample from its first labelled STEP to its last. Duration = (last STEP - first STEP) * 0.001 seconds. Compute the 12 original PML statistics over the entire interval, without arbitrary windowing and without integrating signal values mathematically. Each occurrence yields exactly one 288-feature row. Repeat scenario visits are independent feature rows, but participant-based folds keep all rows from each real person together.

## Study correctness checks
1. Import status: `results/import_report.csv`. A non-OK recording is an explicit incomplete-data warning, NOT a successfully processed recording.
2. Scenario boundaries/durations: `data/interim/scenario_boundaries.csv`, `results/scenario_full_duration_summary.csv`.
3. Quality decisions: `data/processed/scenario_quality_report.csv`; check held segments and `quality_summary.csv`.
4. Feature dimension: `data/processed/full_duration_scenario_features.csv` (288 measurement features + metadata).
5. Cross-validation leakage: `results/participant_validation_checks.csv` (overlap must be zero).
6. Eligible scenario counts: `results/skipped_scenarios.csv`. Ineligible scenarios are not given invented metrics.
7. Metrics and predictions: `results/feature_fold_metrics.csv`, `feature_predictions.csv`, `feature_ranking_by_scenario.csv`.
8. Reproducibility: `results/reproducibility.json` contains config and input-file SHA256 hashes.

## Interpretation
A balanced accuracy of 0.70 means that the average of THC recall and placebo recall was 70% on held-out folds, **not** that 70% of subjects definitely had THC effects. A good single-feature classifier indicates predictive association, not causation. Best-of-many feature selection can exaggerate apparent predictive quality. For independent clinical/scientific claims, a separate external test set or nested selection/validation is needed.

## Limits that must be disclosed to supervisor
- The scenario column marks transitions, but without an authoritative protocol we cannot prove scenario completeness.
- F1 has fewer observations than the full all-timepoint dataset. Raw features are exported for all timepoints, classifier defaults to F1.
- This pipeline does not perform mathematical integration (area under each signal curve); the requested 'integral time' means taking the **full time span per scenario**.
- Only 12 existing statistics per channel are used, matching prior project conventions. Duration is recorded but not itself used as a model predictor.
- Short segments, invalid/non-monotonic STEP, more than one irregular positive STEP gap, and any nonfinite signal values are held.
- Outcomes depend on the matching table, known feature units, and channel naming. The run is not validated on every raw recording until it is executed locally with the actual dataset.
- No separate channel-level classifier, no blended-feature classifier, and no claim that winning features were externally validated.

## Presentation-ready description
"We rebuilt the study as one reproducible pipeline. It reimports the original data, identifies continuous scenario occurrences, performs explicit quality control, and computes features using the complete time period of each occurrence. For classification we train separate one-feature models, with participant-disjoint five-fold cross-validation, to compare how informative each statistical measurement is for predicting THC versus placebo. We report all fold metrics, segment exclusions, and scientific limitations."
