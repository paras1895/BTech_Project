from collections import Counter
from .features import strip_metadata
STATE={0x42:'TIMESTAMP',0x43:'NUMBER',0x40:'BLOCKHASH',0x41:'COINBASE',0x44:'PREVRANDAO',0x48:'BASEFEE',0x54:'SLOAD',0x31:'BALANCE'}
CALLS={0xf1:'CALL',0xf2:'CALLCODE',0xf4:'DELEGATECALL',0xfa:'STATICCALL'}
def analyze(code):
 b,metadata_removed=strip_metadata(bytes.fromhex(code.removeprefix('0x')));i=0;counts=Counter();positions=[]
 # PUSH immediate bytes must never be interpreted as opcodes.
 while i<len(b):
  op=b[i];counts[op]+=1
  if op in STATE or op in CALLS or op==0x57:positions.append({'pc':i,'opcode':STATE.get(op,CALLS.get(op,'JUMPI'))})
  width=op-0x5f if 0x60<=op<=0x7f else 0
  if i+1+width>len(b):return {'status':'truncated','candidate':False,'limitations':['Truncated PUSH immediate']}
  i+=width+1
 deps=[v for k,v in STATE.items() if counts[k]]
 return {'status':'observed','size_bytes':len(b),'metadata_removed':metadata_removed,'state_opcodes':deps,'external_calls':{v:counts[k] for k,v in CALLS.items() if counts[k]},'conditional_jumps':counts[0x57],'candidate':bool(deps and counts[0x57]),'delegatecall':bool(counts[0xf4]),'positions':positions[:200],'limitations':['Opcode co-occurrence is a coarse triage signal, not data-flow proof or evidence of simulation evasion.','Unrecognized metadata may remain; proxy implementation and cross-contract paths are not resolved.']}
