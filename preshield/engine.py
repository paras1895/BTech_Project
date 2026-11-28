import time,hashlib,json
from .decoder import decode
from .permissions import analyze as permission_analysis
from .static_analysis import analyze as static_analysis
from .risk import fuse
from .ml import predict

def analyze(tx,adapter, enabled=None):
 enabled=set(enabled if enabled is not None else ['semantics','permissions','simulation','static','historical','ml']);timings={};start=time.perf_counter()
 def run(name,fn,empty):
  t=time.perf_counter()
  try:r=fn() if name in enabled else empty
  except Exception as e:r={**empty,'status':'unavailable','error':type(e).__name__}
  timings[name]=(time.perf_counter()-t)*1000;return r
 # Adapter establishes a consistent snapshot before the request; no user-supplied evidence trusted.
 t=time.perf_counter();context=adapter.context(tx);timings['context']=(time.perf_counter()-t)*1000
 t=time.perf_counter();d=decode(tx,context.get('token_standard'),context.get('contract_type'));timings['semantics']=(time.perf_counter()-t)*1000
 t=time.perf_counter();p=permission_analysis(d,context) if 'permissions' in enabled else [];timings['permissions']=(time.perf_counter()-t)*1000
 s=run('simulation',lambda:adapter.simulate(tx),{'status':'unavailable','effects_complete':False})
 a=run('static',lambda:static_analysis(context.get('code','0x')),{'status':'unavailable','candidate':False})
 h=run('historical',lambda:adapter.history(tx),{'status':'unavailable','records':[]})
 def model_evidence():
  contracts=context.get('related_contracts',[{'address':tx['to'],'role':'target','code':context.get('code','0x')}])
  return {'status':'available','contracts':[{'address':c['address'],'role':c['role'],**predict(c['code'])} for c in contracts]}
 m=run('ml',model_evidence,{'status':'unavailable','contracts':[]})
 t=time.perf_counter();r=fuse(d,p,s,a,h,m);timings['fusion']=(time.perf_counter()-t)*1000;timings['total']=(time.perf_counter()-start)*1000
 return {'schema_version':2,'request':tx,'request_digest':hashlib.sha256(json.dumps(tx,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'snapshot':context.get('snapshot'),'decoded':d,'permissions':p,'simulation':s,'static':a,'historical':h,'ml':m,'risk':r,'latency_ms':timings,'analyzed_at':time.time()}
