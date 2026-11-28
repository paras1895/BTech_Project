// Real HTTP + compiled Solidity + fitted estimators. Minimal DOM; not browser visual QA.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const base=process.argv[2];if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(base||''))throw Error('An explicitly local test server URL is required');
const nodes=new Map(),calls=[];
const node=id=>{if(!nodes.has(id))nodes.set(id,{id:id.slice(1),value:'',innerHTML:'',textContent:'',hidden:false,disabled:false,checked:false,dataset:{},classList:{toggle(){}}});return nodes.get(id)};
const html=fs.readFileSync('dist/index.html','utf8');
for(const match of html.matchAll(/<[^>]+\bid="([^"]+)"[^>]*>/g)){const n=node('#'+match[1]);n.hidden=/\shidden[\s>]/.test(match[0]);n.disabled=/\sdisabled[\s>]/.test(match[0]);}
node('#lab-case').value='native_transfer';node('#lab-mode').value='hybrid';
const fetchLocal=async(path,opts={})=>{const url=new URL(path,base+'/');assert.equal(url.origin,base);const response=await fetch(url,opts);calls.push({path:url.pathname,method:opts.method||'GET',status:response.status});return response;};
const context={console,document:{querySelector:node,querySelectorAll:()=>[],createElement:()=>({click(){}})},window:{addEventListener(){}},fetch:fetchLocal,localStorage:{getItem(){return null},setItem(){}},setTimeout,clearTimeout,Date,Blob,URL,TextDecoder,AbortController};
vm.createContext(context);
for(const file of ['ml.js','ui.js','app.js','wallet.js'])vm.runInContext(fs.readFileSync('dist/'+file,'utf8'),context,{filename:file});
const evaluate=s=>vm.runInContext(s,context);
async function waitFor(check,limit=90000){const end=Date.now()+limit;while(!check()){if(Date.now()>end)throw Error('Initialization timed out');await new Promise(r=>setTimeout(r,25));}}
const passed=[];
(async()=>{
 await waitFor(()=>node('#lab-info').textContent.includes('isolated')&&node('#ml-results').innerHTML.includes('knn')&&node('#model-example').innerHTML.includes('value="0"'));
 assert.match(node('#service-status').textContent,/ML loaded/);assert.equal(evaluate('records.length'),110);passed.push('UI assets, local service and measured research tables initialize');
 // Analysis really executes on a temporary snapshot, then rolls back.
 const before=await(await fetchLocal('/api/lab')).json();
 node('#lab-case').value='token_transfer';await node('#lab-analyze').onclick();
 assert.ok(evaluate('labReview'));assert.equal(node('#lab-review').hidden,false);assert.ok(evaluate('labReview.result.simulation.changes.length')>0);
 const during=await(await fetchLocal('/api/lab')).json();assert.equal(during.owner_balance_raw,before.owner_balance_raw);
 await node('#lab-reject').onclick();const afterReject=await(await fetchLocal('/api/lab')).json();assert.equal(afterReject.owner_balance_raw,before.owner_balance_raw);assert.equal(node('#lab-review').hidden,true);passed.push('Fresh analysis rolls back; reject preserves balances');
 await node('#lab-analyze').onclick();await node('#lab-execute').onclick();assert.equal(node('#lab-receipt').textContent,'');
 node('#lab-ack').checked=true;node('#lab-ack').onchange();await node('#lab-execute').onclick();
 const receipt=JSON.parse(node('#lab-receipt').textContent);assert.equal(receipt.status,'confirmed');assert.equal(receipt.public_chain_broadcast,false);assert.equal(BigInt(before.owner_balance_raw)-BigInt(receipt.post_state.owner_balance_raw),10n**18n);passed.push('Explicit acknowledged execution changes local token balance by exactly 1');
 node('#lab-case').value='deposit_extra';await node('#lab-analyze').onclick();assert.equal(evaluate('labReview.result.risk.decision'),'WARNING');assert.ok(evaluate('labReview.result.risk.reasons.some(x=>x.kind==="intent_effect_mismatch")'));passed.push('Live extra-transfer analysis surfaces intent mismatch');await node('#lab-reject').onclick();
 node('#lab-case').value='state_sensitive';await node('#lab-analyze').onclick();assert.ok(evaluate('labReview.result.simulation.feasible_divergence'));passed.push('Live controlled mutable-state probe records a divergence witness');await node('#lab-reject').onclick();
 node('#model-example').value='0';node('#model-example').onchange();assert.ok(node('#bytecode').value.startsWith('0x'));await node('#model-run').onclick();assert.match(node('#model-result').innerHTML,/All fitted models/);for(const name of ['logistic regression','decision tree','random forest','extra trees','hist gradient boosting','gaussian naive bayes','knn'])assert.ok(node('#model-result').innerHTML.includes(name));passed.push('Held-out runtime code receives fresh seven-model inference over HTTP');
 await node('#lab-reset').onclick();const reset=JSON.parse(node('#lab-info').textContent);assert.equal(reset.owner_balance_raw,before.owner_balance_raw);passed.push('Demo reset restores initial test assets and discards pending reviews');
 for(const path of ['plots/model_comparison.svg','plots/pr_curves.svg','data/ml-dataset.json','data/ml-results.csv','contracts/DemoVault.json']){const r=await fetchLocal(path);assert.equal(r.status,200)}passed.push('Dashboard figures, downloads and wallet deployment artifact are served');
 assert.equal(calls.filter(c=>c.status>=400).length,0);assert.ok(!calls.some(c=>c.path==='/api/analyze'));console.log(JSON.stringify({passed:passed.length,checks:passed,http_requests:calls.length,public_rpc_calls:0,scope:'UI controller + real HTTP + local PyEVM + seven trained estimators; minimal DOM, not actual browser/MetaMask'},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
