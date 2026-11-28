"""Train fixed baselines and evaluate the frozen, structurally grouped test set."""
import collections, csv, gzip, hashlib, importlib.metadata, json, pathlib, platform, sys, time
import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
    f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from preshield.features import extract, NAMES, VERSION
from preshield.ml import predict
ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20260914

def metrics(y, p, threshold, weights=None):
    pred = p >= threshold if threshold is not None else np.zeros(len(p),dtype=bool)
    tn,fp,fn,tp = confusion_matrix(y,pred,labels=[0,1],sample_weight=weights).ravel()
    return {'precision':float(precision_score(y,pred,zero_division=0,sample_weight=weights)),
        'recall':float(recall_score(y,pred,zero_division=0,sample_weight=weights)),
        'f1':float(f1_score(y,pred,zero_division=0,sample_weight=weights)),
        'pr_auc_ap':float(average_precision_score(y,p,sample_weight=weights)),
        'roc_auc':float(roc_auc_score(y,p,sample_weight=weights)) if len(set(y))==2 else None,
        'fpr':float(fp/(fp+tn)) if fp+tn else None,'fnr':float(fn/(fn+tp)) if fn+tp else None,
        'brier':float(brier_score_loss(y,p,sample_weight=weights)),
        'confusion_matrix':[[float(tn),float(fp)],[float(fn),float(tp)]]}

def select_threshold(y, p):
    candidates = []
    for t in np.round(np.arange(.50,1.,.01),2):
        m = metrics(y,p,t)
        if m['fpr'] <= .05: candidates.append((m['recall'],m['precision'],float(t)))
    return max(candidates)[2] if candidates else None

def bootstrap(y,p,groups,threshold):
    unique = sorted(set(groups)); by_group = {g:np.flatnonzero(groups==g) for g in unique}
    rng=np.random.default_rng(SEED); results=[]
    for _ in range(500):
        ix=np.concatenate([by_group[g] for g in rng.choice(unique,len(unique),replace=True)])
        if len(set(y[ix]))<2: continue
        results.append(metrics(y[ix],p[ix],threshold))
    return {'unit':'structural group','draws':500,'valid_draws':len(results),
        'intervals':{k:np.quantile([r[k] for r in results],[.025,.975]).tolist() for k in ['precision','recall','f1','pr_auc_ap','fpr']}}

