import pytest
from preshield.local_evm import Lab,LocalAdapter
from preshield.engine import analyze
@pytest.fixture(scope='module')
def lab():return Lab()
def test_simulation_rolls_back(lab):
 tx=lab.request(lab.token,'transfer',(lab.recipient,10**18));a=LocalAdapter(lab);before=a.observe(tx);r=analyze(tx,a);assert r['simulation']['status']=='success';assert a.observe(tx)==before;assert any(c['delta']==str(-10**18) for c in r['simulation']['changes'])
def test_unauthorized_state_transition_reverts(lab):
 with pytest.raises(Exception):lab.vault.functions.setExtra(True).transact({'from':lab.recipient})
def test_witness_reachable_and_rolls_back(lab):
 tx=lab.request(lab.vault,'deposit',(10**18,));a=LocalAdapter(lab,probe=True);before=a.observe(tx);r=analyze(tx,a);assert r['simulation']['feasible_divergence'];assert a.observe(tx)==before;assert not lab.vault.functions.extra().call()
def test_revert_not_safe(lab):
 tx=lab.request(lab.token,'transfer',(lab.recipient,2**256-1));r=analyze(tx,LocalAdapter(lab));assert r['simulation']['status']=='revert';assert r['risk']['decision']=='UNKNOWN'
def test_native_observed_without_warning(lab):
 r=analyze(lab.request(to=lab.recipient,value=100),LocalAdapter(lab));assert r['risk']['decision']=='NO_OBSERVED_WARNING'
