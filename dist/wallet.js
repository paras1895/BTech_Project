/* EIP-1193 wallet adapter. No private keys, seeds, or backend signing. */

let account=null;
let assets={};
let pending=null;
let walletBusy=false;

const SEPOLIA='0xaa36a7';
const MAX_UINT=(1n<<256n)-1n;

const word=n=>
  BigInt(n)
    .toString(16)
    .padStart(64,'0');

const address=a=>{
  if(!/^0x[0-9a-fA-F]{40}$/.test(a))
    throw Error('Enter a valid 20-byte address.');

  return a;
};

const assetFields={
  DemoToken:'#asset-token',
  SecondaryToken:'#asset-secondary',
  DemoNFT:'#asset-nft',
  DemoVault:'#asset-vault'
};

function provider(){

  if(!window.ethereum)
    throw Error(
      'Open this page in a browser with MetaMask installed.'
    );

  return window.ethereum;
}


function invalidateWallet(){

  pending=null;

  $('#ack').checked=false;
  $('#send').disabled=true;
  $('#live-review').hidden=true;
}


function storageKey(){

  return 'preshield-sepolia-assets:'+
    account?.toLowerCase();

}


function renderAssets(){

  for(
    const [name,field]
    of Object.entries(assetFields)
  ){
    $(field).value=assets[name]||'';
  }

}


function persistAssets(){

  try{

    localStorage.setItem(
      storageKey(),
      JSON.stringify(assets)
    );

  }catch{}

}


function restoreAssets(){

  try{

    const parsed=
      JSON.parse(
        localStorage.getItem(
          storageKey()
        )||'{}'
      );

    assets={};

    for(
      const key
      of Object.keys(assetFields)
    ){

      if(
        /^0x[0-9a-fA-F]{40}$/.test(
          parsed[key]||''
        )
      ){
        assets[key]=parsed[key];
      }

    }

  }catch{

    assets={};

  }

  renderAssets();

}


async function network(){

  const p=provider();

  if(
    await p.request({
      method:'eth_chainId'
    })!==SEPOLIA
  ){
    throw Error(
      'Switch MetaMask to Sepolia first.'
    );
  }

  const a=
    await p.request({
      method:'eth_accounts'
    });

  if(
    !account||
    !a[0]||
    a[0].toLowerCase()!==account.toLowerCase()
  ){
    throw Error(
      'Wallet account changed. Reconnect and analyze again.'
    );
  }

}


async function connect(target='wallet'){

  try{

    invalidateWallet();

    const p=provider();

    account=
      (
        await p.request({
          method:'eth_requestAccounts'
        })
      )[0];

    const chain=
      await p.request({
        method:'eth_chainId'
      });

    const bal=
      await p.request({
        method:'eth_getBalance',
        params:[
          account,
          'latest'
        ]
      });

    $('#account').textContent=
      `${account} · chain ${BigInt(chain)} · ${units(BigInt(bal).toString())} ETH`;

    $('#connect').textContent=
      account.slice(0,6)+
      '…'+
      account.slice(-4);

    restoreAssets();

    $('#shield-account').textContent=
      `${account} · Sepolia · ${units(BigInt(bal).toString())} ETH`;

    $('#shield-wallet-badge').textContent=
      'Connected';

    show(target);

  }catch(e){

    $('#wallet-status').textContent=e.message;
    $('#shield-status').textContent=e.message;

    show(target);

  }

}


$('#connect').onclick=
  ()=>connect('wallet');

$('#shield-connect').onclick=
  ()=>connect('shield');


$('#switch').onclick=
  async()=>{

    try{

      await provider().request({
        method:'wallet_switchEthereumChain',
        params:[
          {chainId:SEPOLIA}
        ]
      });

      await connect('wallet');

    }catch(e){

      $('#wallet-status').textContent=e.message;

    }

  };


$('#shield-switch').onclick=
  async()=>{

    try{

      await provider().request({
        method:'wallet_switchEthereumChain',
        params:[
          {chainId:SEPOLIA}
        ]
      });

      await connect('shield');

    }catch(e){

      $('#shield-status').textContent=e.message;

    }

  };


if(window.ethereum?.on){

  window.ethereum.on(
    'accountsChanged',
    ()=>{

      invalidateWallet();

      account=null;
      assets={};

      renderAssets();

      $('#account').textContent=
        'Account changed; reconnect.';

      $('#shield-account').textContent=
        'Account changed; reconnect.';

      $('#shield-wallet-badge').textContent=
        'Not connected';

    }
  );


  window.ethereum.on(
    'chainChanged',
    ()=>{

      invalidateWallet();

      account=null;
      assets={};

      renderAssets();

      $('#account').textContent=
        'Network changed; reconnect.';

      $('#shield-account').textContent=
        'Network changed; reconnect.';

      $('#shield-wallet-badge').textContent=
        'Not connected';

    }
  );

}