def main():
    started=time.time(); dataset=json.loads((ROOT/'data/manifests/ml-dataset.json').read_text())
    source=ROOT/dataset['corpus_file']
    if hashlib.sha256(source.read_bytes()).hexdigest()!=dataset['corpus_sha256']:raise ValueError('Corpus hash mismatch')
    rows=[json.loads(line) for line in gzip.decompress(source.read_bytes()).splitlines()]
    splits={s:np.array([i for i,r in enumerate(rows) if r['split']==s]) for s in ['train','validation','test']}
    for key in ['runtime_hash','normalized_hash','structural_group']:
        sets=[{rows[i][key] for i in splits[s]} for s in splits]
        assert not (sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2]),key+' leakage'
    features=[extract(r['code']) for r in rows]; X=np.array([f['values'] for f in features]); y=np.array([r['label'] for r in rows]); tr,va,te=[splits[s] for s in splits]
    print('Frozen data:',dataset['distributions'],flush=True)
    models={'prior':DummyClassifier(strategy='prior'),
        'logistic_regression':make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=2000,random_state=SEED)),
        'decision_tree':DecisionTreeClassifier(max_depth=10,min_samples_leaf=5,class_weight='balanced',random_state=SEED),
        'random_forest':RandomForestClassifier(n_estimators=200,max_depth=16,min_samples_leaf=3,class_weight='balanced_subsample',random_state=SEED,n_jobs=2),
        'extra_trees':ExtraTreesClassifier(n_estimators=200,max_depth=16,min_samples_leaf=3,class_weight='balanced',random_state=SEED,n_jobs=2),
        'hist_gradient_boosting':HistGradientBoostingClassifier(max_iter=150,learning_rate=.1,max_leaf_nodes=15,l2_regularization=1,early_stopping=False,random_state=SEED),
        'gaussian_naive_bayes':make_pipeline(StandardScaler(),GaussianNB(var_smoothing=1e-8)),
        'knn':make_pipeline(StandardScaler(),KNeighborsClassifier(n_neighbors=15,weights='distance',n_jobs=2))}
    output=ROOT/'artifacts/metrics'; output.mkdir(parents=True,exist_ok=True)
    modeldir=ROOT/'artifacts/models'; modeldir.mkdir(parents=True,exist_ok=True)
    model_results={}; model_manifest={}; predictions=[]; chosen=None; group_array=np.array([rows[i]['structural_group'] for i in te]); group_counts=collections.Counter(group_array)
    group_weights=np.array([1/group_counts[g] for g in group_array])
    with threadpool_limits(limits=2):
        for name,model in models.items():
            print('Training',name,flush=True); t=time.perf_counter();model.fit(X[tr],y[tr]);duration=time.perf_counter()-t
            pv=model.predict_proba(X[va])[:,1]; threshold=select_threshold(y[va],pv)
            # No test prediction is made until this model's threshold is frozen.
            p=model.predict_proba(X[te])[:,1]
            result={'training_seconds':duration,'threshold':threshold,'validation':metrics(y[va],pv,threshold),
                'test':metrics(y[te],p,threshold),'test_at_0_5':metrics(y[te],p,.5),
                'test_group_balanced':metrics(y[te],p,threshold,group_weights),
                'confidence_95':bootstrap(y[te],p,group_array,threshold),
                'calibration_bins':[]}
            if name!='prior':
                file=modeldir/(name+'.joblib')
                package={'model':model,'threshold':threshold,'feature_names':NAMES,'feature_version':VERSION,'model_id':name,'dataset_sha256':dataset['corpus_sha256']}
                joblib.dump(package,file,compress=3)
                model_manifest[name]={'file':file.name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'threshold':threshold,'feature_version':VERSION,'dataset_sha256':dataset['corpus_sha256'],'training_seconds':duration}
            warm=[]
            for i in te[:50]:
                t=time.perf_counter();model.predict_proba(X[i:i+1]);warm.append((time.perf_counter()-t)*1000)
            result['inference_latency_ms']={k:float(v) for k,v in zip(['mean','median','p95','p99'],[np.mean(warm),*np.quantile(warm,[.5,.95,.99])])}
            result['latency_scope']='50 test rows, warm predict_proba calls; excludes bytecode extraction, networking and simulation; p99 unstable.'
            result['threshold_sensitivity']=[{'threshold':float(t),**{k:v for k,v in metrics(y[va],pv,float(t)).items() if k in ['precision','recall','f1','fpr']}} for t in [.5,.6,.7,.8,.9,.95,.99]]
            for a in np.arange(0,1,.1):
                mask=(p>=a)&(p<(a+.1) if a<.9 else p<=1)
                result['calibration_bins'].append({'lower':float(a),'n':int(mask.sum()),'mean_score':float(p[mask].mean()) if mask.any() else None,'positive_fraction':float(y[te][mask].mean()) if mask.any() else None})
            for i,s in zip(te,p):
                pred=int(threshold is not None and s>=threshold); label=rows[i]['label']
                predictions.append({'runtime_hash':rows[i]['runtime_hash'],'structural_group':rows[i]['structural_group'],'split':'test','label':label,'score':float(s),'prediction':pred,'model':name,'category':('TP' if pred else 'FN') if label else ('FP' if pred else 'TN')})
            model_results[name]=result
            if name=='logistic_regression':
                scaler,lr=model.steps[0][1],model.steps[1][1]
                chosen={'schema_version':1,'model_id':'preshield-contract-logistic-v1','algorithm':'logistic regression','feature_version':VERSION,'feature_names':NAMES,
                    'mean':scaler.mean_.tolist(),'scale':scaler.scale_.tolist(),'coefficients':lr.coef_[0].tolist(),'intercept':float(lr.intercept_[0]),'threshold':threshold,
                    'training_size_range':[min(features[i]['size_bytes'] for i in tr),max(features[i]['size_bytes'] for i in tr)],
                    'dataset_sha256':dataset['corpus_sha256'],'source':'https://zenodo.org/records/15076626','license':'CC-BY-4.0 data attribution; MIT original code',
                    'protocol_sha256':hashlib.sha256((ROOT/'docs/ml-protocol-v2.md').read_bytes()).hexdigest(),'seed':SEED,
                    'trained_at':started,'training_samples':len(tr),'validation_samples':len(va),'test_samples':len(te),
                    'scope':'Uncalibrated bytecode classifier; not a transaction maliciousness classifier','test_metrics':result['test']}
                # Verify exported arithmetic against sklearn before deployment.
                portable=1/(1+np.exp(-np.clip((X[te]-scaler.mean_)/scaler.scale_ @ lr.coef_[0]+lr.intercept_[0],-700,700)))
                assert np.max(np.abs(portable-p))<1e-12
                (modeldir/'contract_logistic.json').write_text(json.dumps(chosen,indent=2)+'\n')
            if name=='random_forest':
                # A JSON representation cannot execute Python code when read.
                trees=[{'children_left':e.tree_.children_left.tolist(),'children_right':e.tree_.children_right.tolist(),'feature':e.tree_.feature.tolist(),'threshold':e.tree_.threshold.tolist(),'value':e.tree_.value[:,0,:].tolist()} for e in model.estimators_]
                (modeldir/'contract_random_forest.json.gz').write_bytes(gzip.compress(json.dumps({'algorithm':'random_forest','trees':trees,'classes':[0,1],'threshold':threshold,'seed':SEED}).encode(),mtime=0))
            print(name,json.dumps(result['test']),flush=True)
    # Measured application inference includes feature extraction and coverage checks.
    deployed=[predict(rows[i]['code'],chosen) for i in te]
    times=[r['latency_ms'] for r in deployed]; eligible=np.array([r['status']=='scored' for r in deployed]); alerts=np.array([r['alert'] for r in deployed]); labels=y[te]
    primary=[p for p in predictions if p['model']=='logistic_regression']; examples=[]
    by_hash={r['runtime_hash']:r for r in rows}
    for kind in ['TP','TN','FP','FN']:
        for p in [p for p in primary if p['category']==kind][:2]:
            row=by_hash[p['runtime_hash']]; f=extract(row['code']); inference=predict(row['code'],chosen)
            examples.append({**p,'code':row['code'],'inference':inference,'code_bytes':f['size_bytes'],
                'interpretation':'Publisher-label agreement or disagreement on runtime code. No transaction intent or state is available; causal adjudication remains pending.'})
    model_bytes=(modeldir/'contract_logistic.json').read_bytes()
    summary={'schema_version':2,'study_type':'exploratory seven-model extension on released contract bytecodes','dataset':dataset,'protocol_file':'docs/ml-protocol-v2.md','protocol_sha256':chosen['protocol_sha256'],
        'seed':SEED,'started_at':started,'completed_at':time.time(),'python':sys.version,'platform':platform.platform(),
        'versions':{p:importlib.metadata.version(p) for p in ['scikit-learn','numpy','scipy','cbor2']},
        'models':model_results,'learned_model_count':7,'model_manifest':model_manifest,'deployed_model':'logistic_regression','model_sha256':hashlib.sha256(model_bytes).hexdigest(),
        'deployed_policy':{'eligible_samples':int(eligible.sum()),'total_test_samples':len(te),'coverage':float(eligible.mean()),
            'positive_alert_recall_all_samples':float(alerts[labels==1].mean()),'negative_alert_rate_all_samples':float(alerts[labels==0].mean()),
            'abstention_reasons':dict(collections.Counter(r.get('reason') for r in deployed if r['status']!='scored')),
            'inference_latency_ms':{k:float(v) for k,v in zip(['mean','median','p95','p99'],[np.mean(times),*np.quantile(times,[.5,.95,.99])])}},
        'limitations':['Unflagged controls are not independently proven benign.','Structural grouping controls exact opcode shapes, not all near-clones or campaigns.','No temporal validation or mainnet transaction replay study.','Classifier output is uncalibrated and tied to the curated class prevalence.','The UI deployment is a domain shift; controlled fixtures do not validate detector accuracy.','Contract classification does not establish transaction maliciousness or hybrid superiority.','Seven-model extension was specified after observing v1 LR/RF test results; this is exploratory, not an untouched preregistered comparison.'],
        'error_examples':[ {k:v for k,v in ex.items() if k!='code'} for ex in examples]}
    (output/'ml.json').write_text(json.dumps(summary,indent=2)+'\n')
    (modeldir/'manifest.json').write_text(json.dumps(model_manifest,indent=2)+'\n')
    with (output/'ml-test-predictions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(predictions[0]));w.writeheader();w.writerows(predictions)
    public=ROOT/'dist/data';public.mkdir(exist_ok=True)
    (public/'ml.json').write_bytes((output/'ml.json').read_bytes());(public/'contract-model.json').write_bytes(model_bytes)
    (public/'ml-examples.json').write_text(json.dumps(examples,indent=2)+'\n')
    print('Saved trained parameters, frozen predictions, measured metrics and error examples.',flush=True)
if __name__=='__main__': main()
