from .decoder import MAX_UINT
def analyze(decoded, context):
 f=decoded.get('function');a=decoded['arguments'];signals=[]
 if f=='multicall':
  for index,child in enumerate(a.get('calls',[])):
   for signal in analyze(child,{**context,'allowance':None}):
    signals.append({**signal,'nested_call_index':index})
  return signals
 if f=='setApprovalForAll' and a['approved']:
  signals.append({'kind':'operator_permission','severity':'high_exposure','operator':a['operator'],'text':'This operator may manage all your assets in this collection under the standard interface. This does not establish maliciousness.'})
 if f in ['approve','increaseAllowance']:
  if f=='approve' and decoded.get('token_standard')=='ERC721':
   return [{'kind':'nft_token_permission','severity':'exposure','spender':a['spender'],'token_id':a['amount_or_token_id'],'text':'This address receives approval for the specified NFT under the ERC-721 interface.'}]
  if decoded.get('token_standard')!='ERC20':
   return [{'kind':'ambiguous_approval','severity':'unknown','text':'Approval selector observed; token standard is unresolved or NFT approval has token-specific semantics.'}]
  amount=int(a.get('amount',a.get('amount_or_token_id',0)));old=context.get('allowance');balance=context.get('balance')
  new=amount if f=='approve' else (int(old)+amount if old is not None else None)
  if new is not None and new>MAX_UINT:new=None
  exposed=min(int(balance),new) if balance is not None and new is not None else None
  signals.append({'kind':'erc20_permission','severity':'high_exposure' if new==MAX_UINT else 'exposure','spender':a['spender'],'current_allowance_raw':str(old) if old is not None else None,'requested_allowance_raw':str(new) if new is not None else None,'current_balance_raw':str(balance) if balance is not None else None,'currently_exposed_raw':str(exposed) if exposed is not None else None,'unlimited':new==MAX_UINT,'text':'Unlimited token spending permission requested; future loss is not predictable.' if new==MAX_UINT else 'Token spending permission changes; raw units require verified decimals for display.'})
 for signal in signals:
  if context.get('token_decimals') is not None:signal['token_decimals']=context['token_decimals'];signal['token_symbol']=context.get('token_symbol','token')
 return signals
