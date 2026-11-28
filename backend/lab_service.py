"""Isolated, single-process demonstration service. Never uses a user's wallet."""
import secrets, threading, time
from preshield.local_evm import Lab, LocalAdapter
from preshield.engine import analyze
from experiments.run_controlled import cases

MODULES=['semantics','permissions','simulation','static','historical','ml']
MODES={'hybrid':MODULES,'rules':['semantics','permissions'],'simulation':['semantics','simulation'],
       'static':['semantics','static'],'historical':['semantics','historical'],'ml':['semantics','ml']}
MODES.update({'minus_'+m:[v for v in MODULES if v!=m] for m in ['permissions','simulation','static','historical','ml']})

class DemoService:
    def __init__(self): self.lock=threading.RLock(); self.lab=None; self.pending={}
    def reset(self):
        with self.lock:
            self.lab=Lab(); self.pending={}
            return self.info()
    def ensure(self):
        if self.lab is None: self.lab=Lab()
    def info(self):
        with self.lock:
            self.ensure(); l=self.lab
            return {'chain_id':l.w3.eth.chain_id,'network':'isolated in-memory PyEVM; no public-chain broadcast',
                'owner':l.owner,'recipient':l.recipient,'token':l.token.address,'secondary_token':l.other.address,'nft':l.nft.address,'vault':l.vault.address,
                'cases':[{'id':r[0],'category':r[1]} for r in cases(l)],'modes':list(MODES),
                'owner_balance_raw':str(l.token.functions.balanceOf(l.owner).call()),'extra_enabled':l.vault.functions.extra().call()}
    def review(self,case,mode):
        with self.lock:
            self.ensure(); self.pending={}
            if mode not in MODES: raise ValueError('Unknown analysis mode')
            row=next((r for r in cases(self.lab) if r[0]==case),None)
            if row is None: raise ValueError('Unknown controlled case')
            _,category,tx,intent,probe,fail=row
            wanted=case=='deposit_extra'
            if self.lab.vault.functions.extra().call()!=wanted:
                self.lab.vault.functions.setExtra(wanted).transact({'from':self.lab.owner})
            result=analyze(tx,LocalAdapter(self.lab,intent,probe,fail),MODES[mode])
            token=secrets.token_urlsafe(32)
            self.pending[token]={'tx':tx,'expires':time.monotonic()+60,'block_hash':self.lab.w3.eth.get_block('latest').hash.hex()}
            return {'case':case,'category':category,'mode':mode,'result':result,'review_token':token,'expires_in_seconds':60,
                'execution_scope':'A Continue action mines only in this local test EVM. Sepolia signing uses MetaMask separately.'}
    def finish(self,token,execute=False):
        with self.lock:
            r=self.pending.pop(token,None)
            if r is None: raise ValueError('Review missing or already consumed; analyze again')
            if not execute: return {'status':'rejected','broadcast':False,'message':'Request discarded; no transaction executed.'}
            if time.monotonic()>r['expires'] or self.lab.w3.eth.get_block('latest').hash.hex()!=r['block_hash']:
                raise ValueError('State or review expired; analyze again')
            tx=r['tx']; l=self.lab
            h=l.w3.eth.send_transaction({**tx,'value':int(tx['value'],16),'gas':1000000})
            receipt=l.w3.eth.wait_for_transaction_receipt(h)
            return {'status':'confirmed' if receipt.status else 'reverted','transaction_hash':'0x'+h.hex().removeprefix('0x'),
                'chain_id':l.w3.eth.chain_id,'block_number':receipt.blockNumber,'gas_used':receipt.gasUsed,'public_chain_broadcast':False,
                'network':'isolated local PyEVM','post_state':self.info()}

service=DemoService()
