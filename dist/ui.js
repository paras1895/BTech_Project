const $=s=>document.querySelector(s);

const esc=x=>String(x??'Unavailable').replace(/[&<>"']/g,c=>({
  '&':'&amp;',
  '<':'&lt;',
  '>':'&gt;',
  '"':'&quot;',
  "'":'&#39;'
}[c]));

const nice=s=>String(s||'').replaceAll('_',' ');

function show(view){
  document.querySelectorAll('.view').forEach(x=>x.hidden=x.id!==view);

  document.querySelectorAll('nav button').forEach(
    x=>x.classList.toggle('active',x.dataset.view===view)
  );
}

function units(raw,decimals=18){
  if(raw===null||raw===undefined)return 'Unknown';

  try{
    const n=BigInt(raw);
    const base=10n**BigInt(decimals);
    const neg=n<0n;
    const abs=neg?-n:n;

    return (neg?'-':'')+
      (abs/base).toString()+
      ((abs%base)?
        '.'+
        (abs%base).toString()
          .padStart(decimals,'0')
          .replace(/0+$/,'')
        :'');
  }catch{
    return String(raw);
  }
}

function number(x,d=3){
  return typeof x==='number'&&Number.isFinite(x)
    ?x.toFixed(d)
    :'—';
}

function downloadJSON(name,obj){
  const a=document.createElement('a');

  a.href=URL.createObjectURL(
    new Blob(
      [JSON.stringify(obj,null,2)],
      {type:'application/json'}
    )
  );

  a.download=name;
  a.click();

  setTimeout(
    ()=>URL.revokeObjectURL(a.href),
    500
  );
}

async function api(path,body){
  const response=await fetch(
    path,
    body===undefined
      ?{}
      :{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify(body)
      }
  );

  let value;

  try{
    value=await response.json();
  }catch{
    throw Error(
      'Local API is unavailable. Start the downloaded application.'
    );
  }

  if(!response.ok){
    throw Error(
      typeof value.detail==='string'
        ?value.detail
        :'Request validation failed.'
    );
  }

  return value;
}

function modelHTML(m){
  return `
    <p>
      <b>${esc(nice(m.status))}</b>
      ${
        m.score!==null&&m.score!==undefined
          ?` · corpus score ${number(m.score)}
             · threshold ${number(m.threshold)}`
          :''
      }
    </p>

    <p>
      ${esc(
        m.reason||
        m.score_meaning||
        'Contract evidence only; not a transaction verdict.'
      )}
    </p>

    ${
      m.contributions?.length
      ?
      `<details>
        <summary>
          Why the logistic model produced this score
        </summary>

        <p>
          Contributions change log-odds relative to the training mean.
          They describe model arithmetic, not proof of malicious behavior.
        </p>

        <table>
          <thead>
            <tr>
              <th>Feature</th>
              <th>Contribution</th>
            </tr>
          </thead>

          <tbody>
            ${
              m.contributions.map(x=>`
                <tr>
                  <td>${esc(x.feature)}</td>
                  <td>${number(x.contribution)}</td>
                </tr>
              `).join('')
            }
          </tbody>
        </table>

      </details>`
      :''
    }
  `;
}

