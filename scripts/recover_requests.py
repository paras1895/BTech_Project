"""Acquire historical records read-only. Does NOT label or reconstruct exact pre-state."""
import argparse,json,pathlib,os,urllib.request,hashlib,time
p=argparse.ArgumentParser();p.add_argument('hash_file',type=pathlib.Path);p.add_argument('--limit',type=int,default=20);p.add_argument('--output',type=pathlib.Path,default=pathlib.Path('data/raw/recovered'));a=p.parse_args()
url=os.environ.get('PRESHIELD_ARCHIVE_RPC_URL')
if not url:raise SystemExit('Set PRESHIELD_ARCHIVE_RPC_URL to an authorized Ethereum mainnet archive RPC. No signing key needed.')
def rpc(method,params):
 req=urllib.request.Request(url,json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),{'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=20) as r:result=json.load(r)
 if 'error' in result:raise RuntimeError('RPC method failed: '+method)
 return result['result']
if rpc('eth_chainId',[])!='0x1':raise SystemExit('This acquisition script expects Ethereum mainnet (read-only).')
a.output.mkdir(parents=True,exist_ok=True)
for h in list(dict.fromkeys(a.hash_file.read_text().split()))[:a.limit]:
 if len(h)!=66 or not h.startswith('0x'):raise ValueError('Invalid transaction hash')
 int(h[2:],16);tx=rpc('eth_getTransactionByHash',[h]);receipt=rpc('eth_getTransactionReceipt',[h]);row={'hash':h,'transaction':tx,'receipt':receipt,'acquired_at':time.time(),'role':'unknown','maliciousness':'unknown','pre_state_reconstructed':False}
 if tx:
  row['block']=rpc('eth_getBlockByHash',[tx['blockHash'],True])
  try:row['trace']=rpc('debug_traceTransaction',[h,{'tracer':'callTracer','timeout':'10s','tracerConfig':{'withLog':True}}])
  except Exception:row['trace_status']='unavailable'
 b=json.dumps(row,sort_keys=True,indent=2).encode();(a.output/(h+'.json')).write_bytes(b)
 print(json.dumps({'hash':h,'sha256':hashlib.sha256(b).hexdigest(),'found':tx is not None,'exact_pre_state':False}))
