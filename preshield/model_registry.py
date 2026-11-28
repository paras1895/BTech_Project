"""Local comparison of the seven fitted estimators. Never accept model uploads."""
import functools, hashlib, json, time
from .features import extract, VERSION, NAMES
from .ml import ROOT, load_model, predict
NAMES_ALLOWED=('logistic_regression','decision_tree','random_forest','extra_trees','hist_gradient_boosting','gaussian_naive_bayes','knn')

def manifest():
    return json.loads((ROOT/'artifacts/models/manifest.json').read_text())

@functools.lru_cache(maxsize=7)
def load_estimator(name):
    if name not in NAMES_ALLOWED:raise ValueError('Unknown model')
    import joblib
    row=manifest()[name];path=ROOT/'artifacts/models'/(name+'.joblib')
    if row['file']!=path.name or hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
        raise ValueError('Model artifact integrity check failed')
    # Only project-created, hash-verified artifacts under a fixed local directory.
    package=joblib.load(path)
    if package['feature_version']!=VERSION or package['feature_names']!=NAMES:raise ValueError('Feature schema differs')
    return package

def compare(code):
    f=extract(code); result=[]
    reference=predict(code)
    if reference['status']!='scored':
        return [{'model_id':name,'status':reference['status'],'reason':reference.get('reason'),'score':None,'alert':False} for name in NAMES_ALLOWED]
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=2):
        for name in NAMES_ALLOWED:
            start=time.perf_counter()
            try:
                p=load_estimator(name);score=float(p['model'].predict_proba([f['values']])[0,1]);threshold=p['threshold']
                result.append({'model_id':name,'status':'scored','score':score,'threshold':threshold,'alert':threshold is not None and score>=threshold,'latency_ms':(time.perf_counter()-start)*1000})
            except (OSError,ValueError,KeyError):result.append({'model_id':name,'status':'unavailable','score':None,'alert':False})
    return result
