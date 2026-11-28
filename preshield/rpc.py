"""Bounded, read-only JSON-RPC analysis at a pinned block; no broadcasting."""
import json, os, re, time, urllib.request, pathlib
from .historical import lookup
from .decoder import decode
from .contracts import identify
ADDRESS=re.compile(r'^0x[0-9a-fA-F]{40}$')
ZERO='0x'+'0'*64

def state_overrides(diff):
    """Convert Geth prestateTracer diff output, including cleared storage slots."""
    pre,post=diff.get('pre',{}),diff.get('post',{})
    if len(set(pre)|set(post))>128: raise ValueError('State diff exceeds account limit')
    overrides={}
    for address in set(pre)|set(post):
        if not ADDRESS.fullmatch(address):raise ValueError('Invalid trace address')
        before,after=pre.get(address,{}),post.get(address,{})
        if address in pre and address not in post:
            overrides[address]={'balance':'0x0','nonce':'0x0','code':'0x','state':{}}
            continue
        change={k:after[k] for k in ['balance','nonce','code'] if k in after}
        if isinstance(change.get('nonce'),int):change['nonce']=hex(change['nonce'])
        storage={k:after.get('storage',{}).get(k,ZERO) for k in set(before.get('storage',{}))|set(after.get('storage',{}))}
        if len(storage)>4096:raise ValueError('State diff exceeds storage limit')
        if storage:change['stateDiff']=storage
        if change:overrides[address]=change
    return overrides

class RPCFailure(RuntimeError):
    def __init__(self,error):self.error=error;super().__init__('RPC request failed')

