import unittest
import numpy as np
import pandas as pd
from config.channels import COLUMN_MAPPING
from config.settings import SETTINGS
from src.processing import segment_recording, assess_segment, full_duration_features


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.s = SETTINGS.copy()
        d = {'STEP': [0, 10, 20, 30, 40, 50, 60],
             'current_scenario': ['S3', 'S3', 'S3', 'S7', 'S3', 'S3', 'S3']}
        d.update({v: np.arange(7, dtype=float) + i for i, v in enumerate(COLUMN_MAPPING.values())})
        self.df = pd.DataFrame(d)
        self.rec = {'file': 'dummy.csv', 'participant': 'P-A', 'condition': 'control', 'route': 'R1',
                    'measurement_timepoint': 'F1', 'date': '2024-01-01', 'data': self.df}

    def test_scenario_reappearance_counts_new_occurrence(self):
        a = segment_recording(self.rec, self.s)
        self.assertEqual([(x['scenario'], x['occurrence'], x['rows']) for x in a],
                         [('S3', 1, 3), ('S7', 1, 1), ('S3', 2, 3)])

    def test_full_duration_12_features_per_channel(self):
        f = full_duration_features(self.df.iloc[:3], self.s)
        self.assertEqual(len(f), 288)
        self.assertAlmostEqual(f['vehicle_speed_mean'], 1.)
        self.assertAlmostEqual(f['vehicle_speed_derivative_mean'], 100.)

    def test_one_irregular_interval_approved(self):
        section = self.df.iloc[:3].copy(); section.loc[2, 'STEP'] = 30
        self.assertEqual(assess_segment(section, self.s)['decision'], 'proceed')

    def test_two_irregular_intervals_held(self):
        section = self.df.iloc[:3].copy(); section['STEP'] = [0, 12, 30]
        self.assertEqual(assess_segment(section, self.s)['decision'], 'hold_for_review')

    def test_nonincreasing_step_held(self):
        section = self.df.iloc[:3].copy(); section['STEP'] = [0, 0, 20]
        self.assertEqual(assess_segment(section, self.s)['decision'], 'hold_for_review')

    def test_critical_missing_held(self):
        section = self.df.iloc[:3].copy(); section.loc[0, 'vehicle_speed'] = np.nan
        self.assertEqual(assess_segment(section, self.s)['decision'], 'hold_for_review')


if __name__ == '__main__':
    unittest.main()