$('#save-assets').onclick=
  ()=>{

    try{

      if(!account)
        throw Error(
          'Connect your wallet first.'
        );

      assets={};

      for(
        const [name,field]
        of Object.entries(assetFields)
      ){

        const value=
          $(field).value.trim();

        if(value)
          assets[name]=address(value);

      }

      persistAssets();
      invalidateWallet();

      $('#deploy-status').textContent=
        'Addresses saved for this account on Sepolia. Their behavior still requires analysis.';

    }catch(e){

      $('#deploy-status').textContent=
        e.message;

    }

  };


for(
  const field
  of Object.values(assetFields)
){
  $(field).oninput=
    invalidateWallet;
}


async function analyzeShield(){

  if(walletBusy)
    return;

  walletBusy=true;

  $('#shield-analyze').disabled=true;
  $('#shield-next').hidden=true;

  try{

    await network();

    const target=
      address(
        $('#shield-contract')
          .value
          .trim()
      );

    const p=provider();

    const block=
      await p.request({
        method:'eth_getBlockByNumber',
        params:[
          'latest',
          false
        ]
      });

    /*
     * First obtain the actual runtime bytecode
     * directly from the connected Sepolia network.
     */
    const code=
      await p.request({
        method:'eth_getCode',
        params:[
          target,
          block.number
        ]
      });

    if(!code||code==='0x'){

      throw Error(
        'No runtime contract code was found at this address on Sepolia.'
      );

    }

    $('#shield-status').textContent=
      'Fetching contract evidence before any transaction is prepared…';


    let contract=null;
    let hybrid=null;


    /*
     * Contract-level ML + static analysis.
     *
     * This endpoint does not require the Sepolia
     * historical/simulation RPC.
     */
    if(backendReady){

      contract=
        await api(
          '/api/contract/analyze',
          {
            bytecode:code,
            compare_models:true
          }
        );

    }


    /*
     * Full PreShield analysis.
     *
     * Because we only have the contract address at
     * this stage, this deliberately uses:
     *
     *   data = 0x
     *   value = 0
     *
     * as a neutral baseline call.
     *
     * It is NOT the final transaction simulation.
     */
    if(backendReady&&rpcReady){

      try{

        hybrid=
          await api(
            '/api/contract/analyze',
            {
              sender:account,
              to:target,
              data:'0x',
              value:'0x0',
              chain_id:11155111
            }
          );

        if(
          hybrid.snapshot?.chain_id!==11155111
        ){

          throw Error(
            'Analyzer chain differs from MetaMask.'
          );

        }

      }catch(e){

        $('#shield-status').textContent=
          'Contract bytecode analysis completed, but the configured RPC analyzer was unavailable: '+
          e.message;

      }

    }


    /*
     * Browser fallback when the backend is not
     * available.
     */
    if(!contract){

      const trained=
        await modelReady;

      if(trained){

        const features=
          window.PreShieldML.features(code);

        contract={
          ml:
            window.PreShieldML.predict(
              code,
              trained
            ),

          static:
            features.delegatecall
            ?
            {
              status:'observed',
              delegatecall:true,
              state_opcodes:[],
              limitations:[
                'Browser static fallback only. Full backend static analysis is unavailable.'
              ]
            }
            :
            {
              status:'browser_only',
              state_opcodes:[],
              limitations:[
                'Full backend static analysis unavailable.'
              ]
            },

          scope:
            'Browser bytecode analysis only.'
        };

      }

    }


    const result={

      contract,
      hybrid,

      target,

      block:block.number,

      block_hash:block.hash,

      code,

      scope:
        hybrid
        ?
        'Full backend evidence plus contract bytecode analysis.'
        :
        'Bytecode ML/static evidence only. Historical and RPC simulation require PRESHIELD_RPC_URL.'

    };


    $('#shield-result').innerHTML=
      shieldHTML(result);

    $('#shield-next').hidden=false;

    $('#shield-status').textContent=
      'Contract screening complete. No transaction was sent.';

    $('#shield-contract').value=
      target;


  }catch(e){

    $('#shield-result').innerHTML=`

      <div class="panel warning">

        <h3>
          Analysis could not be completed
        </h3>

        <p>
          ${esc(e.message)}
        </p>

      </div>

    `;

    $('#shield-status').textContent=
      e.message;

  }finally{

    walletBusy=false;

    $('#shield-analyze').disabled=false;

  }

}


