"""One single statistical feature at a time; participant-disjoint classification."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, confusion_matrix
from config.channels import COLUMN_MAPPING

METADATA = ['file','participant','condition','route','measurement_timepoint','date',
            'scenario','occurrence','start_row','end_row','rows',
            'irregular_intervals','max_missing_percentage','critical_issue',
            'start_time_s','end_time_s','duration_seconds','completeness']

def make_models(s):
    return {
        'logistic':make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000,random_state=s['random_seed'])),
        'rf':RandomForestClassifier(n_estimators=s['random_forest_trees'],min_samples_leaf=2,
                                    random_state=s['random_seed'],n_jobs=1),
        'svm':make_pipeline(StandardScaler(), SVC(kernel='rbf',C=1., gamma='scale'))
    }

def label_map(settings):
    cl=settings['class_labels']
    return {cl['negative']:0,cl['positive']:1}

def check_folds(part, settings):
    y=part['condition'].map(label_map(settings)).to_numpy()
    groups=part['participant'].astype(str).to_numpy()
    if not np.isin(y,[0,1]).all():return None,'invalid condition label'
    if len(set(groups[y==0]))<settings['cv_folds'] or len(set(groups[y==1]))<settings['cv_folds']:
        return None,'fewer than cv_folds distinct participants in one class'
    splitter=StratifiedGroupKFold(n_splits=settings['cv_folds'],shuffle=True,random_state=settings['random_seed'])
    folds=list(splitter.split(np.zeros((len(part),1)),y,groups))
    for i,(tr,te) in enumerate(folds,1):
        if set(groups[tr]) & set(groups[te]):raise AssertionError('Participant leakage detected')
        if len(set(y[tr]))<2 or len(set(y[te]))<2:
            return None,f'fold {i} does not contain both conditions in train and test'
    return folds,None

def run_models(table, settings, result_dir, model_names=None, scenario=None, max_features=None):
    result_dir=Path(result_dir); result_dir.mkdir(parents=True,exist_ok=True)
    models=make_models(settings)
    selected=model_names or settings['models']
    if any(n not in models for n in selected):raise ValueError('Models must be logistic,rf,svm')
    features=[c for c in table if c not in METADATA]
    if max_features is not None:features=features[:max_features]
    for f in features:
        if not pd.api.types.is_numeric_dtype(table[f]):raise ValueError(f'Non-numeric feature {f}')
    meta_channels = sorted(COLUMN_MAPPING.values(),key=len,reverse=True)
    fold_rows=[]; pred_rows=[]; skip_rows=[]; check_rows=[]
    groups=table.groupby('scenario',sort=True)
    for sn,(scenario_name,part) in enumerate(groups,1):
        if scenario and scenario_name!=scenario:continue
        part=part.reset_index(drop=True)
        folds, reason=check_folds(part,settings)
        if reason:
            skip_rows.append({'scenario':scenario_name,'samples':len(part), 'reason':reason})
            print('SKIPPED',scenario_name,reason,flush=True)
            continue
        y=part['condition'].map(label_map(settings)).to_numpy(dtype=int)
        people=part['participant'].astype(str).to_numpy()
        for k,(tr,te) in enumerate(folds,1):
            check_rows.append({'scenario':scenario_name,'fold':k,'train_rows':len(tr),'test_rows':len(te),
                'train_participants':len(set(people[tr])),'test_participants':len(set(people[te])),
                'participant_overlap':len(set(people[tr])&set(people[te])),
                'test_positive':int(sum(y[te]==1)),'test_negative':int(sum(y[te]==0))})
        print(f'[{sn}/{len(groups)}] {scenario_name}: {len(part)} rows, {len(features)} individual features, {len(selected)} models',flush=True)
        for fi,feature in enumerate(features,1):
            channel=next((c for c in meta_channels if feature.startswith(c+'_')),None)
            statistic=feature[len(channel)+1:] if channel else feature
            X=part[[feature]].to_numpy(dtype=float)
            for model_name in selected:
                for fold_no,(tr,te) in enumerate(folds,1):
                    # No fitting, scaling or imputation ever uses test participants.
                    clf=clone(models[model_name]);clf.fit(X[tr],y[tr]); yp=clf.predict(X[te])
                    score=clf.decision_function(X[te]) if hasattr(clf,'decision_function') else clf.predict_proba(X[te])[:,1]
                    tn,fp,fn,tp=confusion_matrix(y[te],yp,labels=[0,1]).ravel()
                    fold_rows.append({'scenario':scenario_name,'feature':feature,'channel':channel,
                        'statistic':statistic,'model':model_name,'fold':fold_no,
                        'samples':len(part),'participants':len(set(people)), 'feature_count':1,
                        'balanced_accuracy':balanced_accuracy_score(y[te],yp),'roc_auc':roc_auc_score(y[te],score),
                        'sensitivity':tp/(tp+fn),'specificity':tn/(tn+fp),
                        'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)})
                    if settings['save_predictions']:
                        for pos,idx in enumerate(te):
                            pred_rows.append({'scenario':scenario_name,'feature':feature,'model':model_name,
                                'fold':fold_no,'file':part.at[idx,'file'],'participant':people[idx],
                                'actual':int(y[idx]),'predicted':int(yp[pos]),'positive_class_score':float(score[pos])})
        # Completed scenarios checkpointed. Reruns intentionally replace files, not append.
        pd.DataFrame(fold_rows).to_csv(result_dir/'feature_fold_metrics.csv',index=False)
        if settings['save_predictions']:
            pd.DataFrame(pred_rows).to_csv(result_dir/'feature_predictions.csv',index=False)
    pd.DataFrame(skip_rows,columns=['scenario','samples','reason']).to_csv(result_dir/'skipped_scenarios.csv',index=False)
    pd.DataFrame(check_rows).to_csv(result_dir/'participant_validation_checks.csv',index=False)
    if not fold_rows:
        (result_dir/'NO_MODELS_TRAINED.txt').write_text('No eligible scenario had valid participant-disjoint folds; see skipped_scenarios.csv.\n')
        return pd.DataFrame()
    f=pd.DataFrame(fold_rows)
    ranking=f.groupby(['scenario','feature','channel','statistic','model'],as_index=False).agg(
        balanced_accuracy=('balanced_accuracy','mean'),balanced_accuracy_sd=('balanced_accuracy','std'),
        roc_auc=('roc_auc','mean'),roc_auc_sd=('roc_auc','std'),
        sensitivity=('sensitivity','mean'),specificity=('specificity','mean'),
        samples=('samples','first'),participants=('participants','first'),folds=('fold','count'))
    ranking=ranking.sort_values(['scenario','model','balanced_accuracy','roc_auc'],ascending=[True,True,False,False])
    ranking['rank_within_scenario_model']=ranking.groupby(['scenario','model']).cumcount()+1
    ranking.to_csv(result_dir/'feature_ranking_by_scenario.csv',index=False)
    ranking.loc[ranking['rank_within_scenario_model']==1].to_csv(result_dir/'best_feature_per_scenario_exploratory.csv',index=False)
    ranking.groupby(['model','statistic'],as_index=False).agg(mean_balanced_accuracy=('balanced_accuracy','mean'),
         mean_roc_auc=('roc_auc','mean'),comparisons=('feature','size')).to_csv(result_dir/'statistic_summary.csv',index=False)
    return ranking
