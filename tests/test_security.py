import json
import pytest
from preshield.decoder import decode,MAX_UINT
from preshield.permissions import analyze
from preshield.static_analysis import analyze as scan
from preshield.risk import fuse
from preshield.historical import lookup
A='0x'+'11'*20
B='0x'+'22'*20
def tx(data):return {'from':A,'to':B,'data':data,'value':'0x0'}
def abi(selector,*words):return '0x'+selector+''.join(format(w,'064x') for w in words)
@pytest.mark.parametrize('data',['0x1','0xzz','0x095ea7b3','0xa22cb465'+'0'*64+format(2,'064x')])
def test_reject_malformed(data):
 with pytest.raises(ValueError):decode(tx(data))
def test_ambiguous_approval_not_falsely_erc20():
 d=decode(tx(abi('095ea7b3',int(A,16),MAX_UINT)));assert d['warnings'];assert analyze(d,{})[0]['kind']=='ambiguous_approval'
def test_exposure_capped_at_current_balance():
 d=decode(tx(abi('095ea7b3',int(A,16),MAX_UINT)),'ERC20');p=analyze(d,{'balance':70,'allowance':0})[0];assert p['currently_exposed_raw']=='70';assert p['unlimited']
def test_increase_uses_old_allowance():
 d=decode(tx(abi('39509351',int(A,16),20)),'ERC20');assert analyze(d,{'balance':70,'allowance':15})[0]['requested_allowance_raw']=='35'
def test_unknown_allowance_not_zero():
 d=decode(tx(abi('39509351',int(A,16),20)),'ERC20');assert analyze(d,{})[0]['requested_allowance_raw'] is None
def test_push_data_not_opcode():
 assert not scan('0x635443575400')['candidate']
def test_static_state_not_malicious():
 a=scan('0x545700');r=fuse({'function':'transfer'},[],{'status':'success'},a,{'records':[]});assert r['maliciousness']=='unknown';assert r['decision']=='UNKNOWN'
def test_future_label_excluded(tmp_path):
 p=tmp_path/'labels.json';p.write_text(json.dumps([{'address':A,'known_at':200,'validated':True,'source':'fixture','label':'malicious'}]));assert not lookup(A,100,p)['records'];assert lookup(A,200,p)['records']
def test_revocation_not_high_exposure():
 d=decode(tx(abi('a22cb465',int(A,16),0)));assert analyze(d,{})==[]
def test_dynamic_offset_bounds():
 with pytest.raises(ValueError):decode(tx(abi('b88d4fde',int(A,16),int(B,16),1,999)))
def test_api_no_rpc_and_no_extra_evidence(monkeypatch):
 from fastapi.testclient import TestClient
 from backend.app import app
 c=TestClient(app);monkeypatch.delenv('PRESHIELD_RPC_URL',raising=False)
 assert c.get('/api/health').status_code==200
 assert c.post('/api/analyze',json={'sender':A,'to':B}).status_code==503
 assert c.post('/api/analyze',json={'sender':A,'to':B,'feasible_divergence':True}).status_code==422
 assert c.post('/api/analyze',json={'sender':A,'to':B,'authorizationList':[]}).status_code==422