$('#shield-analyze').onclick=
  analyzeShield;


$('#shield-contract').oninput=
  ()=>{
    $('#shield-next').hidden=true;
  };


$('#shield-continue').onclick=
  ()=>{

    show('wallet');

    $('#wallet-status').textContent=
      'Contract screening complete. Prepare the exact transaction here; it will still be reviewed before MetaMask is asked to sign.';

  };


$('#shield-new').onclick=
  ()=>{

    $('#shield-contract').value='';

    $('#shield-result').innerHTML=`

      <div class="panel">

        <h2>Contract review</h2>

        <p>
          Enter an address to begin.
        </p>

      </div>

    `;

    $('#shield-next').hidden=true;

    $('#shield-status').textContent=
      'Ready for another contract.';

  };


async function receipt(hash){

  for(
    let i=0;
    i<60;
    i++
  ){

    const r=
      await provider().request({
        method:'eth_getTransactionReceipt',
        params:[hash]
      });

    if(r){

      if(
        BigInt(r.status)!==1n
      ){

        throw Error(
          'Transaction reverted: '+hash
        );

      }

      return r;

    }

    await new Promise(
      r=>setTimeout(r,3000)
    );

  }

  throw Error(
    'Confirmation timed out. Check MetaMask for '+hash
  );

}


async function deploy(name){

  if(walletBusy)
    return;

  walletBusy=true;

  invalidateWallet();

  try{

    await network();

    const sender=account;

    const artifactName=
      name==='SecondaryToken'
        ?'DemoToken'
        :name;

    const response=
      await fetch(
        `contracts/${artifactName}.json`
      );

    if(!response.ok){

      throw Error(
        'Compiled demo artifact unavailable'
      );

    }

    const artifact=
      await response.json();

    let data=
      artifact.bytecode;

    if(name==='DemoVault'){

      data+=
        word(
          address(
            assets.DemoToken||''
          )
        )+
        word(
          address(
            assets.SecondaryToken||''
          )
        );

    }

    $('#deploy-status').textContent=
      'Review your test-contract deployment in MetaMask.';

    await network();

    const hash=
      await provider().request({

        method:'eth_sendTransaction',

        params:[
          {
            from:sender,
            data,
            value:'0x0',
            chainId:SEPOLIA
          }
        ]

      });

    $('#deploy-status').textContent=
      'Deployment pending: '+hash;

    const r=
      await receipt(hash);

    if(account!==sender){

      throw Error(
        'Account changed; deployment receipt is '+hash
      );

    }

    await network();

    assets[name]=
      r.contractAddress;

    persistAssets();

    renderAssets();

    $('#deploy-status').textContent=
      `${name}: ${r.contractAddress} · confirmed on Sepolia`;

  }catch(e){

    $('#deploy-status').textContent=
      e.message;

  }finally{

    walletBusy=false;

  }

}


$('#deploy-token').onclick=
  ()=>deploy('DemoToken');

$('#deploy-secondary').onclick=
  ()=>deploy('SecondaryToken');

$('#deploy-nft').onclick=
  ()=>deploy('DemoNFT');

$('#deploy-vault').onclick=
  ()=>deploy('DemoVault');


function requireAsset(name){

  if(!assets[name])
    throw Error(
      'Deploy or save '+name+' first.'
    );

  return address(
    assets[name]
  );

}


