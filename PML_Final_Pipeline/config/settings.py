"""Single source of user-editable settings. All paths relative to project root."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SETTINGS = {
    "raw_dir": ROOT / "data" / "raw",
    "matching_file": ROOT / "data" / "FaSi_Zuweisung_matching_drive_substance.xlsx",
    "interim_dir": ROOT / "data" / "interim",
    "processed_dir": ROOT / "data" / "processed",
    "results_dir": ROOT / "results",
    "measurement_timepoint": "ALL", # process ALL available recordings into full-duration scenario features
    "classification_timepoint": "F1", # train on F1 ONLY; set ALL explicitly to pool timepoints
    "step_column": "STEP",
    "scenario_column": "current_szenario",
    "step_to_seconds": 0.001, # STEP units confirmed in original project: 1 step = 1 ms
    "expected_step_delta": 10,
    "max_irregular_intervals": 1,
    "min_segment_rows": 3,
    "max_missing_pct_per_channel": 1.0,
    "critical_channels": ["vehicle_speed", "lateral_acceleration_road"],
    "allow_missing_interpolation": False,
    "include_no_scenario_in_ml": False,
    "cv_folds": 5,
    "random_seed": 42,
    "models": ["logistic", "rf", "svm"],
    "random_forest_trees": 200,
    "save_predictions": True, # creates per-sample prediction CSV; may be large (~hundreds of MB)
    "input_sheet": 0,
    "csv_separator": "auto", # auto detects comma, tab, or semicolon
    "feature_quantiles": [0.25, 0.5, 0.75],
    "save_interim_segments": True,
}