function evidenceHTML(r){
  const risk=r.risk||{};

  const cls=
    risk.decision==='WARNING'
      ?'warning'
      :risk.decision==='NO_OBSERVED_WARNING'
        ?'clear'
        :'unknown';

  return `
    <div class="${cls}">

      <div class="eyebrow">
        ${esc(r.decoded?.function||'Analysis')}
      </div>

      <h2>
        ${esc(nice(risk.decision||'UNKNOWN'))}
      </h2>

      ${
        (risk.reasons||[])
          .map(x=>`
            <p class="consequence">
              ${esc(x.text)}
            </p>
          `)
          .join('')
      }

      <p>${esc(risk.notice)}</p>

    </div>

    ${
      (r.permissions||[])
        .map(p=>`
          <div class="panel">

            <h3>
              ${esc(nice(p.kind))}
            </h3>

            <p>${esc(p.text)}</p>

            ${
              p.spender
              ?`<p>
                  Spender:
                  <code>${esc(p.spender)}</code>
                </p>`
              :''
            }

            ${
              p.operator
              ?`<p>
                  Operator:
                  <code>${esc(p.operator)}</code>
                </p>`
              :''
            }

            ${
              p.requested_allowance_raw!==undefined
              ?
              `
              <div class="check">
                <span>Current allowance</span>
                <b>
                  ${
                    esc(
                      p.token_decimals!==undefined
                        ?units(
                          p.current_allowance_raw,
                          p.token_decimals
                        )
                        :p.current_allowance_raw
                    )
                  }
                  ${esc(p.token_symbol||'raw units')}
                </b>
              </div>

              <div class="check">
                <span>Requested allowance</span>
                <b>
                  ${
                    p.unlimited
                      ?'Unlimited'
                      :esc(
                        p.token_decimals!==undefined
                          ?units(
                            p.requested_allowance_raw,
                            p.token_decimals
                          )
                          :p.requested_allowance_raw
                      )
                  }
                </b>
              </div>

              <div class="check">
                <span>Currently exposed balance, up to</span>
                <b>
                  ${
                    esc(
                      p.token_decimals!==undefined
                        ?units(
                          p.currently_exposed_raw,
                          p.token_decimals
                        )
                        :p.currently_exposed_raw
                    )
                  }
                  ${esc(p.token_symbol||'raw units')}
                </b>
              </div>
              `
              :''
            }

          </div>
        `)
        .join('')
    }

    <div class="evidence-grid">

      <div class="panel">
        <h3>Simulation</h3>
        <p>
          <b>${esc(r.simulation?.status)}</b>
        </p>
        <p>
          ${esc(nice(risk.simulation_reliability))}
        </p>
        <p class="compact">
          ${esc(
            r.simulation?.coverage||
            r.simulation?.reason||
            'Evidence unavailable'
          )}
        </p>
      </div>

      <div class="panel">
        <h3>Static evidence</h3>
        <p>
          ${esc(
            (r.static?.state_opcodes||[]).join(', ')||
            'No state opcodes reported'
          )}
        </p>
        <p class="compact">
          ${esc(
            r.static?.limitations?.[0]||
            'Unavailable'
          )}
        </p>
      </div>

      <div class="panel">
        <h3>Historical context</h3>
        <p>
          ${esc(r.historical?.status)}
        </p>
        <p>
          ${(r.historical?.records||[]).length}
          applicable source records
        </p>
        <p class="compact">
          ${esc(
            r.historical?.snapshot_context?.note||
            'Missing history is not evidence of safety.'
          )}
        </p>
      </div>

    </div>

    <div class="panel">

      <h3>Trained ML evidence</h3>

      ${
        (r.ml?.contracts||[])
          .map(m=>`
            <p>
              <b>${esc(m.role)}</b>
              <code>${esc(m.address)}</code>
            </p>
            ${modelHTML(m)}
          `)
          .join('')
        ||
        '<p>ML disabled or unavailable.</p>'
      }

    </div>

    <div class="panel">

      <h3>Observed state changes</h3>

      <p class="compact muted">
        Values are raw units.
        Coverage is limited to the assets and accounts reported by
        the simulation.
      </p>

      <div class="scroll">

        <table>

          <thead>
            <tr>
              <th>State key</th>
              <th>Before</th>
              <th>After</th>
              <th>Delta</th>
            </tr>
          </thead>

          <tbody>

            ${
              (r.simulation?.changes||[])
                .map(c=>`
                  <tr>
                    <td><code>${esc(c.key)}</code></td>
                    <td>${esc(c.before)}</td>
                    <td>${esc(c.after)}</td>
                    <td>${esc(c.delta)}</td>
                  </tr>
                `)
                .join('')
              ||
              `
              <tr>
                <td colspan="4">
                  No measured state deltas available.
                </td>
              </tr>
              `
            }

          </tbody>

        </table>

      </div>

    </div>

    ${
      r.simulation?.feasible_divergence
      ?
      `
      <div class="warning">

        <h3>State-dependent execution witness</h3>

        <p>
          ${esc(
            r.simulation.feasible_divergence.transition
          )}
        </p>

        <p>
          ${esc(
            r.simulation.feasible_divergence.scope
          )}
        </p>

        <details>

          <summary>
            Compare executions
          </summary>

          <pre>
${esc(
  JSON.stringify(
    r.simulation.feasible_divergence,
    null,
    2
  )
)}
          </pre>

        </details>

      </div>
      `
      :''
    }

    <details>

      <summary>
        Request, block snapshot, timings and full evidence
      </summary>

      <pre>
${esc(JSON.stringify(r,null,2))}
      </pre>

    </details>
  `;
}