function prepare(){

  const action=
    $('#action').value;

  const recipient=
    ()=>address(
      $('#recipient')
        .value
        .trim()
    );

  let to;
  let data='0x';
  let value='0x0';


  if(action!=='eth'){

    for(
      const [name,field]
      of Object.entries(assetFields)
    ){

      if(
        $(field).value.trim()!==
        (assets[name]||'')
      ){

        throw Error(
          'Save the edited demo addresses before analysis.'
        );

      }

    }

  }


  if(action==='eth'){

    to=recipient();

    value='0xe8d4a51000';

  }


  else if(action==='transfer'){

    to=requireAsset('DemoToken');

    data=
      '0xa9059cbb'+
      word(recipient())+
      word(10n*10n**18n);

  }


  else if(
    ['limited','unlimited'].includes(action)
  ){

    to=requireAsset('DemoToken');

    data=
      '0x095ea7b3'+
      word(recipient())+
      word(
        action==='unlimited'
          ?MAX_UINT
          :10n*10n**18n
      );

  }


  else if(action==='nft'){

    to=requireAsset('DemoNFT');

    data=
      '0xa22cb465'+
      word(recipient())+
      word(1);

  }


  else if(action==='nft-transfer'){

    to=requireAsset('DemoNFT');

    data=
      '0x42842e0e'+
      word(account)+
      word(recipient())+
      word(1);

  }


  else if(
    action==='vault-primary'||
    action==='vault-secondary'
  ){

    to=
      requireAsset(
        action==='vault-primary'
          ?'DemoToken'
          :'SecondaryToken'
      );

    data=
      '0x095ea7b3'+
      word(
        requireAsset('DemoVault')
      )+
      word(
        BigInt(
          action==='vault-primary'
            ?100
            :50
        )*
        10n**18n
      );

  }


  else if(
    action==='extra-on'||
    action==='extra-off'
  ){

    to=requireAsset('DemoVault');

    data=
      '0x860138e8'+
      word(
        action==='extra-on'
          ?1
          :0
      );

  }


  else if(action==='deposit'){

    to=requireAsset('DemoVault');

    data=
      '0xb6b55f25'+
      word(
        10n*10n**18n
      );

  }


  else if(action==='batch'){

    to=requireAsset('DemoVault');

    data=
      '0xc00c4e9e'+
      word(64)+
      word(128)+
      word(1)+
      word(recipient())+
      word(1)+
      word(10n*10n**18n);

  }


  else{

    throw Error(
      'Unknown demo action'
    );

  }


  return {
    from:account,
    to,
    data,
    value
  };

}


const actionHelp={

  eth:
    'A direct transfer of 0.000001 Sepolia ETH.',

  transfer:
    'Transfer 10 DEMO to the entered address.',

  limited:
    'Authorize the spender to transfer up to 10 DEMO.',

  unlimited:
    'Authorize the spender up to MAX_UINT. This broad exposure is not itself a malicious label.',

  nft:
    'The operator can manage all NFTs in this collection.',

  'nft-transfer':
    'Transfer NFT #1 to the entered recipient.',

  'vault-primary':
    'Authorize your vault for up to 100 primary DEMO.',

  'vault-secondary':
    'Authorize your vault for up to 50 secondary DEMO. This enables the controlled extra-transfer example.',

  'extra-on':
    'Change your controlled vault state so deposits also take 50 secondary DEMO.',

  'extra-off':
    'Change your controlled vault state so deposits take only the primary amount.',

  deposit:
    'Your stated intent is to spend at most 10 primary DEMO and no other tokens.',

  batch:
    'Send 10 primary DEMO through your vault to the entered recipient.'

};


function actionChanged(){

  invalidateWallet();

  $('#action-help').textContent=
    actionHelp[
      $('#action').value
    ]||'';

}


$('#action').onchange=
  actionChanged;

$('#recipient').oninput=
  invalidateWallet;

actionChanged();


async function preview(tx){

  const p=provider();

  const block=
    await p.request({
      method:'eth_getBlockByNumber',
      params:[
        'latest',
        false
      ]
    });

  const returnData=
    await p.request({
      method:'eth_call',
      params:[
        tx,
        block.number
      ]
    });

  const code=
    await p.request({
      method:'eth_getCode',
      params:[
        tx.to,
        block.number
      ]
    });

  await serviceReady;

  let hybrid=null;
  let model=null;
  let scope;


  if(
    backendReady&&
    rpcReady
  ){

    const intent=
      $('#action').value==='deposit'
      ?
      {
        [assets.DemoToken+':'+tx.from]:
          '10000000000000000000'
      }
      :
      null;

    hybrid=
      await api(
        '/api/contract/analyze',
        {
          sender:tx.from,
          to:tx.to,
          data:tx.data,
          value:tx.value,
          chain_id:11155111,
          intent_limits:intent
        }
      );

    if(
      hybrid.snapshot?.chain_id!==11155111
    ){

      throw Error(
        'Analyzer chain differs from wallet.'
      );

    }

    scope=
      'Local hybrid analysis attached. Inspect simulation coverage and any failed asset queries.';

  }else{

    const trained=
      await modelReady;

    if(trained){

      model=
        window.PreShieldML.predict(
          code,
          trained
        );

    }

    scope=
      'Wallet eth_call plus browser contract ML. No full asset-state tracing or historical intelligence. Configure the local backend RPC for additional evidence.';

  }


  const verify=
    await p.request({
      method:'eth_getBlockByNumber',
      params:[
        block.number,
        false
      ]
    });


  if(
    verify.hash!==block.hash
  ){

    throw Error(
      'Block changed during preview. Analyze again.'
    );

  }


  return {
    hybrid,
    model,
    block:block.number,
    block_hash:block.hash,
    return_data:returnData,
    target_code:code,
    scope
  };

}