class RPCAdapter:
    def __init__(self,intent=None):
        self.url=os.environ.get('PRESHIELD_RPC_URL')
        if not self.url:raise RuntimeError('PRESHIELD_RPC_URL is not configured')
        self.deadline=time.monotonic()+45
        self.block=self.rpc('eth_getBlockByNumber',['latest',False]);self.tag=self.block['number'];self.chain=int(self.rpc('eth_chainId',[]),16)
        if self.chain not in [1,11155111,31337]:raise ValueError('Supported read-only chains: Ethereum, Sepolia, local 31337')
        self.registry={k.lower():v for k,v in json.loads(os.environ.get('PRESHIELD_TOKEN_REGISTRY','{}')).items() if ADDRESS.fullmatch(k) and v in ['ERC20','ERC721','ERC1155']}
        if len(self.registry)>20:raise ValueError('Monitor at most 20 registered assets per analysis')
        self.intent=None
        if intent is not None:
            self.intent={}
            for key,value in intent.items():
                if not re.fullmatch(r'(?:ETH|0x[0-9a-fA-F]{40}):0x[0-9a-fA-F]{40}',key) or not re.fullmatch(r'[0-9]{1,78}',value):raise ValueError('Invalid intent limit')
                self.intent[key.lower()]=int(value)
    def rpc(self,method,params):
        if method not in {'eth_chainId','eth_getBlockByNumber','eth_getCode','eth_call','debug_traceCall','eth_getBalance','eth_getTransactionCount','eth_getStorageAt'}:raise ValueError('Read-only method required')
        remaining=self.deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('Analysis deadline exceeded')
        req=urllib.request.Request(self.url,data=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=min(8,remaining)) as r:body=r.read(4*1024*1024+1)
        if len(body)>4*1024*1024:raise ValueError('RPC response exceeds limit')
        data=json.loads(body)
        if 'error' in data:raise RPCFailure(data['error'])
        return data['result']
    def call(self,to,data,overrides=None,sender=None):
        tx={'to':to,'data':data}
        if sender:tx['from']=sender
        params=[tx,self.tag]
        if overrides is not None:params.append(overrides)
        return self.rpc('eth_call',params)
    def context(self,tx):
        self.tx=tx
        code=self.rpc('eth_getCode',[tx['to'],self.tag])
        ctx={'code':code,'snapshot':{'chain_id':self.chain,'block_number':int(self.tag,16),'block_hash':self.block['hash'],'timestamp':int(self.block['timestamp'],16),'provider':'configured RPC (URL withheld)','state':'block end; prospective preview, not exact historical replay'}}
        ctx['token_standard']=self.registry.get(tx['to'].lower())
        ctx['contract_type']=identify(code)
        # Known local demo runtime is verified against our compiled artifact, never a client claim.
        for filename,standard in [('DemoToken','ERC20'),('DemoNFT','ERC721')]:
            p=pathlib.Path(__file__).resolve().parents[1]/'artifacts/contracts'/(filename+'.json')
            if p.exists() and json.loads(p.read_text()).get('runtime','').lower()==code.lower():
                ctx['token_standard']=standard;self.registry[tx['to'].lower()]=standard
                if standard=='ERC20':ctx['token_symbol']='DEMO';ctx['token_decimals']=18
        # Standard probes are interface evidence only; ERC20 needs a trusted registry.
        if not ctx['token_standard'] and code!='0x':
            for interface,standard in [('80ac58cd','ERC721'),('d9b67a26','ERC1155')]:
                try:
                    if int(self.call(tx['to'],'0x01ffc9a7'+interface+'0'*56),16)==1:
                        ctx['token_standard']=standard;break
                except Exception:pass
        if ctx['contract_type']=='DemoVault':
            from web3 import Web3
            for field in ['primary()','secondary()']:
                selector='0x'+Web3.keccak(text=field)[:4].hex().removeprefix('0x')
                try:
                    token='0x'+self.call(tx['to'],selector)[-40:]
                    if identify(self.rpc('eth_getCode',[token,self.tag]))=='DemoToken':self.registry[token.lower()]='ERC20'
                except Exception:pass
        d=decode(tx,ctx['token_standard'],ctx['contract_type']);related=[{'address':tx['to'],'role':'target','code':code}]
        recipient=d.get('arguments',{}).get('spender',d.get('arguments',{}).get('operator'))
        if recipient and recipient.lower()!=tx['to'].lower():
            related.append({'address':recipient,'role':'permission recipient','code':self.rpc('eth_getCode',[recipient,self.tag])})
        ctx['related_contracts']=related
        if ctx['token_standard']=='ERC20':
            try:
                ctx['balance']=int(self.call(tx['to'],'0x70a08231'+tx['from'][2:].lower().zfill(64)),16)
                if recipient:ctx['allowance']=int(self.call(tx['to'],'0xdd62ed3e'+tx['from'][2:].lower().zfill(64)+recipient[2:].zfill(64)),16)
            except Exception:ctx['permission_state_unavailable']=True
        self.ctx=ctx;self.decoded=d
        return ctx
    def history(self,tx):
        result=lookup(tx['to'],int(self.block['timestamp'],16),os.environ.get('PRESHIELD_LABELS_FILE'))
        try:
            result['snapshot_context']={'account_nonce':int(self.rpc('eth_getTransactionCount',[tx['to'],self.tag]),16),'native_balance_wei':str(int(self.rpc('eth_getBalance',[tx['to'],self.tag]),16)),'note':'Account nonce is not the count of all interactions. Contract age and campaign history are unknown.'}
        except Exception:result['context_status']='unavailable'
        return result
    def queries(self,tx):
        owner=tx['from']; word=lambda a:a[2:].lower().zfill(64); queries=[]
        for token,standard in self.registry.items():
            if standard=='ERC20':
                for address in dict.fromkeys([owner,tx['to']]):queries.append((f'{token}:{address}',token,'0x70a08231'+word(address)))
        standard=self.ctx.get('token_standard');a=self.decoded['arguments'];target=tx['to']
        if standard=='ERC20' and 'spender' in a:queries.append((f'allowance:{target}:{a["spender"]}',target,'0xdd62ed3e'+word(owner)+word(a['spender'])))
        if standard in ['ERC721','ERC1155'] and 'operator' in a:queries.append((f'operator:{target}:{a["operator"]}',target,'0xe985e9c5'+word(owner)+word(a['operator'])))
        if standard=='ERC721' and ('token_id' in a or 'amount_or_token_id' in a):queries.append((f'owner:{target}:{a.get("token_id",a.get("amount_or_token_id"))}',target,'0x6352211e'+hex(int(a.get('token_id',a.get('amount_or_token_id'))))[2:].zfill(64)))
        return queries
    def simulate(self,tx):
        result={'status':'unavailable','effects_complete':False,'coverage':'Pinned eth_call; optional trace and registered-asset state queries. Unmonitored assets remain unknown.'}
        try:result.update(status='success',return_data=self.rpc('eth_call',[tx,self.tag]))
        except RPCFailure as e:
            if 'revert' in str(e.error).lower():result['status']='revert'
            return result
        except Exception:return result
        try:
            trace=self.rpc('debug_traceCall',[tx,self.tag,{'tracer':'callTracer','timeout':'3s','tracerConfig':{'withLog':True}}]);result['trace']=trace
            if trace.get('error'):result['status']='revert';return result
        except Exception:result['trace_status']='unavailable'
        try:
            diff=self.rpc('debug_traceCall',[tx,self.tag,{'tracer':'prestateTracer','timeout':'3s','tracerConfig':{'diffMode':True}}])
            if not isinstance(diff.get('pre'),dict) or not isinstance(diff.get('post'),dict):raise ValueError('Unsupported trace format')
            overrides=state_overrides(diff);changes=[];errors=[]
            for key,token,data in self.queries(tx):
                try:
                    before=int(self.call(token,data,sender=tx['from']),16);after=int(self.call(token,data,overrides,tx['from']),16)
                    if before!=after:changes.append({'key':key,'before':str(before),'after':str(after),'delta':str(after-before)})
                except Exception:errors.append(key)
            # Native deltas from tracer state; sender gas normalization is not inferred.
            for address,post in diff['post'].items():
                if 'balance' in post:
                    before=diff['pre'].get(address,{}).get('balance')
                    if before is None:before=self.rpc('eth_getBalance',[address,self.tag])
                    if int(post['balance'],16)!=int(before,16):changes.append({'key':'ETH:'+address,'before':str(int(before,16)),'after':str(int(post['balance'],16)),'delta':str(int(post['balance'],16)-int(before,16)),'gas_inclusion':'provider trace accounting; not normalized'})
            result.update(changes=changes,state_diff_status='available',query_failures=errors,monitored_asset_count=len(self.registry))
            if self.intent is not None:
                result['intent_source']='caller supplied limits; authenticated user intent is not proven'
                result['unexpected_effects']=[c for c in changes if c['key'].lower().endswith(':'+tx['from'].lower()) and not c['key'].startswith(('allowance:','operator:','owner:','ETH:')) and int(c['delta'])<0 and -int(c['delta'])>self.intent.get(c['key'].lower(),0)]
        except Exception:result['state_diff_status']='unavailable'
        check=self.rpc('eth_getBlockByNumber',[self.tag,False])
        if check['hash']!=self.block['hash']:return {'status':'unavailable','effects_complete':False,'reason':'Block hash changed during analysis'}
        return result