/*
 * New Transaction Shield contract-level review.
 *
 * This is intentionally a transparent REVIEW SCORE, not a probability.
 * The existing ML model itself is an uncalibrated corpus classifier.
 */
function contractReview(r){

  const h=r.hybrid||{};

  const ml=
    (h.ml?.contracts||[])[0]||
    r.contract?.ml||
    null;

  const records=
    h.historical?.records||
    [];

  const stat=
    h.static||
    r.contract?.static||
    {};

  const sim=
    h.simulation||
    {};

  let score=0;
  const reasons=[];

  if(
    records.some(
      x=>x.label==='malicious'
    )
  ){
    score+=45;

    reasons.push(
      'A validated historical malicious label is available for this address.'
    );
  }

  if(
    ml?.status==='scored'&&
    ml.alert
  ){
    score+=30;

    reasons.push(
      'The bytecode model crossed its configured review threshold.'
    );
  }

  if(stat.delegatecall){

    score+=20;

    reasons.push(
      'DELEGATECALL is present in the runtime bytecode.'
    );

  }else if(stat.candidate){

    score+=10;

    reasons.push(
      'State-dependent control-flow indicators were found by static triage.'
    );
  }

  if(sim.unexpected_effects?.length){

    score+=35;

    reasons.push(
      'The baseline simulation observed effects outside supplied intent limits.'
    );
  }

  if(sim.feasible_divergence){

    score+=25;

    reasons.push(
      'A state transition produced different observed effects.'
    );
  }

  score=Math.min(100,score);

  const level=
    score>=60
      ?'HIGH REVIEW'
      :score>=30
        ?'MEDIUM REVIEW'
        :'LOW REVIEW';

  return {
    score,
    level,
    reasons,
    records,
    ml,
    stat,
    sim,

    coverage:{
      rpc:Boolean(h.snapshot),
      simulation:sim.status||'unavailable',
      historical:h.historical?.status||'unavailable',
      static:stat.status||'unavailable',
      ml:ml?.status||'unavailable'
    }
  };
}


function historicalStatus(r){

  const s=
    r.hybrid?.historical?.status||
    r.historical?.status;

  return s||'unavailable';
}


