"""Readable static reports and supporting transparency files."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def make_reports(ranking, out_dir):
    out_dir=Path(out_dir)
    if ranking.empty:return
    for model, subset in ranking.groupby('model'):
        # Mean performance over all individual statistical features per scenario; not winner selection.
        matrix=subset.pivot_table(index='statistic',columns='scenario',values='balanced_accuracy',aggfunc='mean')
        if matrix.empty:continue
        matrix.to_csv(out_dir/f'heatmap_{model}_values.csv')
        fig,ax=plt.subplots(figsize=(max(10,len(matrix.columns)*.75),max(6,len(matrix.index)*.48)))
        im=ax.imshow(matrix.to_numpy(),vmin=.3,vmax=.8,cmap='Blues',aspect='auto')
        ax.set_xticks(np.arange(len(matrix.columns)),matrix.columns,rotation=50,ha='right')
        ax.set_yticks(np.arange(len(matrix.index)),matrix.index)
        ax.set_title(f'{model.upper()} | mean balanced accuracy of single-feature models\n(full-duration scenario occurrences; averages across channels)')
        fig.colorbar(im,ax=ax,label='Balanced accuracy')
        fig.tight_layout();fig.savefig(out_dir/f'heatmap_{model}.png',dpi=180);plt.close(fig)
    top=ranking[ranking['rank_within_scenario_model']==1]
    lines=['# Individual-feature classification report','',
           'Each model uses exactly ONE statistical feature. Each observation summarizes the FULL duration of one continuous scenario occurrence.',
           'Only the configured classification measurement timepoint was analyzed. No mathematical signal integration or 10-second windowing was performed.',
           '', '## Top-scoring features (exploratory, selection-biased)',
           'These winners were selected from many comparisons and do not provide unbiased generalization estimates.']
    for _,r in top.iterrows():
        lines.append(f"- {r['scenario']} | {r['model']} | {r['feature']}: balanced accuracy {r['balanced_accuracy']:.3f}, ROC-AUC {r['roc_auc']:.3f}")
    lines+=['','## Limitations','- Predictive association does not establish a causal effect of the condition.',
            '- Selection of the best among many features/models can inflate apparent performance.',
            '- Participant-disjoint CV prevents participant overlap but does not guarantee external generalization.',
            '- Without an external protocol, scenario completeness cannot be proven from label transitions.',
            '- Full-duration statistics remove within-scenario temporal ordering and can be affected by duration.',
            '- Only the configured classification timepoint is analyzed; pooling timepoints changes the study population.',
            '- Fold metrics are not a corrected estimate after feature/model selection.',
            '- Missing or malformed signals are held rather than interpolated.']
    (out_dir/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
