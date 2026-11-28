"""Measured local engineering checks, not a maliciousness benchmark."""
import json,time,platform,statistics,hashlib,pathlib,sys,importlib.metadata
from preshield.local_evm import Lab,LocalAdapter
from preshield.engine import analyze
ROOT=pathlib.Path(__file__).resolve().parents[1]
def cases(l):
 return [
 ('native_transfer','benign',l.request(to=l.recipient,value=10**12),{'ETH:'+l.owner:10**12},False,False),
 ('token_transfer','benign',l.request(l.token,'transfer',(l.recipient,10**18)),{f'{l.token.address}:{l.owner}':10**18},False,False),
 ('limited_approval','exposure',l.request(l.token,'approve',(l.recipient,10*10**18)),{},False,False),
 ('unlimited_approval','high_exposure',l.request(l.token,'approve',(l.recipient,2**256-1)),{},False,False),
 ('nft_operator','high_exposure',l.request(l.nft,'setApprovalForAll',(l.recipient,True)),{},False,False),
 ('deposit_extra','intent_mismatch',l.request(l.vault,'deposit',(10*10**18,)),{f'{l.token.address}:{l.owner}':10*10**18},False,False),
 ('state_sensitive','reliability',l.request(l.vault,'deposit',(10*10**18,)),{f'{l.token.address}:{l.owner}':10*10**18},True,False),
 ('batch','benign_batch',l.request(l.vault,'batch',([l.recipient],[10**18])),{f'{l.token.address}:{l.owner}':10**18},False,False),
 ('simulation_unavailable','failure',l.request(l.token,'transfer',(l.recipient,10**18)),{},False,True),
 ('nft_transfer','benign',l.request(l.nft,'safeTransferFrom',(l.owner,l.recipient,1)),{},False,False)]
def main():
 l=Lab();records=[];t=time.time();modules=['semantics','permissions','simulation','static','historical','ml']
 modes={'hybrid':modules,'rules':['semantics','permissions'],'simulation':['semantics','simulation'],'static':['semantics','static'],'historical':['semantics','historical'],'ml':['semantics','ml']}
 modes.update({'minus_'+m:[v for v in modules if v!=m] for m in ['permissions','simulation','static','historical','ml']})
 for name,category,tx,intent,probe,fail in cases(l):
  snap=l.tester.take_snapshot()
  if name=='deposit_extra':l.vault.functions.setExtra(True).transact({'from':l.owner})
  before=LocalAdapter(l).observe(tx)
  for mode,enabled in modes.items():
   result=analyze(tx,LocalAdapter(l,intent,probe,fail),enabled)
   assert LocalAdapter(l).observe(tx)==before,'Simulation changed persistent state'
   records.append({'case':name,'category':category,'mode':mode,'result':result})
  l.tester.revert_to_snapshot(snap)
 # Repeated warm runs on one request measure within-fixture latency only, not independent samples.
 latency=[];tx=l.request(l.token,'transfer',(l.recipient,10**18))
 for _ in range(20):latency.append(analyze(tx,LocalAdapter(l,{f'{l.token.address}:{l.owner}':10**18}))['latency_ms'])
 def pct(xs,p):
  xs=sorted(xs);i=(len(xs)-1)*p;lo=int(i);hi=min(lo+1,len(xs)-1);return xs[lo]+(xs[hi]-xs[lo])*(i-lo)
 stats={m:{'mean':statistics.mean([r[m] for r in latency]),'median':statistics.median([r[m] for r in latency]),'p95':pct([r[m] for r in latency],.95),'p99':pct([r[m] for r in latency],.99)} for m in latency[0]}
 hybrid={r['case']:r['result'] for r in records if r['mode']=='hybrid'}
 checks={'unlimited_exposure':hybrid['unlimited_approval']['permissions'][0]['unlimited'],'nft_permission':hybrid['nft_operator']['permissions'][0]['kind']=='operator_permission','extra_asset_observed':bool(hybrid['deposit_extra']['simulation'].get('unexpected_effects')),'feasible_divergence':bool(hybrid['state_sensitive']['simulation'].get('feasible_divergence')),'provider_failure_unknown':hybrid['simulation_unavailable']['risk']['decision']=='UNKNOWN','no_malicious_label_for_unlimited':hybrid['unlimited_approval']['risk']['maliciousness']=='unknown','verified_fixture_batch_decoded':hybrid['batch']['decoded']['certainty']=='verified_fixture_abi','native_value_observed':any(c['key']=='ETH:'+l.recipient and c['delta']==str(10**12) for c in hybrid['native_transfer']['simulation']['changes']),'trained_ml_attached':hybrid['token_transfer']['ml']['contracts'][0]['status']=='scored'}
 summary={'schema_version':1,'study_type':'controlled engineering evaluation','real_world_classifier_metrics':None,'timestamp':t,'machine':platform.platform(),'python':sys.version,'versions':{p:importlib.metadata.version(p) for p in ['web3','eth-tester','py-evm']},'protocol_sha256':hashlib.sha256((ROOT/'docs/protocol.md').read_bytes()).hexdigest(),'cases':len(hybrid),'evaluations':len(records),'checks':checks,'latency_ms':stats,'latency_repeats':20,'latency_scope':'Single fixture, warm sequential local EVM. No network/provider latency. p99 unstable at n=20.','limitations':['Hand-authored cases; no independent attack families.','Probe knows the fixture setter; not a general simulation-evasion detector.','Historical module has no records, so this ablation cannot establish its contribution.','Static opcode candidate is coarse, not a published static-analysis reproduction.']}
 for folder in ['artifacts/metrics','dist/data']: (ROOT/folder).mkdir(parents=True,exist_ok=True);(ROOT/folder/'controlled.json').write_text(json.dumps(summary,indent=2));(ROOT/folder/'cases.json').write_text(json.dumps(records,indent=2))
 print(json.dumps(summary,indent=2));assert all(checks.values())
if __name__=='__main__':main()
