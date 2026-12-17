"""One command, from raw recordings to individual-feature classification outputs."""
import argparse
import json
import sys
import hashlib
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd
import numpy as np
from config.settings import ROOT,SETTINGS
from src.import_data import matching_index,raw_files,load_recording
from src.processing import segment_recording,assess_segment,full_duration_features
from src.modeling import run_models
from src.reporting import make_reports


def main(argv=None):
    ap=argparse.ArgumentParser(description='Driving-simulator pipeline: full-duration scenario features and single-feature classification')
    ap.add_argument('--check',action='store_true',help='Check input files and metadata table; no processing')
    ap.add_argument('--scenario',help='For test runs only: train ML on one named scenario e.g. S3')
    ap.add_argument('--models',default=None,help='Comma-separated logistic,rf,svm (default: all)')
    ap.add_argument('--max-features',type=int,default=None,help='Smoke-test only: limit number of feature columns in ML')
    ap.add_argument('--skip-ml',action='store_true',help='Import and produce full-duration features without training')
    args=ap.parse_args(argv)
    settings=SETTINGS.copy()
    if args.models:settings['models']=[v.strip() for v in args.models.split(',')]
    if args.max_features is not None and args.max_features<1:ap.error('--max-features must be positive')
    files=raw_files(settings['raw_dir'])
    if not files:raise FileNotFoundError(f'No .xlsx/.xls/.csv recordings in {settings["raw_dir"]}')
    if len({p.stem.lower() for p in files}) != len(files):
        raise ValueError('Duplicate recording stems found (e.g. same recording .xlsx and .csv). Keep one format per recording.')
    matching=matching_index(settings['matching_file'],settings)
    selected=[p for p in files if settings['measurement_timepoint'].upper()=='ALL' or p.stem.upper().endswith('_'+settings['measurement_timepoint'].upper())]
    if not selected:raise ValueError('No raw files for configured timepoint')
    print(f'Raw files={len(files)} | selected {settings["measurement_timepoint"]}={len(selected)} | metadata entries={len(matching)}',flush=True)
    if args.check:
        for p in selected:
            if p.stem.lower() not in matching.index:print('MISSING MATCH:',p.name)
        if any(p.stem.lower() not in matching.index for p in selected):raise ValueError('Some input recordings have no metadata entry')
        print('CHECK PASSED: filenames matched. (Signal schema is checked during the full run.)')
        return
    settings['interim_dir'].mkdir(parents=True,exist_ok=True)
    settings['processed_dir'].mkdir(parents=True,exist_ok=True)
    settings['results_dir'].mkdir(parents=True,exist_ok=True)
    quality=[]; features=[]; import_log=[]; segment_tables=[]
    for i,path in enumerate(selected,1):
        print(f'Importing {i}/{len(selected)} {path.name}',flush=True)
        try:
            rec=load_recording(path,matching,settings)
        except Exception as exc:
            import_log.append({'file':path.name,'status':'ERROR','details':str(exc)})
            continue
        if rec is None:continue
        if rec['data'].empty:
            import_log.append({'file':path.name,'status':'EMPTY','details':'No rows'})
            continue
        import_log.append({'file':path.name,'status':'OK','details':f'{len(rec["data"])} rows'})
        segmentation=segment_recording(rec,settings)
        segment_tables.extend(segmentation)
        for seg in segmentation:
            cut=rec['data'].iloc[seg['start_row']:seg['end_row']+1]
            assessment=assess_segment(cut,settings)
            entry={**seg,**assessment};quality.append(entry)
            if assessment['decision']=='proceed':
                try:
                    feat=full_duration_features(cut,settings)
                    features.append({**entry,**feat})
                except Exception as exc:
                    quality[-1]['decision']='hold_for_review'
                    quality[-1]['reason']='feature_extraction_error:'+str(exc)
    pd.DataFrame(import_log).to_csv(settings['results_dir']/'import_report.csv',index=False)
    errors=[r for r in import_log if r['status'] != 'OK']
    if errors:print(f'WARNING: {len(errors)} recordings were not processed (EMPTY or ERROR). Inspect results/import_report.csv before presenting results.',flush=True)
    pd.DataFrame(segment_tables).to_csv(settings['interim_dir']/'scenario_boundaries.csv',index=False)
    qdf=pd.DataFrame(quality)
    if qdf.empty:raise RuntimeError('No nonempty readable recordings; see results/import_report.csv')
    qdf.to_csv(settings['processed_dir']/'scenario_quality_report.csv',index=False)
    qdf[qdf['decision']!='proceed'].to_csv(settings['processed_dir']/'held_segments.csv',index=False)
    fdf=pd.DataFrame(features)
    if fdf.empty:raise RuntimeError('No approved scenario observations; see quality report')
    fdf.to_csv(settings['processed_dir']/'full_duration_scenario_features.csv',index=False)
    # Parquet is a convenience representation; CSV is always emitted.
    try:fdf.to_parquet(settings['processed_dir']/'full_duration_scenario_features.parquet',index=False)
    except ImportError:print('Parquet skipped (pyarrow not installed); full CSV available.',flush=True)
    qdf.groupby(['scenario','decision'],dropna=False).size().rename('segments').reset_index().to_csv(settings['results_dir']/'quality_summary.csv',index=False)
    time_table=qdf[['file','participant','condition','measurement_timepoint','scenario','occurrence','start_row','end_row','rows','start_time_s','end_time_s','duration_seconds','decision']]
    time_table.to_csv(settings['results_dir']/'scenario_full_duration_summary.csv',index=False)
    meta_names={'file','participant','condition','route','measurement_timepoint','date','scenario','occurrence','start_row','end_row','rows','irregular_intervals','max_missing_percentage','critical_issue','start_time_s','end_time_s','duration_seconds','completeness','decision','reason'}
    numeric=[c for c in fdf if c not in meta_names]
    fdf[numeric].describe().T.rename_axis('feature').reset_index().to_csv(settings['results_dir']/'feature_statistics.csv',index=False)
    training=fdf.copy()
    if not settings['include_no_scenario_in_ml']:
        training=training[~training['scenario'].isin([settings['no_scenario_label'],'<MISSING>','nan'])].copy()
    if settings['classification_timepoint'].upper() != 'ALL':
        training=training[training['measurement_timepoint'].astype(str).str.upper()==settings['classification_timepoint'].upper()].copy()
    if args.scenario:training=training[training['scenario']==args.scenario].copy()
    if training.empty:raise RuntimeError('No scenario data eligible for classification')
    # Keep only intended 288 feature columns, excluding quality and duration metadata.
    model_columns=['file','participant','condition','route','measurement_timepoint','date','scenario','occurrence','start_row','end_row','rows','irregular_intervals','max_missing_percentage','critical_issue','start_time_s','end_time_s','duration_seconds','completeness']+numeric
    training=training[model_columns]
    manifest={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'settings':{k:str(v) if isinstance(v,Path) else v for k,v in settings.items()},
        'raw_files_selected':[p.name for p in selected], 'input_files_count':len(selected),
        'raw_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in selected},
        'import_issues':len(errors),'approved_segments':int((qdf['decision']=='proceed').sum()),'held_segments':int((qdf['decision']!='proceed').sum()),
        'classification_timepoint':settings['classification_timepoint'],'ml_scenario_rows':len(training),'ml_participants':training['participant'].nunique(),
        'ml_features':len(numeric),'full_duration_definition':'continuous scenario occurrence from first STEP to last STEP; no sliding windows or mathematical integration'}
    (settings['results_dir']/'reproducibility.json').write_text(json.dumps(manifest,indent=2,default=str),encoding='utf-8')
    if not args.skip_ml:
        ranking=run_models(training,settings,settings['results_dir'],scenario=args.scenario,max_features=args.max_features)
        make_reports(ranking,settings['results_dir'])
    print(f'FINISHED | imported OK: {sum(r["status"]=="OK" for r in import_log)} | approved segments: {len(fdf)} | held: {int((qdf["decision"]!="proceed").sum())} | results: {settings["results_dir"]}',flush=True)

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print(f'ERROR: {exc}',file=sys.stderr)
        raise
