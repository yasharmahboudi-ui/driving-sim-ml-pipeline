import tempfile
import unittest
from pathlib import Path
from config.settings import SETTINGS
from scripts.make_synthetic_data import generate
from src.import_data import matching_index, raw_files, load_recording
from src.processing import segment_recording


class TestSyntheticImport(unittest.TestCase):
    def test_generated_data_imports_and_segments(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            s = SETTINGS.copy()
            n = generate(raw_dir=tmp / 'raw', metadata_path=tmp / 'metadata.xlsx', participants=6,
                         timepoints=('F1',), seed=1, rows_per_scenario=(10, 20), settings=s)
            self.assertEqual(n, 6)
            match = matching_index(tmp / 'metadata.xlsx', s)
            files = raw_files(tmp / 'raw')
            self.assertEqual(len(files), 6)
            rec = load_recording(files[0], match, s)
            self.assertEqual(rec['measurement_timepoint'], 'F1')
            segs = segment_recording(rec, s)
            self.assertEqual([x['scenario'] for x in segs], ['no_scenario', 'S1', 'S2', 'S3', 'S2'])
            self.assertEqual([x['occurrence'] for x in segs if x['scenario'] == 'S2'], [1, 2])


if __name__ == '__main__':
    unittest.main()
