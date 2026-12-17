"""Strict importer and matching-file label resolution."""
from pathlib import Path
import re
import pandas as pd
import numpy as np
from config.channels import COLUMN_MAPPING

PATTERN = re.compile(r'^(?P<prefix>[^_]+)_DynFaSi_(?P<date>\d{4}-\d{2}-\d{2})_(?P<participant_local>P\d+)_(?P<route>R\d+)_(?P<timepoint>F\d+)$', re.I)

def matching_index(path):
    if not Path(path).exists():
        raise FileNotFoundError(f'Matching workbook required for reliable participant identity/labels: {path}')
    df = pd.read_excel(path, sheet_name='Zeitpunkte', dtype={'Proband Code': str, 'Messung': str, 'Substanz': str})
    needed = ['Proband Code', 'Messung', 'Substanz']
    if any(c not in df for c in needed):
        raise ValueError(f'Matching workbook must contain columns {needed}')
    df = df.dropna(subset=needed).copy()
    df['key'] = df['Messung'].astype(str).str.strip().str.lower().str.replace(r'\.(xlsx|xls|csv)$', '', regex=True)
    df['condition'] = df['Substanz'].astype(str).str.strip().str.lower().map({'thc':'THC','placebo':'Placebo'})
    if df['condition'].isna().any():
        raise ValueError('Unrecognized treatment in matching file')
    if df['key'].duplicated().any():
        raise ValueError('Duplicate recording keys in matching workbook')
    return df.set_index('key')

def raw_files(folder):
    folder = Path(folder)
    if not folder.exists():
        raise FileNotFoundError(f'Raw data folder missing: {folder}')
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {'.xlsx','.xls','.csv'} and not p.name.startswith('~$'))

def load_recording(path, match, settings):
    path = Path(path); stem = path.stem
    m = PATTERN.match(stem)
    if not m:
        raise ValueError(f'Filename does not match expected DynFaSi pattern: {path.name}')
    timepoint = m['timepoint'].upper()
    if settings['measurement_timepoint'].upper() != 'ALL' and timepoint != settings['measurement_timepoint'].upper():
        return None
    key = stem.lower()
    if key not in match.index:
        raise ValueError(f'Missing matching-workbook entry for {path.name}')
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
    if not {step,scenario}.issubset(data.columns):
        raise ValueError(f'Missing STEP or scenario column in {path.name}: {list(data.columns)[:8]}')
    missing = [c for c in COLUMN_MAPPING if c not in data]
    if missing:
        raise ValueError(f'{path.name}: {len(missing)} required signal columns absent (first: {missing[:3]})')
    keep = [step, scenario, *COLUMN_MAPPING]
    data = data.loc[:,keep].rename(columns=COLUMN_MAPPING).copy()
    for c in [step,*COLUMN_MAPPING.values()]:
        data[c] = pd.to_numeric(data[c], errors='coerce')
    data[scenario] = data[scenario].astype('string').str.strip().fillna('no_Szenario').replace('', 'no_Szenario')
    return {'file':path.name,'participant':str(matched['Proband Code']).strip(),
            'condition':matched['condition'],'route':m['route'].upper(),
            'measurement_timepoint':timepoint,'date':m['date'], 'data':data}
