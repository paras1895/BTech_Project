"""Evaluate independently adjudicated frozen predictions; never trains or creates labels."""
import argparse,json,csv,pathlib,random,statistics
from collections import defaultdict
p=argparse.ArgumentParser();p.add_argument('predictions',type=pathlib.Path);p.add_argument('--gate',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
g=json.loads(a.gate.read_text())
for key in ['independent_labels_verified','temporal_cutoffs_verified','family_splits_verified','threshold_frozen','exact_state_verified']:
 if g.get(key) is not True:raise SystemExit('Research gate incomplete: '+key)
if not g.get('adjudication_report') or not g.get('protocol_sha256'):raise SystemExit('Missing provenance')
rows=list(csv.DictReader(a.predictions.open()));required=['request_id','family','label','prediction','score','split','timestamp','source','label_known_at']
if not rows or not all(all(k in r for k in required) for r in rows):raise SystemExit('Missing required fields')
if len(set(r['request_id'] for r in rows))!=len(rows):raise SystemExit('Duplicate requests')
families=defaultdict(set)
for r in rows:
 if r['label'] not in ['0','1'] or r['prediction'] not in ['0','1','unknown']:raise SystemExit('Invalid labels/predictions')
 families[r['family']].add(r['split'])
 # This field records availability of model evidence labels, not a later outcome adjudication timestamp.
 if float(r['label_known_at'])>float(r['timestamp']):raise SystemExit('Future historical label used as input')
if any(len(v)>1 for v in families.values()):raise SystemExit('Family overlap across splits')
train=[float(r['timestamp']) for r in rows if r['split']=='train'];test=[r for r in rows if r['split']=='test']
if not test or (train and max(train)>=min(float(r['timestamp']) for r in test)):raise SystemExit('Temporal separation missing')
def metrics(rs):
 tp=sum(r['label']=='1' and r['prediction']=='1' for r in rs);fp=sum(r['label']=='0' and r['prediction']=='1' for r in rs);fn=sum(r['label']=='1' and r['prediction']!='1' for r in rs);tn=sum(r['label']=='0' and r['prediction']=='0' for r in rs)
 div=lambda x,y:x/y if y else None
 precision=div(tp,tp+fp);recall=div(tp,tp+fn);f1=div(2*tp,2*tp+fp+fn)
 return {'tp':tp,'fp':fp,'fn_including_abstained_positives':fn,'tn_decided':tn,'precision':precision,'recall_including_abstentions':recall,'f1':f1,'false_positive_rate':div(fp,sum(r['label']=='0' for r in rs)),'coverage':div(sum(r['prediction']!='unknown' for r in rs),len(rs))}
result=metrics(test);result['n']=len(test)
# AP uses ranked continuous scores, including tied scores as a single threshold.
ranked=sorted(test,key=lambda r:float(r['score']),reverse=True);positive=sum(r['label']=='1' for r in ranked);ap=0;tp=fp=prev=0
for score in sorted(set(float(r['score']) for r in ranked),reverse=True):
 group=[r for r in ranked if float(r['score'])==score];tp+=sum(r['label']=='1' for r in group);fp+=sum(r['label']=='0' for r in group)
 if positive:ap+=(tp-prev)/positive*tp/(tp+fp)
 prev=tp
result['average_precision']=ap if positive else None;result['pr_auc_definition']='Average precision; not trapezoidal PR area'
clusters=defaultdict(list)
for r in test:clusters[r['family']].append(r)
rng=random.Random(20260912);keys=list(clusters);boot=[]
for _ in range(1000):boot.append(metrics([r for k in rng.choices(keys,k=len(keys)) for r in clusters[k]]))
result['family_bootstrap_95_ci']={}
for m in ['precision','recall_including_abstentions','f1','false_positive_rate','coverage']:
 values=sorted(x[m] for x in boot if x[m] is not None)
 result['family_bootstrap_95_ci'][m]=[values[int(.025*(len(values)-1))],values[int(.975*(len(values)-1))]] if values else None
result['independent_families']=len(keys);result['gate']=g;a.output.write_text(json.dumps(result,indent=2))
