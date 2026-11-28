import json, os, pathlib
from urllib.parse import urlsplit
from fastapi import FastAPI, HTTPException, Request as HTTPRequest
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from preshield.engine import analyze
from preshield.rpc import RPCAdapter
from preshield.ml import load_model, predict
from preshield.static_analysis import analyze as scan
from backend.lab_service import service
from preshield.model_registry import compare, manifest

from backend.sweep import sweep

ROOT=pathlib.Path(__file__).resolve().parents[1]
app=FastAPI(title='PreShield',version='0.2.0')

@app.middleware('http')
async def same_origin(request:HTTPRequest,call_next):
    origin=request.headers.get('origin')
    if request.method=='POST' and origin and urlsplit(origin).netloc!=request.headers.get('host'):
        return JSONResponse({'detail':'Cross-origin analysis requests are disabled'},status_code=403)
    try: size=int(request.headers.get('content-length','0'))
    except ValueError: return JSONResponse({'detail':'Invalid content length'},status_code=400)
    if size>400000:
        return JSONResponse({'detail':'Request too large'},status_code=413)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    if request.url.path.startswith('/api/'): response.headers['Cache-Control']='no-store'
    return response

class Strict(BaseModel): model_config=ConfigDict(extra='forbid')
class TransactionRequest(Strict):
    sender:str=Field(pattern=r'^0x[0-9a-fA-F]{40}$')
    to:str=Field(pattern=r'^0x[0-9a-fA-F]{40}$')
    data:str=Field(default='0x',pattern=r'^0x(?:[0-9a-fA-F]{2})*$',max_length=262146)
    value:str=Field(default='0x0',pattern=r'^0x[0-9a-fA-F]{1,64}$')
    chain_id:int|None=None
    intent_limits:dict[str,str]|None=Field(default=None,max_length=20)
class ContractRequest(Strict):
    bytecode:str=Field(pattern=r'^0x(?:[0-9a-fA-F]{2})*$',max_length=262146)
    compare_models:bool=False
class CaseRequest(Strict): case:str=Field(max_length=64); mode:str=Field(default='hybrid',max_length=64)
class ReviewRequest(Strict): review_token:str=Field(max_length=100)
#new code
class SweepRequest(Strict):
    address: str | None = Field(default=None, pattern=r'^0x[0-9a-fA-F]{40}$')
    bytecode: str | None = Field(default=None, pattern=r'^0x(?:[0-9a-fA-F]{2})*$', max_length=262146)
    sender: str | None = Field(default=None, pattern=r'^0x[0-9a-fA-F]{40}$')
    chain_id: int | None = None

@app.get('/api/health')
def health():
    try: model=load_model(); ml={'ready':True,'id':model['model_id'],'sha256':model['artifact_sha256']}
    except Exception: ml={'ready':False}
    return {'status':'ok','mode':'read-only RPC analyzer and isolated local test lab','ml':ml,
        'rpc_configured':bool(os.environ.get('PRESHIELD_RPC_URL')),'rpc_reachable':'not checked by health endpoint',
        'signatures_supported':False,'local_lab':True}
@app.post('/api/analyze')
def inspect(req:TransactionRequest):
    try:
        adapter=RPCAdapter(intent=req.intent_limits)
        if req.chain_id is not None and req.chain_id!=adapter.chain:raise ValueError('Analyzer chain differs from requested chain')
        return analyze({'from':req.sender,'to':req.to,'data':req.data,'value':req.value},adapter)
    except ValueError as e: raise HTTPException(422,str(e))
    except Exception: raise HTTPException(503,'RPC analysis unavailable. Local lab and contract ML remain available. No safety conclusion.')
@app.post('/api/contract/analyze')
def contract(req:ContractRequest):
    return {'ml':predict(req.bytecode),'models':compare(req.bytecode) if req.compare_models else [],'static':scan(req.bytecode),'scope':'Supplied runtime code only; provenance and transaction effects are not established.'}
@app.get('/api/models')
def models_info():
    try:return manifest()
    except OSError:raise HTTPException(503,'Trained comparison models unavailable')
@app.get('/api/model')
def model_info():
    try:return load_model()
    except Exception:raise HTTPException(503,'Trained model unavailable')
@app.get('/api/research/ml')
def ml_results(): return json.loads((ROOT/'artifacts/metrics/ml.json').read_text())
@app.get('/api/lab')
def lab_info(): return service.info()
@app.post('/api/lab/reset')
def lab_reset(): return service.reset()
@app.post('/api/lab/analyze')
def lab_analyze(req:CaseRequest):
    try:return service.review(req.case,req.mode)
    except ValueError as e:raise HTTPException(422,str(e))
@app.post('/api/lab/reject')
def lab_reject(req:ReviewRequest):
    try:return service.finish(req.review_token)
    except ValueError as e:raise HTTPException(409,str(e))
@app.post('/api/lab/execute')
def lab_execute(req:ReviewRequest):
    try:return service.finish(req.review_token,execute=True)
    except ValueError as e:raise HTTPException(409,str(e))

# new code
@app.post('/api/contract/sweep')
def contract_sweep(req: SweepRequest):
    bytecode = req.bytecode
    if not bytecode and req.address:
        try:
            adapter = RPCAdapter(intent=None)
            code = adapter.rpc('eth_getCode', [req.address, adapter.tag])
            if not code or code == '0x':
                raise ValueError('No contract code at that address on the configured chain')
            bytecode = code
        except Exception as e:
            raise HTTPException(422, f'Cannot fetch bytecode: {type(e).__name__}: {e}')
    if not bytecode:
        raise HTTPException(422, 'Provide either address or bytecode')
    try:
        return sweep(req.address, bytecode, req.sender, req.chain_id)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(503, f'Sweep failed: {type(e).__name__}: {e}')

app.mount('/',StaticFiles(directory=ROOT/'dist',html=True),name='frontend')
