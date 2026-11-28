"""Render reproducible tables and paper-ready plots from actual model outputs."""
import csv, json, pathlib, shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import precision_recall_curve
ROOT=pathlib.Path(__file__).resolve().parents[1]
s=json.loads((ROOT/'artifacts/metrics/ml.json').read_text());names=[n for n in s['models'] if n!='prior']
labels={'logistic_regression':'Logistic regression','decision_tree':'Decision tree','random_forest':'Random forest','extra_trees':'Extra Trees','hist_gradient_boosting':'Hist. gradient boost','gaussian_naive_bayes':'Gaussian NB','knn':'K-nearest neighbors'}
folder=ROOT/'artifacts/plots';folder.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
fig,ax=plt.subplots(figsize=(9,5));x=np.arange(len(names));width=.24
for offset,key,title,color in [(-1,'precision','Precision','#167d9a'),(0,'recall','Recall','#1cab8b'),(1,'pr_auc_ap','Average precision','#9b65c9')]:
 ax.bar(x+offset*width,[s['models'][n]['test'][key] for n in names],width,label=title,color=color)
ax.set_xticks(x,[labels[n] for n in names],rotation=25,ha='right');ax.set_ylim(0,1.08);ax.set_ylabel('Metric');ax.legend(loc='upper right',ncol=3);ax.set_title('Contract-label classification · fixed structural-group test split');fig.tight_layout()
for ext in ['svg','png']:fig.savefig(folder/f'model_comparison.{ext}',bbox_inches='tight')
plt.close(fig)
rows=list(csv.DictReader((ROOT/'artifacts/metrics/ml-test-predictions.csv').open()))
fig,ax=plt.subplots(figsize=(8,5))
for n in names:
 r=[r for r in rows if r['model']==n];y=[int(v['label']) for v in r];p=[float(v['score']) for v in r];precision,recall,_=precision_recall_curve(y,p)
 ax.step(recall,precision,where='post',label=labels[n],linewidth=1.5)
prevalence=s['dataset']['distributions']['test']['phishing']/s['dataset']['distributions']['test']['samples'];ax.axhline(prevalence,color='gray',linestyle='--',label='Test prevalence')
ax.set(xlabel='Recall',ylabel='Precision',xlim=(0,1),ylim=(0,1.03),title='Precision–recall curves · publisher labels');ax.legend(fontsize=8,loc='lower left');fig.tight_layout()
for ext in ['svg','png']:fig.savefig(folder/f'pr_curves.{ext}',bbox_inches='tight')
plt.close(fig)
fig,axes=plt.subplots(2,4,figsize=(12,6))
for ax,name in zip(axes.flat,names):
 cm=np.array(s['models'][name]['test']['confusion_matrix'],dtype=int);ax.imshow(cm,cmap='Blues');ax.set_title(labels[name],fontsize=10);ax.set_xticks([0,1],['No alert','Alert']);ax.set_yticks([0,1],['Unflagged','Phishing'])
 for (i,j),v in np.ndenumerate(cm):ax.text(j,i,str(v),ha='center',va='center',color='white' if v>cm.max()/2 else 'black')
axes.flat[-1].axis('off');fig.suptitle('Held-out confusion matrices · validation-selected thresholds');fig.tight_layout()
for ext in ['svg','png']:fig.savefig(folder/f'confusion_matrices.{ext}',bbox_inches='tight')
plt.close(fig)
fig,ax=plt.subplots(figsize=(7,5))
for n in names:
 bins=[b for b in s['models'][n]['calibration_bins'] if b['n']];ax.plot([b['mean_score'] for b in bins],[b['positive_fraction'] for b in bins],marker='.',label=labels[n])
ax.plot([0,1],[0,1],'--',color='gray');ax.set(xlabel='Mean model score',ylabel='Publisher-positive fraction',title='Reliability diagram · uncalibrated model outputs');ax.legend(fontsize=8);fig.tight_layout()
for ext in ['svg','png']:fig.savefig(folder/f'calibration.{ext}',bbox_inches='tight')
plt.close(fig)
table=[]
for name in names:
 m=s['models'][name];table.append({'model':name,'threshold':m['threshold'],**{k:m['test'][k] for k in ['precision','recall','f1','pr_auc_ap','roc_auc','fpr','fnr','brier']},'training_seconds':m['training_seconds'],'inference_p95_ms':m['inference_latency_ms']['p95']})
with (ROOT/'artifacts/metrics/ml-results.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
public=ROOT/'dist';(public/'plots').mkdir(exist_ok=True)
for p in folder.glob('*.svg'):shutil.copy2(p,public/'plots'/p.name)
shutil.copy2(ROOT/'artifacts/metrics/ml-results.csv',public/'data/ml-results.csv');shutil.copy2(ROOT/'data/manifests/ml-dataset.json',public/'data/ml-dataset.json')
text='# Trained model results\n\nGenerated from artifacts/metrics/ml.json. No metrics are manually entered.\n\nSeven fitted models; one additional prior reference. This is contract-label classification, not transaction maliciousness.\n\n| Model | Precision | Recall | F1 | Average precision | FPR |\n|---|---:|---:|---:|---:|---:|\n'
for row in table:text+='| '+row['model']+' | '+' | '.join(f'{row[k]:.4f}' for k in ['precision','recall','f1','pr_auc_ap','fpr'])+' |\n'
text+='\nGaussian Naive Bayes produced no validation-qualifying alert threshold. Its no-alert precision is reported as zero by convention; ranking metrics still describe its scores.\n'
text+='\nThe negative class is unflagged. Thresholds were selected using validation data. The seven-model extension was specified after the two initial models had been evaluated. It must not be described as a completely untouched confirmatory experiment.\n\n'
text+='\n'.join('- '+v for v in s['limitations'])+'\n'
(ROOT/'docs/ml-results.md').write_text(text)
print('Created measured comparison, PR, confusion, calibration plots; CSV table; results document.')