function shieldHTML(r){

  const q=contractReview(r);

  const cls=
    q.level==='HIGH REVIEW'
      ?'warning'
      :q.level==='MEDIUM REVIEW'
        ?'unknown'
        :'clear';

  const ml=q.ml;
  const hist=q.records;
  const stat=q.stat;
  const sim=q.sim;

  return `

    <div class="panel ${cls} shield-score">

      <div class="eyebrow">
        CONTRACT REVIEW
      </div>

      <h2>
        ${esc(q.level)}
      </h2>

      <div class="shield-score-number">
        ${q.score}<span>/100</span>
      </div>

      <p>
        This is a transparent evidence-review score,
        not a probability that the contract is malicious.
      </p>

      <div class="scorebar">
        <span style="width:${q.score}%"></span>
      </div>

    </div>


    <div class="evidence-grid">

      <div class="panel">

        <h3>ML evidence</h3>

        ${
          ml
            ?modelHTML(ml)
            :'<p>Unavailable</p>'
        }

      </div>


      <div class="panel">

        <h3>Historical</h3>

        <p>
          <b>
            ${esc(historicalStatus(r))}
          </b>
        </p>

        <p>
          ${hist.length}
          validated records matched this address.
        </p>

        <p class="compact">
          No matching historical record is not proof of safety.
        </p>

      </div>


      <div class="panel">

        <h3>Static analysis</h3>

        <p>
          <b>
            ${esc(stat.status||'unavailable')}
          </b>
        </p>

        <p>
          ${esc(
            (stat.state_opcodes||[]).join(', ')||
            'No state opcodes reported'
          )}
        </p>

        ${
          stat.delegatecall
          ?'<p class="consequence">DELEGATECALL detected.</p>'
          :''
        }

        <p class="compact">
          ${esc(
            stat.limitations?.[0]||
            'Unavailable'
          )}
        </p>

      </div>

    </div>


    <div class="panel">

      <h3>Baseline simulation</h3>

      <p>
        <b>
          ${esc(sim.status||'unavailable')}
        </b>
      </p>

      <p>
        ${esc(
          sim.coverage||
          sim.reason||
          'No RPC simulation was available.'
        )}
      </p>

      <p class="compact">
        This is a neutral zero-data call to the contract,
        not the final transaction you will sign.
      </p>

      ${
        sim.changes?.length
        ?
        `
        <div class="scroll">

          <table>

            <thead>
              <tr>
                <th>State key</th>
                <th>Delta</th>
              </tr>
            </thead>

            <tbody>

              ${
                sim.changes
                  .map(c=>`
                    <tr>
                      <td>
                        <code>${esc(c.key)}</code>
                      </td>
                      <td>
                        ${esc(c.delta)}
                      </td>
                    </tr>
                  `)
                  .join('')
              }

            </tbody>

          </table>

        </div>
        `
        :''
      }

    </div>


    <div class="panel">

      <h3>Why the score moved</h3>

      ${
        q.reasons.length
        ?
        q.reasons
          .map(x=>`
            <div class="check">
              <span>${esc(x)}</span>
              <b>evidence</b>
            </div>
          `)
          .join('')
        :
        '<p>No configured high-severity evidence contributed to the review score.</p>'
      }

      <details>

        <summary>
          How this score is calculated
        </summary>

        <p>
          Historical malicious label +45;
          model threshold alert +30;
          DELEGATECALL +20;
          static state-dependence candidate +10;
          unexpected simulated effects +35;
          witnessed state divergence +25.
          The score is capped at 100 and is not a calibrated probability.
        </p>

      </details>

    </div>


    <div class="panel">

      <h3>Coverage</h3>

      <div class="check">
        <span>Runtime bytecode</span>
        <b>Available</b>
      </div>

      <div class="check">
        <span>ML</span>
        <b>${esc(q.coverage.ml)}</b>
      </div>

      <div class="check">
        <span>Static</span>
        <b>${esc(q.coverage.static)}</b>
      </div>

      <div class="check">
        <span>Historical</span>
        <b>${esc(q.coverage.historical)}</b>
      </div>

      <div class="check">
        <span>RPC baseline simulation</span>
        <b>${esc(q.coverage.simulation)}</b>
      </div>

    </div>


    <details>

      <summary>
        Full analysis evidence
      </summary>

      <pre>
${esc(JSON.stringify(r,null,2))}
      </pre>

    </details>
  `;
}


let backendReady=false;
let rpcReady=false;
let trainedModel=null;

const serviceReady=
  api('/api/health')
    .then(h=>{
      backendReady=h.status==='ok';
      rpcReady=h.rpc_configured===true;
      return h;
    })
    .catch(()=>null);

const modelReady=
  fetch('data/contract-model.json')
    .then(r=>{
      if(!r.ok)
        throw Error('Model unavailable');

      return r.json();
    })
    .then(m=>{
      trainedModel=m;
      return m;
    })
    .catch(()=>null);
