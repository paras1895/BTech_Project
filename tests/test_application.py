import gzip, hashlib, json, pathlib, time
import pytest
from fastapi.testclient import TestClient
from backend.app import app
from backend.lab_service import service
from preshield.decoder import decode
from preshield.permissions import analyze as permissions
from preshield.features import extract
from preshield.ml import predict, load_model
from preshield.model_registry import compare, manifest
from preshield.rpc import state_overrides, ZERO
from preshield.contracts import identify
from eth_abi import encode
ROOT=pathlib.Path(__file__).resolve().parents[1]
A='0x'+'11'*20
B='0x'+'22'*20

def test_lab_review_reject_execute_and_replay():
    with TestClient(app) as c:
        initial=c.post('/api/lab/reset').json()
        r=c.post('/api/lab/analyze',json={'case':'unlimited_approval'}).json()
        assert r['result']['permissions'][0]['unlimited']
        assert r['result']['ml']['contracts'][0]['status']=='scored'
        assert c.post('/api/lab/reject',json={'review_token':r['review_token']}).json()['broadcast'] is False
        assert c.post('/api/lab/execute',json={'review_token':r['review_token']}).status_code==409
        assert c.get('/api/lab').json()['owner_balance_raw']==initial['owner_balance_raw']
        r=c.post('/api/lab/analyze',json={'case':'token_transfer'}).json()
        receipt=c.post('/api/lab/execute',json={'review_token':r['review_token']}).json()
        assert receipt['status']=='confirmed' and receipt['public_chain_broadcast'] is False
        assert int(receipt['post_state']['owner_balance_raw'])==int(initial['owner_balance_raw'])-10**18
        assert c.post('/api/lab/execute',json={'review_token':r['review_token']}).status_code==409

def test_lab_expired_and_replaced_reviews():
    service.reset();r=service.review('native_transfer','hybrid');service.pending[r['review_token']]['expires']=time.monotonic()-1
    with pytest.raises(ValueError,match='expired'):service.finish(r['review_token'],True)
    first=service.review('native_transfer','hybrid');service.review('limited_approval','hybrid')
    with pytest.raises(ValueError,match='missing'):service.finish(first['review_token'],True)

def test_live_intent_mismatch_and_divergence():
    service.reset()
    a=service.review('deposit_extra','hybrid')['result'];assert a['simulation']['unexpected_effects'];assert a['risk']['decision']=='WARNING'
    b=service.review('state_sensitive','hybrid')['result'];assert b['simulation']['feasible_divergence'];assert not service.lab.vault.functions.extra().call()
    assert b['decoded']['certainty']=='verified_fixture_abi'

def test_fixed_origin_schema_and_rpc_boundary(monkeypatch):
    monkeypatch.delenv('PRESHIELD_RPC_URL',raising=False)
    with TestClient(app) as c:
        assert c.post('/api/lab/reset',headers={'Origin':'https://attacker.example'}).status_code==403
        assert c.post('/api/analyze',json={'sender':A,'to':B,'rpc_url':'http://localhost/private'}).status_code==422
        assert c.post('/api/analyze',json={'sender':A,'to':B}).status_code==503
        assert c.post('/api/contract/analyze',json={'bytecode':'0xzz'}).status_code==422
        assert c.post('/api/lab/analyze',json={'case':'unknown'}).status_code==422

def test_state_diff_cleared_slots_and_deleted_accounts():
    key='0x'+'01'.zfill(64)
    diff={'pre':{A:{'storage':{key:ZERO}},B:{'balance':'0x4'}},'post':{A:{'nonce':2}}}
    result=state_overrides(diff)
    assert result[A]['stateDiff'][key]==ZERO and result[A]['nonce']=='0x2'
    assert result[B]['state']=={} and result[B]['code']=='0x'

def test_batch_permission_and_malformed_arrays():
    approval=bytes.fromhex('095ea7b3')+encode(['address','uint256'],[B,2**256-1])
    data='0xac9650d8'+encode(['bytes[]'],[[approval]]).hex()
    r=decode({'from':A,'to':B,'data':data},'ERC20')
    assert permissions(r,{'balance':100})[0]['unlimited']
    malformed='0xc00c4e9e'+encode(['address[]','uint256[]'],[[A],[]]).hex()
    with pytest.raises(ValueError):decode({'from':A,'to':B,'data':malformed},contract_type='DemoVault')

def test_model_artifacts_and_seven_inference_results():
    assert len(manifest())==7
    example=next(e for e in json.loads((ROOT/'dist/data/ml-examples.json').read_text()) if e['inference']['status']=='scored')
    results=compare(example['code']);assert len(results)==7
    assert all(r['status']=='scored' and 0<=r['score']<=1 for r in results)
    lr=next(r for r in results if r['model_id']=='logistic_regression')
    assert abs(lr['score']-predict(example['code'])['score'])<1e-12

def test_corpus_integrity_and_disjoint_groups():
    m=json.loads((ROOT/'data/manifests/ml-dataset.json').read_text());data=(ROOT/m['corpus_file']).read_bytes()
    assert hashlib.sha256(data).hexdigest()==m['corpus_sha256']
    rows=[json.loads(r) for r in gzip.decompress(data).splitlines()];assert len(rows)==m['usable_rows']
    for key in ['runtime_hash','normalized_hash','structural_group']:
        seen={}
        for r in rows:
            assert seen.setdefault(r[key],r['split'])==r['split']

@pytest.mark.parametrize('code',['0x','0xef0100'+'11'*20,'0x600160006000600060006000f400'])
def test_no_ml_safety_claim_for_unsupported_code(code):
    r=predict(code);assert not r['alert'];assert r['status']=='out_of_scope'

def test_fixture_identity_includes_nonimmutable_code():
    service.reset();code='0x'+service.lab.w3.eth.get_code(service.lab.vault.address).hex().removeprefix('0x')
    assert identify(code)=='DemoVault'
    assert identify('0x00'+code[4:]) is None