$('#review').onclick=
  async()=>{

    if(walletBusy)
      return;

    walletBusy=true;

    try{

      invalidateWallet();

      await network();

      const tx=prepare();

      $('#wallet-status').textContent=
        'Analyzing the exact request before wallet authorization…';

      const e=
        await preview(tx);

      await network();

      if(
        JSON.stringify(prepare())!==
        JSON.stringify(tx)
      ){

        throw Error(
          'Request changed during analysis. Analyze again.'
        );

      }

      pending={
        tx,
        e,
        created:Date.now(),
        action:$('#action').value
      };

      $('#live-review').hidden=false;

      const broad=
        ['unlimited','nft']
          .includes(
            pending.action
          );

      $('#live-evidence').innerHTML=`

        <div class="${broad?'warning':'unknown'}">

          <h3>
            ${
              broad
                ?'BROAD PERMISSION EXPOSURE'
                :'REVIEW REQUIRED'
            }
          </h3>

          <p>
            ${esc(
              actionHelp[
                pending.action
              ]
            )}
          </p>

          <p>
            ${esc(e.scope)}
          </p>

        </div>

        ${
          e.hybrid
          ?
          evidenceHTML(e.hybrid)
          :
          e.model
          ?
          `
          <div class="panel">

            <h3>
              Target contract ML evidence
            </h3>

            ${modelHTML(e.model)}

          </div>
          `
          :''
        }

        <details>

          <summary>
            Exact request and preview
          </summary>

          <pre>
${esc(
  JSON.stringify(
    {
      request:tx,
      evidence:e
    },
    null,
    2
  )
)}
          </pre>

        </details>

      `;

      $('#wallet-status').textContent=
        'No transaction has been sent. Reject here or continue to MetaMask.';

    }catch(e){

      $('#wallet-status').textContent=
        e.message;

    }finally{

      walletBusy=false;

    }

  };


$('#ack').onchange=
  ()=>{
    $('#send').disabled=
      !$('#ack').checked||
      !pending;
  };


$('#reject').onclick=
  ()=>{
    invalidateWallet();

    $('#wallet-status').textContent=
      'Rejected. This request was not sent to MetaMask or the blockchain.';
  };


$('#wallet-download').onclick=
  ()=>{
    if(pending)
      downloadJSON(
        'preshield-sepolia-evidence.json',
        pending
      );
  };


function relevantEvidence(e){

  return JSON.stringify({

    return_data:e.return_data,

    code:e.target_code,

    decision:e.hybrid?.risk,

    permissions:
      e.hybrid?.permissions,

    changes:
      e.hybrid?.simulation?.changes,

    model:
      e.model
      ?
      {
        status:e.model.status,
        score:e.model.score
      }
      :
      (
        e.hybrid?.ml?.contracts||[]
      ).map(
        m=>({
          address:m.address,
          status:m.status,
          score:m.score,
          threshold:m.threshold,
          alert:m.alert,
          model_sha256:m.model_sha256
        })
      )

  });

}


$('#send').onclick=
  async()=>{

    if(
      !pending||
      walletBusy||
      !$('#ack').checked
    )
      return;

    walletBusy=true;

    $('#send').disabled=true;

    try{

      const captured=pending;

      await network();

      if(
        Date.now()-
        captured.created>
        60000
      ){

        throw Error(
          'Analysis expired. Analyze again.'
        );

      }

      if(
        JSON.stringify(prepare())!==
        JSON.stringify(captured.tx)
      ){

        throw Error(
          'Request changed. Analyze again.'
        );

      }

      const fresh=
        await preview(
          captured.tx
        );

      await network();

      if(
        pending!==captured||
        JSON.stringify(prepare())!==
        JSON.stringify(captured.tx)
      ){

        throw Error(
          'Wallet or request changed. Analyze again.'
        );

      }

      if(
        relevantEvidence(fresh)!==
        relevantEvidence(captured.e)
      ){

        throw Error(
          'Evidence changed. Review a new analysis.'
        );

      }

      const hash=
        await provider().request({

          method:'eth_sendTransaction',

          params:[
            {
              ...captured.tx,
              chainId:SEPOLIA
            }
          ]

        });

      invalidateWallet();

      $('#wallet-status').textContent=
        'Pending Sepolia transaction: '+hash;

      const r=
        await receipt(hash);

      $('#wallet-status').textContent=
        `Confirmed on Sepolia: ${hash} · block ${BigInt(r.blockNumber||'0x0')}`;

    }catch(e){

      invalidateWallet();

      $('#wallet-status').textContent=
        e.message;

    }finally{

      walletBusy=false;

    }

  };
