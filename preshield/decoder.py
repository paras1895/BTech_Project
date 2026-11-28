import re
MAX_UINT=(1<<256)-1
SIGNATURES={
 'a9059cbb':('transfer',['recipient','amount']),
 '095ea7b3':('approve',['spender','amount_or_token_id']),
 '23b872dd':('transferFrom',['owner','recipient','amount_or_token_id']),
 '39509351':('increaseAllowance',['spender','amount']),
 'a22cb465':('setApprovalForAll',['operator','approved']),
 '42842e0e':('safeTransferFrom',['owner','recipient','token_id']),
 'b88d4fde':('safeTransferFrom',['owner','recipient','token_id','bytes_offset']),
 'f242432a':('safeTransferFrom1155',['owner','recipient','token_id','amount','bytes_offset'])}
ADDRESS_FIELDS={'recipient','spender','owner','operator'}
def decode(tx, token_standard=None, contract_type=None, _depth=0):
 data=tx.get('data','0x')
 if not re.fullmatch(r'0x(?:[0-9a-fA-F]{2})*',data):raise ValueError('Calldata must be even-length hexadecimal')
 if len(data)>262146:raise ValueError('Calldata exceeds prototype analysis limit')
 value=int(tx.get('value','0x0'),16) if isinstance(tx.get('value','0x0'),str) else tx['value']
 if value<0:raise ValueError('Negative value')
 out={'selector':data[:10],'value_wei':str(value),'target':tx.get('to'),'arguments':{},'certainty':'unknown','warnings':[]}
 if len(data)==2:
  out.update(function='native_transfer_or_receive',certainty='calldata_empty');return out
 key=data[2:10].lower()
 if _depth>=4:out.update(function='unknown',warnings=['Nested decoding depth limit reached']);return out
 # Bounded ABI decoding. Selectors alone are still candidates, not verified contract semantics.
 if key in ['ac9650d8','5ae401dc','2eb2c2d6'] or (contract_type=='DemoVault' and key in ['b6b55f25','860138e8','c00c4e9e']):
  from eth_abi import decode as abi_decode
  specs={'ac9650d8':('multicall',['bytes[]']),'5ae401dc':('multicall',['uint256','bytes[]']),
    '2eb2c2d6':('safeBatchTransferFrom1155',['address','address','uint256[]','uint256[]','bytes']),
    'b6b55f25':('deposit',['uint256']),'860138e8':('setExtra',['bool']),'c00c4e9e':('batch',['address[]','uint256[]'])}
  name,types=specs[key]
  try:values=abi_decode(types,bytes.fromhex(data[10:]),strict=True)
  except Exception as e:raise ValueError('Malformed dynamic ABI arguments') from e
  if any(isinstance(v,(tuple,list)) and len(v)>32 for v in values):raise ValueError('Batch exceeds 32 operations')
  args={}
  if name=='multicall':args={'calls':[decode({**tx,'data':'0x'+v.hex()},token_standard,contract_type,_depth+1) for v in values[-1]]}
  elif name=='safeBatchTransferFrom1155':
   if len(values[2])!=len(values[3]):raise ValueError('Token IDs and amounts differ')
   args={'owner':values[0],'recipient':values[1],'token_ids':[str(v) for v in values[2]],'amounts':[str(v) for v in values[3]]}
  elif name=='deposit':args={'amount':str(values[0])}
  elif name=='setExtra':args={'enabled':values[0]}
  elif name=='batch':
   if len(values[0])!=len(values[1]):raise ValueError('Recipients and amounts differ')
   args={'recipients':list(values[0]),'amounts':[str(v) for v in values[1]]}
  out.update(function=name,arguments=args,certainty='verified_fixture_abi' if contract_type=='DemoVault' else 'selector_candidate',token_standard=token_standard)
  if contract_type!='DemoVault':out['warnings'].append('Selector-based batch decoding; target ABI and semantics are unverified.')
  return out
 if key not in SIGNATURES:
  out.update(function='unknown',warnings=['Unknown ABI or batch format; no guaranteed decoding.']);return out
 name,fields=SIGNATURES[key];raw=data[10:]
 if len(raw)<64*len(fields):raise ValueError('Truncated ABI arguments')
 args={}
 for i,f in enumerate(fields):
  n=int(raw[64*i:64*(i+1)],16)
  if f in ADDRESS_FIELDS:
   if n>>160:raise ValueError('Non-canonical ABI address')
   args[f]='0x'+format(n,'040x')
  elif f=='approved':
   if n not in [0,1]:raise ValueError('Non-canonical ABI bool')
   args[f]=bool(n)
  else:args[f]=str(n)
 if 'bytes_offset' in args:
  offset=int(args['bytes_offset']);total=len(raw)//2
  if offset%32 or offset<32*len(fields) or offset+32>total:raise ValueError('Invalid dynamic ABI offset')
  size=int(raw[offset*2:(offset+32)*2],16)
  if offset+32+((size+31)//32)*32>total:raise ValueError('Truncated dynamic ABI bytes')
  args['bytes']='0x'+raw[(offset+32)*2:(offset+32+size)*2]
 out.update(function=name,arguments=args,certainty='selector_candidate')
 if key in ['095ea7b3','23b872dd'] and token_standard not in ['ERC20','ERC721']:
  out['warnings'].append('Selector shared by ERC-20 and ERC-721; amount versus token ID unresolved.')
 out['token_standard']=token_standard
 if token_standard:out['warnings'].append('Interface identification is evidence, not proof that contract obeys token semantics.')
 return out
