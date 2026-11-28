"""Controlled EVM adapter. Snapshot execution is isolated and always rolled back."""
import json,pathlib
from .contracts import identify
from web3 import Web3,EthereumTesterProvider
from eth_tester import EthereumTester,PyEVMBackend
class Lab:
 def __init__(self):
  self.tester=EthereumTester(backend=PyEVMBackend());self.w3=Web3(EthereumTesterProvider(self.tester));self.owner,self.recipient=self.w3.eth.accounts[:2]
  def deploy(name,args=()):
   a=json.loads((pathlib.Path(__file__).resolve().parents[1]/'artifacts/contracts'/f'{name}.json').read_text());c=self.w3.eth.contract(abi=a['abi'],bytecode=a['bytecode']);h=c.constructor(*args).transact({'from':self.owner});addr=self.w3.eth.wait_for_transaction_receipt(h).contractAddress;return self.w3.eth.contract(address=addr,abi=a['abi'])
  self.token=deploy('DemoToken');self.other=deploy('DemoToken');self.nft=deploy('DemoNFT');self.vault=deploy('DemoVault',(self.token.address,self.other.address))
  for token in [self.token,self.other]:token.functions.approve(self.vault.address,2**256-1).transact({'from':self.owner})
  self.tokens=[self.token,self.other];self.standard={self.token.address.lower():'ERC20',self.other.address.lower():'ERC20',self.nft.address.lower():'ERC721'}
 def request(self,contract=None,function=None,args=(),value=0,to=None):
  return {'from':self.owner,'to':to or contract.address,'data':getattr(contract.functions,function)(*args)._encode_transaction_data() if function else '0x','value':hex(value)}
class LocalAdapter:
 def __init__(self,lab,intent=None,probe=False,unavailable=False):self.lab=lab;self.intent=intent;self.probe=probe;self.unavailable=unavailable
 def context(self,tx):
  w=self.lab.w3;b=w.eth.get_block('latest');ctx={'code':w.eth.get_code(tx['to']).hex(),'token_standard':self.lab.standard.get(tx['to'].lower()),'snapshot':{'chain_id':w.eth.chain_id,'block_number':b.number,'block_hash':b.hash.hex(),'timestamp':b.timestamp,'provider':'PyEVM local ephemeral','state':'latest local pre-request'}}
  if ctx['token_standard']=='ERC20':
   ctx['token_symbol']='DEMO';ctx['token_decimals']=18
   token=next(t for t in self.lab.tokens if t.address.lower()==tx['to'].lower());ctx['balance']=token.functions.balanceOf(tx['from']).call()
   if tx['data'][2:10] in ['095ea7b3','39509351']:
    spender=Web3.to_checksum_address('0x'+tx['data'][34:74]);ctx['allowance']=token.functions.allowance(tx['from'],spender).call()
  ctx['contract_type']=identify(ctx['code'])
  ctx['related_contracts']=[{'address':tx['to'],'role':'target','code':ctx['code']}]
  if tx['data'][2:10] in ['095ea7b3','39509351','a22cb465'] and len(tx['data'])>=74:
   address=Web3.to_checksum_address('0x'+tx['data'][34:74]);ctx['related_contracts'].append({'address':address,'role':'permission recipient','code':w.eth.get_code(address).hex()})
  return ctx
 def history(self,tx):return {'status':'unavailable','records':[],'reason':'No real-world historical labels for controlled fixtures.'}
 def observe(self,tx):
  l=self.lab;w=l.w3;addresses=[tx['from'],tx['to'],l.recipient,l.vault.address];addresses=list(dict.fromkeys(addresses));obs={}
  for t in l.tokens:
   for a in addresses:obs[f'{t.address}:{a}']=t.functions.balanceOf(a).call()
  obs['nft_owner']=l.nft.functions.ownerOf(1).call();obs['nft_operator']=l.nft.functions.isApprovedForAll(l.owner,l.recipient).call()
  for t in l.tokens:
   for a in [l.recipient,l.vault.address]:obs[f'allowance:{t.address}:{a}']=t.functions.allowance(l.owner,a).call()
  for a in addresses:obs[f'ETH:{a}']=w.eth.get_balance(a)
  return obs
 def execute(self,tx):
  l=self.lab;before=self.observe(tx);h=l.w3.eth.send_transaction({**tx,'value':int(tx['value'],16),'gas':1000000});r=l.w3.eth.wait_for_transaction_receipt(h);after=self.observe(tx);changes=[]
  for key,b in before.items():
   a=after[key]
   if key.startswith('ETH:') and key.split(':')[1]==tx['from']:a+=r.gasUsed*r.effectiveGasPrice
   if b!=a:changes.append({'key':key,'before':str(b),'after':str(a),'delta':str(a-b) if isinstance(a,int) and not isinstance(a,bool) else None})
  return {'status':'success' if r.status else 'revert','changes':changes,'gas_used':r.gasUsed,'effects_complete':tx['data']=='0x' and not l.w3.eth.get_code(tx['to']),'coverage':'Exact balance/allowance/NFT queries for the explicitly monitored fixture universe; not arbitrary assets.','logs_count':len(r.logs)}
 def simulate(self,tx):
  if self.unavailable:return {'status':'unavailable','effects_complete':False,'reason':'Controlled provider failure injection'}
  l=self.lab;outer=l.tester.take_snapshot()
  try:
   base=self.execute(tx)
   if self.intent is not None:
    base['unexpected_effects']=[c for c in base['changes'] if c['key'].endswith(':'+tx['from']) and not c['key'].startswith('allowance:') and c['delta'] is not None and int(c['delta'])<0 and -int(c['delta'])>self.intent.get(c['key'],0)]
   if self.probe:
    l.tester.revert_to_snapshot(outer);outer=l.tester.take_snapshot()
    l.vault.functions.setExtra(True).transact({'from':l.owner})
    alternate=self.execute(tx)
    if base['status']=='success' and alternate['status']=='success' and base['changes']!=alternate['changes']:
     base['feasible_divergence']={'transition':'controller calls DemoVault.setExtra(true)','actor':l.owner,'scope':'Controlled fixture-specific probe; NOT general evasion detection','baseline':base['changes'],'alternate':alternate['changes']}
   return base
  finally:l.tester.revert_to_snapshot(outer)
