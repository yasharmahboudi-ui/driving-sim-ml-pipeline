# Driving Simulator ML Pipeline

A modular, configuration-driven pipeline for classifying experimental conditions from driving-simulator time-series data. It goes from raw recordings to scenario segmentation, quality control, full-duration feature extraction, and participant-grouped cross-validation, and it exports every intermediate and final result.

> **Data notice.** This pipeline was develope
> d and tested on a private dataset that cannot be shared. This repository contains **no real data**. A synthetic data generator is included so that the full workflow can be run end to end. Results obtained on synthetic data have no scientific meaning; they only demonstrate that the pipeline works.

## What it does

1. **Import** raw CSV/Excel recordings and map vendor-specific column names to standardized channel names (configurable).
2. **Match** each recording to participant and condition metadata from a metadata table.
3. **Segment** each recording into continuous scenario occurrences, based on changes of a scenario label column.
4. **Quality control** each occurrence (timestamp monotonicity, irregular sampling intervals, non-finite values, minimum length). Occurrences that fail are held out and reported, never silently repaired.
5. **Extract features** over the *entire* duration of each occurrence: 12 descriptive statistics per signal channel (no sliding windows, no area-under-curve integration).
6. **Evaluate** each feature on its own with Logistic Regression, Random Forest and RBF-SVM, using stratified, participant-disjoint 5-fold cross-validation.
7. **Report** fold-level metrics, rankings, predictions, heatmaps, a reproducibility record and a limitations summary.

## Design principles

- **Separation of data format and analysis.** Import adapters convert external files into one internal structure; all later modules only see that structure.
- **Configuration over code.** Channels, timepoints, quality thresholds, models, seeds and class labels live in `config/`. Standard use cases require no changes to `src/`.
- **No leakage.** Recordings from the same participant are always kept in the same fold. The pipeline writes a check file proving that folds do not overlap.
- **Honest evaluation.** Ineligible scenarios are skipped and reported, not evaluated with invalid folds. Selection-biased results are labelled as exploratory.

## Project structure

```
.
├── config/
│   ├── settings.py        # paths, timepoints, QC limits, models, seeds, class labels
│   └── channels.py        # raw column name -> standardized channel name
├── src/
│   ├── import_data.py     # reading files, metadata matching, participant grouping
│   ├── processing.py      # segmentation, quality control, feature extraction
│   ├── modeling.py        # single-feature models, grouped cross-validation
│   └── reporting.py       # plots, summaries, limitations
├── scripts/
│   └── make_synthetic_data.py   # creates a small synthetic dataset for demos/tests
├── tests/
├── notebooks/             # optional result inspection
├── docs/USAGE.md
├── run_pipeline.py        # single entry point
└── requirements.txt
```

## Quick start

```bash
git clone https://github.com/yasharmahboudi-ui/driving-sim-ml-pipeline.git
cd driving-sim-ml-pipeline
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt

# 1. create demo data (48 synthetic recordings + a synthetic metadata table)
python scripts/make_synthetic_data.py

# 2. check that file names and metadata match
python run_pipeline.py --check

# 3. quick demo run (a few seconds)
python run_pipeline.py --models logistic,svm --max-features 12

# 4. full run (all 288 features, all three models; Random Forest makes this slow)
python run_pipeline.py
```

Outputs are written to `data/interim/`, `data/processed/` and `results/`. Raw input is never modified.

**About the demo data.** The synthetic signals are random and by default contain *no* difference between the two classes. Even so, the best of many single-feature models can reach a balanced accuracy of 0.6-0.7 purely by chance with so few participants. This is exactly the selection bias described under "Methodological notes", and it is why the ranking files are labelled exploratory. To test that the pipeline can detect a real signal, run `python scripts/make_synthetic_data.py --effect 1.0`.

### Useful options

| Command | Purpose |
|---|---|
| `python run_pipeline.py --check` | Validate filenames and metadata matching without processing |
| `python run_pipeline.py --skip-ml` | Segment, run QC and export features only |
| `python run_pipeline.py --scenario S1 --models logistic --max-features 3` | Quick smoke test on one scenario |
| `python scripts/make_synthetic_data.py --participants 30 --effect 1.0` | Larger synthetic set with an artificial class difference |
| `python -m unittest discover -s tests -v` | Run unit tests |

## Using your own data

1. Put recordings in `data/raw/` (one folder level, `.csv` or `.xlsx`).
2. Provide a metadata table (`data/metadata.xlsx`, sheet `metadata`) with the columns `participant_id`, `condition` and `recording_id` (the recording file name without extension). Column names, sheet name and class labels are configurable.
3. Edit `config/channels.py` to map your column names to standardized channel names.
4. Edit `config/settings.py`: file-name pattern, metadata columns, class labels, timepoints, QC thresholds, models.
5. Run `python run_pipeline.py --check`, then `python run_pipeline.py`.

See [`docs/USAGE.md`](docs/USAGE.md) for details on inputs, outputs and interpretation.

## Main outputs

| File | Content |
|---|---|
| `data/interim/scenario_boundaries.csv` | Start/end of every continuous scenario occurrence |
| `data/processed/scenario_quality_report.csv` | Approved / held decision with reasons |
| `data/processed/full_duration_scenario_features.csv` | One row per occurrence, 12 statistics per channel, plus metadata |
| `results/feature_fold_metrics.csv` | Metrics for each single-feature model on each held-out fold |
| `results/feature_ranking_by_scenario.csv` | Mean cross-validated metrics and rankings |
| `results/participant_validation_checks.csv` | Evidence of zero participant overlap between train and test |
| `results/skipped_scenarios.csv` | Scenarios without valid stratified participant folds |
| `results/reproducibility.json` | Settings, counts, input file names and SHA-256 hashes |
| `results/REPORT.md` | Summary and limitations for the run |

## Methodological notes and limitations

- **Participant-disjoint validation.** The participant ID from the metadata table defines the CV group. Identifiers embedded in file names are not assumed to be globally unique.
- **Exploratory feature comparison.** Many features and models are compared. The top-ranked feature is *not* an unbiased estimate of generalization. Firm claims require nested feature selection or an independent external dataset.
- **Small samples.** With few participants, fold-to-fold variance is large. Always inspect fold-level metrics, not only means.
- **Scenario completeness.** Segment boundaries reflect changes of the scenario label only. Without a protocol and verified start/end markers, completeness cannot be proven.
- **Temporal information is aggregated.** Full-duration statistics discard temporal ordering. Duration is exported but not used as a predictor by default.
- **Units and calibration.** There is no automatic unit conversion; results depend on correct input units.
- **Association, not causation.** A good classifier indicates predictive association only.

## Requirements

Python 3.10+ with the packages in `requirements.txt` (numpy, pandas, scikit-learn, matplotlib, openpyxl, pyarrow).

## License

MIT, see `LICENSE`.
