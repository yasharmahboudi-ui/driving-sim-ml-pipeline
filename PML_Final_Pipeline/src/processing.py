"""Continuous scenario boundaries, quality decisions, and full-duration features."""
import numpy as np
import pandas as pd
from config.channels import COLUMN_MAPPING
SIGNALS = list(COLUMN_MAPPING.values())

def segment_recording(rec, settings):
    df = rec['data']; col = settings['scenario_column']
    if df.empty: return []
    labels = df[col].astype(str).fillna('no_Szenario').to_numpy()
    starts = np.r_[0, np.flatnonzero(labels[1:] != labels[:-1]) + 1]
    stops = np.r_[starts[1:], len(df)]
    occ = {}
    result=[]
    for s,e in zip(starts,stops):
        label=labels[s]; occ[label]=occ.get(label,0)+1
        result.append({'file':rec['file'],'participant':rec['participant'],'condition':rec['condition'],
                       'route':rec['route'],'measurement_timepoint':rec['measurement_timepoint'],
                       'date':rec['date'],'scenario':label,'occurrence':occ[label],
                       'start_row':int(s),'end_row':int(e-1),'rows':int(e-s)})
    return result

def assess_segment(df, settings):
    step = df[settings['step_column']].to_numpy(dtype=float)
    rows=len(df)
    dt=np.diff(step)
    dt_valid = rows>=2 and np.isfinite(step).all() and (dt>0).all()
    irregular = int(np.sum(~np.isclose(dt, settings['expected_step_delta'], rtol=0, atol=1e-8))) if rows>=2 else 0
    nan_pct = df[SIGNALS].isna().mean()*100 if rows else pd.Series(100.,index=SIGNALS)
    missing_critical = any(df[c].isna().any() for c in settings['critical_channels'])
    non_finite = any(~np.isfinite(df[c].to_numpy(dtype=float)).all() for c in SIGNALS)
    reasons=[]
    if rows<settings['min_segment_rows']:reasons.append('too_few_rows')
    if not dt_valid:reasons.append('invalid_or_non_increasing_step')
    if irregular > settings['max_irregular_intervals']:reasons.append('too_many_irregular_intervals')
    if missing_critical:reasons.append('critical_signal_missing')
    if nan_pct.max()>settings['max_missing_pct_per_channel']:reasons.append('missing_threshold_exceeded')
    if non_finite:reasons.append('nonfinite_signal_values_no_interpolation')
    duration=float((step[-1]-step[0])*settings['step_to_seconds']) if dt_valid else float('nan')
    return {'decision':'hold_for_review' if reasons else 'proceed',
            'reason':';'.join(reasons) if reasons else 'passed',
            'irregular_intervals':irregular, 'max_missing_percentage':float(nan_pct.max()),
            'critical_issue':bool(missing_critical),'start_time_s':float(step[0]*settings['step_to_seconds']) if rows and np.isfinite(step[0]) else np.nan,
            'end_time_s':float(step[-1]*settings['step_to_seconds']) if rows and np.isfinite(step[-1]) else np.nan,
            'duration_seconds':duration,
            'completeness':'unknown_no_scenario_protocol'}

def full_duration_features(segment, settings):
    """One row per uninterrupted scenario occurrence, using its full time span.
    12 features per channel, original PML feature semantics; no mathematical integration.
    """
    t=segment[settings['step_column']].to_numpy(dtype=float)*settings['step_to_seconds']
    delta=np.diff(t)
    if len(t)<3 or not np.isfinite(t).all() or not (delta>0).all():
        raise ValueError('Unsafe timestamps for derivatives')
    out={}
    for name in SIGNALS:
        v=segment[name].to_numpy(dtype=float)
        if not np.isfinite(v).all(): raise ValueError(f'Invalid measurement: {name}')
        d=np.diff(v)/delta
        out.update({f'{name}_mean':float(np.mean(v)), f'{name}_std':float(np.std(v,ddof=1)),
                    f'{name}_rms':float(np.sqrt(np.mean(v*v))), f'{name}_min':float(np.min(v)),
                    f'{name}_max':float(np.max(v)),
                    f'{name}_q0.25':float(np.quantile(v,.25)),
                    f'{name}_q0.5':float(np.quantile(v,.5)),
                    f'{name}_q0.75':float(np.quantile(v,.75)),
                    f'{name}_derivative_mean':float(np.mean(d)),
                    f'{name}_derivative_std':float(np.std(d,ddof=1)),
                    f'{name}_derivative_min':float(np.min(d)),
                    f'{name}_derivative_max':float(np.max(d))})
    return out
