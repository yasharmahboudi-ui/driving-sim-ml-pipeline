# Usage Guide

## 1. Input requirements

**Recordings** (`data/raw/`, no subfolders): `.csv` or `.xlsx`, one file per recording. CSV separators (comma, tab, semicolon) are auto-detected. Each file must contain:

- a step/timestamp column (default `STEP`, one unit = 1 ms; configurable),
- a scenario label column (default `current_scenario`; empty labels become `no_scenario`),
- the signal columns listed in `config/channels.py`.

**Metadata table** (`data/metadata.xlsx`, sheet `metadata`, both configurable): one row per recording with at least

| Column | Meaning |
|---|---|
| `participant_id` | Unique participant identifier; defines the cross-validation group |
| `condition` | Class label; must be one of the two values in `class_labels` (default `control` / `treatment`, case-insensitive) |
| `recording_id` | Matches the recording file name without extension |

Additional columns are ignored. Column names are configurable via `metadata_columns`.

**Recording file names** must match `recording_pattern` in `config/settings.py` (default `<study>_<YYYY-MM-DD>_P<n>_R<n>_F<n>`, e.g. `demo_2024-01-08_P1_R1_F1.csv`). The `F<n>` part is the measurement timepoint. The `P<n>` part is only a local slot and is *not* treated as a participant identity.

## 2. Configuration

Everything is set in `config/`.

| Setting | Meaning |
|---|---|
| `metadata_sheet`, `metadata_columns` | Sheet and column names of the metadata table |
| `class_labels` | The two class labels (`negative` = 0, `positive` = 1) |
| `recording_pattern` | Regular expression for recording file names |
| `scenario_column`, `no_scenario_label` | Scenario label column and the label used when it is empty |
| `measurement_timepoint` | Which recordings are processed into features (`ALL` or a specific timepoint) |
| `classification_timepoint` | Which timepoint is used for classification |
| `step_to_seconds`, `expected_step_delta` | Time resolution of the step column |
| `max_irregular_intervals` | Tolerated irregular sampling intervals per occurrence |
| `min_segment_rows` | Minimum rows for a valid occurrence |
| `max_missing_pct_per_channel` | Missing-value threshold; any non-finite value currently triggers a hold |
| `critical_channels` | Channels that must be valid |
| `models`, `random_forest_trees` | Models to train and their size |
| `cv_folds`, `random_seed` | Validation settings and reproducibility |
| `save_predictions` | Export row-level predictions (can be large) |

## 3. Pipeline stages

1. **Import.** Read files, rename channels, attach metadata. Problems are listed in `results/import_report.csv`. A non-OK file is *not* counted as processed.
2. **Segmentation.** A new occurrence starts whenever the scenario label changes. Boundaries are saved to `data/interim/scenario_boundaries.csv`.
3. **Quality control.** Each occurrence is approved or held with an explicit reason. No interpolation is performed.
4. **Feature extraction.** For each approved occurrence, 12 statistics are computed per channel over the full interval, giving one row per occurrence.
5. **Modeling.** One feature at a time is fed to each model. Scaling is fitted on training folds only. Folds are stratified and participant-disjoint. Scenarios that cannot form valid folds are skipped.
6. **Reporting.** Metrics, rankings, heatmaps, predictions, `reproducibility.json` and `REPORT.md`.

## 4. Interpreting results

- **Balanced accuracy** is the mean of sensitivity and specificity on held-out participants. A value of 0.70 means the average of the two class recalls was 70%, not that 70% of individuals were correctly identified.
- **ROC-AUC** measures ranking quality independent of threshold.
- **Rankings are exploratory.** The best-of-many selection inflates apparent performance.
- **Heatmaps** show the mean over channels for a given statistic, not the winning single-feature accuracy.
- Check `participant_validation_checks.csv` (overlap must be zero) and `skipped_scenarios.csv` before trusting any metric.

## 5. Extending the pipeline

| Change | Where |
|---|---|
| New recordings, same format | Drop into `data/raw/`, update metadata table |
| New column names or channels | `config/channels.py` |
| Different QC thresholds or timepoints | `config/settings.py` |
| Different class labels or target | `class_labels` and the metadata `condition` column |
| New file format | Add an import adapter in `src/import_data.py` that returns the same internal structure as `load_recording` |
| New features | Add a function in `src/processing.py` and register it |
| New models | Add to the model factory in `src/modeling.py` |

## 6. Reproducibility

Each run writes `results/reproducibility.json` with the settings, input file names, row counts and SHA-256 hashes. The same input data and configuration give the same results (fixed random seed).

## 7. Troubleshooting

- *File name does not match the configured recording pattern*: adjust `recording_pattern` in `config/settings.py`.
- *Scenario skipped*: one class has too few participants for the chosen number of folds. Lower `cv_folds` or add data.
- *Large prediction file*: set `save_predictions` to `False`.
