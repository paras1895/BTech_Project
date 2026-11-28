"""Auditable logistic model inference; JSON parameters, no pickle loading."""
import functools, hashlib, json, math, pathlib, time
from .features import extract, NAMES, VERSION
ROOT = pathlib.Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT/'artifacts/models/contract_logistic.json'

@functools.lru_cache(maxsize=1)
def load_model():
    data = MODEL_PATH.read_bytes(); model = json.loads(data)
    if model['feature_version'] != VERSION or model['feature_names'] != NAMES:
        raise ValueError('Model and feature schema differ')
    model['artifact_sha256'] = hashlib.sha256(data).hexdigest()
    return model

def predict(code, model=None):
    start = time.perf_counter()
    try: model = model or load_model()
    except (OSError, ValueError): return {'status':'unavailable','alert':False,'reason':'Trained model unavailable or incompatible'}
    try: f = extract(code)
    except ValueError as e: return {'status':'unknown','alert':False,'reason':str(e)}
    base = {'model_id':model['model_id'],'model_sha256':model.get('artifact_sha256'),
        'target':'publisher phishing label versus unflagged contract bytecode',
        'score_meaning':'Uncalibrated corpus classifier output; not probability this transaction steals funds.',
        'threshold':model['threshold'], 'runtime_hash':f['runtime_hash'], 'alert':False}
    reason = None
    if not f['instruction_count']: reason = 'No runtime contract code'
    elif f['delegation_marker']: reason = 'Delegated account code requires implementation analysis'
    elif f['delegatecall']: reason = 'DELEGATECALL present; hidden implementation behavior is outside model coverage'
    elif not model['training_size_range'][0] <= f['size_bytes'] <= model['training_size_range'][1]: reason = 'Code length outside training range'
    if reason:
        return {**base,'status':'out_of_scope','reason':reason,'score':None,'latency_ms':(time.perf_counter()-start)*1000}
    terms = [(v-m)/s*c for v,m,s,c in zip(f['values'],model['mean'],model['scale'],model['coefficients'])]
    logit = model['intercept']+sum(terms)
    score = 1/(1+math.exp(-max(-700,min(700,logit))))
    top = sorted(range(len(terms)), key=lambda i:abs(terms[i]), reverse=True)[:6]
    return {**base,'status':'scored','score':score,'alert':model['threshold'] is not None and score >= model['threshold'],
        'features':{'code_bytes':f['size_bytes'],'instructions':f['instruction_count'],'metadata_removed':f['metadata_removed']},
        'explanation_type':'Exact standardized-feature contributions to logistic log-odds; associations, not causal evidence.',
        'contributions':[{'feature':NAMES[i],'value':f['values'][i],'contribution':terms[i]} for i in top],
        'latency_ms':(time.perf_counter()-start)*1000}
