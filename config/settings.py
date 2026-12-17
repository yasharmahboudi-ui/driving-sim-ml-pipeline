"""Single source of user-editable settings. All paths are relative to the project root."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SETTINGS = {
    # --- paths ---
    "raw_dir": ROOT / "data" / "raw",
    "matching_file": ROOT / "data" / "metadata.xlsx",
    "interim_dir": ROOT / "data" / "interim",
    "processed_dir": ROOT / "data" / "processed",
    "results_dir": ROOT / "results",

    # --- metadata table (maps recordings to participants and conditions) ---
    "metadata_sheet": "metadata",
    "metadata_columns": {
        "participant": "participant_id",   # defines the cross-validation group
        "recording": "recording_id",       # file name without extension
        "condition": "condition",          # class label
    },
    # Class labels as written in the metadata table (case-insensitive).
    "class_labels": {"negative": "control", "positive": "treatment"},

    # --- recording file names ---
    # Named groups required: date, participant_local, route, timepoint
    "recording_pattern": r"^(?P<study>[^_]+)_(?P<date>\d{4}-\d{2}-\d{2})_(?P<participant_local>P\d+)_(?P<route>R\d+)_(?P<timepoint>F\d+)$",
    "input_sheet": 0,
    "csv_separator": "auto",             # auto detects comma, tab, or semicolon

    # --- columns inside recordings ---
    "step_column": "STEP",
    "scenario_column": "current_scenario",
    "no_scenario_label": "no_scenario",
    "step_to_seconds": 0.001,            # 1 step = 1 ms
    "expected_step_delta": 10,

    # --- timepoints ---
    "measurement_timepoint": "ALL",      # which recordings are turned into features
    "classification_timepoint": "F1",    # which timepoint is classified; "ALL" pools timepoints

    # --- quality control ---
    "max_irregular_intervals": 1,
    "min_segment_rows": 3,
    "max_missing_pct_per_channel": 1.0,
    "critical_channels": ["vehicle_speed", "lateral_acceleration_road"],
    "allow_missing_interpolation": False,
    "include_no_scenario_in_ml": False,

    # --- modeling ---
    "cv_folds": 5,
    "random_seed": 42,
    "models": ["logistic", "rf", "svm"],
    "random_forest_trees": 200,
    "save_predictions": True,            # per-sample predictions; can be large
    "feature_quantiles": [0.25, 0.5, 0.75],
    "save_interim_segments": True,
}
