"""Create a small synthetic dataset so the pipeline can be run end to end.

The data are random numbers with the same structure as real recordings
(step column, scenario label column, 24 signal channels) plus a matching
metadata table. They contain no information about any real study.

By default there is NO difference between the two conditions, so any model
performance is pure chance. Use --effect to add an artificial difference
(in standard deviations) to a few channels, e.g. to test that the pipeline
can detect a real signal.

Usage:
    python scripts/make_synthetic_data.py
    python scripts/make_synthetic_data.py --participants 30 --effect 1.0
"""
import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.channels import COLUMN_MAPPING          # noqa: E402
from config.settings import SETTINGS                # noqa: E402

SCENARIOS = ["no_scenario", "S1", "S2", "S3", "S2"]  # S2 occurs twice on purpose
EFFECT_CHANNELS = {"vehicle_speed", "steering_wheel_angle", "lateral_displacement"}


def _recording(rng, positive, effect, rows_per_scenario, settings):
    """Random-walk signals with a continuous STEP column (10 ms per row)."""
    labels, n = [], 0
    for sc in SCENARIOS:
        k = int(rng.integers(*rows_per_scenario))
        labels += [sc] * k
        n += k
    data = {settings["step_column"]: np.arange(n) * settings["expected_step_delta"],
            settings["scenario_column"]: labels}
    for raw, std in COLUMN_MAPPING.items():
        scale = rng.uniform(0.5, 5.0)
        base = rng.normal(0, scale)
        signal = base + np.cumsum(rng.normal(0, scale * 0.05, n)) + rng.normal(0, scale * 0.2, n)
        if positive and std in EFFECT_CHANNELS:
            signal = signal + effect * scale
        data[raw] = signal
    return pd.DataFrame(data)


def generate(raw_dir=None, metadata_path=None, participants=24, timepoints=("F1", "F2"),
             effect=0.0, seed=0, rows_per_scenario=(60, 120), settings=None):
    settings = settings or SETTINGS
    raw_dir = Path(raw_dir or settings["raw_dir"])
    metadata_path = Path(metadata_path or settings["matching_file"])
    raw_dir.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    cols = settings["metadata_columns"]
    neg, pos = settings["class_labels"]["negative"], settings["class_labels"]["positive"]
    arms = rng.permutation([pos] * (participants // 2) + [neg] * (participants - participants // 2))
    rows = []
    for i in range(participants):
        pid = f"S{i + 1:03d}"
        # Local slot codes (P1/P2) repeat across participants on purpose.
        day = date(2024, 1, 8) + timedelta(days=i // 2)
        name_base = f"demo_{day.isoformat()}_P{1 + i % 2}_R1"
        for tp in timepoints:
            rec_id = f"{name_base}_{tp}"
            df = _recording(rng, arms[i] == pos, effect, rows_per_scenario, settings)
            df.to_csv(raw_dir / f"{rec_id}.csv", index=False)
            rows.append({cols["participant"]: pid, cols["condition"]: arms[i], cols["recording"]: rec_id})
    pd.DataFrame(rows).to_excel(metadata_path, sheet_name=settings["metadata_sheet"], index=False)
    return len(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--participants", type=int, default=24)
    ap.add_argument("--effect", type=float, default=0.0, help="artificial class difference in SDs (default 0 = none)")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    n = generate(participants=a.participants, effect=a.effect, seed=a.seed)
    print(f"Wrote {n} synthetic recordings to {SETTINGS['raw_dir']} and metadata to {SETTINGS['matching_file']}")
