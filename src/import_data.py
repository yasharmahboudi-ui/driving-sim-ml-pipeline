"""Strict importer and metadata-based label resolution."""
from pathlib import Path
import re
import pandas as pd
from config.channels import COLUMN_MAPPING


def matching_index(path, settings):
    """Read the metadata table and return it indexed by lower-case recording id."""
    if not Path(path).exists():
        raise FileNotFoundError(f'Metadata table required for reliable participant identity/labels: {path}')
    cols = settings['metadata_columns']
    needed = [cols['participant'], cols['recording'], cols['condition']]
    df = pd.read_excel(path, sheet_name=settings['metadata_sheet'],
                       dtype={c: str for c in needed})
    if any(c not in df for c in needed):
        raise ValueError(f'Metadata table must contain columns {needed}')
    df = df.dropna(subset=needed).copy()
    df['participant'] = df[cols['participant']].astype(str).str.strip()
    df['key'] = (df[cols['recording']].astype(str).str.strip().str.lower()
                 .str.replace(r'\.(xlsx|xls|csv)$', '', regex=True))
    neg, pos = settings['class_labels']['negative'], settings['class_labels']['positive']
    label_map = {neg.lower(): neg, pos.lower(): pos}
    df['condition'] = df[cols['condition']].astype(str).str.strip().str.lower().map(label_map)
    if df['condition'].isna().any():
        raise ValueError(f'Unrecognized condition label; expected one of {[neg, pos]}')
    if df['key'].duplicated().any():
        raise ValueError('Duplicate recording keys in metadata table')
    return df.set_index('key')


def raw_files(folder):
    folder = Path(folder)
    if not folder.exists():
        raise FileNotFoundError(f'Raw data folder missing: {folder}')
    return sorted(p for p in folder.iterdir()
                  if p.is_file() and p.suffix.lower() in {'.xlsx', '.xls', '.csv'} and not p.name.startswith('~$'))


def load_recording(path, match, settings):
    path = Path(path); stem = path.stem
    m = re.compile(settings['recording_pattern'], re.I).match(stem)
    if not m:
        raise ValueError(f'Filename does not match the configured recording pattern: {path.name}')
    timepoint = m['timepoint'].upper()
    if settings['measurement_timepoint'].upper() != 'ALL' and timepoint != settings['measurement_timepoint'].upper():
        return None
    key = stem.lower()
    if key not in match.index:
        raise ValueError(f'Missing metadata entry for {path.name}')
    matched = match.loc[key]
    if path.suffix.lower() in ('.xls', '.xlsx'):
        data = pd.read_excel(path, sheet_name=settings['input_sheet'])
    else:
        sep = None if settings['csv_separator'] == 'auto' else settings['csv_separator']
        data = pd.read_csv(path, sep=sep, engine='python', encoding='utf-8-sig')
    data.columns = data.columns.astype(str).str.strip()
    if data.columns.duplicated().any():
        raise ValueError(f'Duplicate columns: {path.name}')
    step = settings['step_column']; scenario = settings['scenario_column']
    if not {step, scenario}.issubset(data.columns):
        raise ValueError(f'Missing step or scenario column in {path.name}: {list(data.columns)[:8]}')
    missing = [c for c in COLUMN_MAPPING if c not in data]
    if missing:
        raise ValueError(f'{path.name}: {len(missing)} required signal columns absent (first: {missing[:3]})')
    keep = [step, scenario, *COLUMN_MAPPING]
    data = data.loc[:, keep].rename(columns=COLUMN_MAPPING).copy()
    for c in [step, *COLUMN_MAPPING.values()]:
        data[c] = pd.to_numeric(data[c], errors='coerce')
    empty = settings['no_scenario_label']
    data[scenario] = data[scenario].astype('string').str.strip().fillna(empty).replace('', empty)
    return {'file': path.name, 'participant': str(matched['participant']).strip(),
            'condition': matched['condition'], 'route': m['route'].upper(),
            'measurement_timepoint': timepoint, 'date': m['date'], 'data': data}
