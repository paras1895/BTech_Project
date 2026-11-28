(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g,
    c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  function decideKind(raw) {
    if (/^0x[0-9a-fA-F]{40}$/.test(raw)) return { kind: 'address', value: raw };
    if (/^0x(?:[0-9a-fA-F]{2})+$/.test(raw)) return { kind: 'bytecode', value: raw };
    throw new Error('Enter an address (0x + 40 hex) or bytecode (0x + even hex).');
  }

  $('#run').onclick = async () => {
    const btn = $('#run');
    btn.disabled = true;
    $('#decision').innerHTML = '';
    $('#cards').innerHTML = '';
    $('#status').textContent = 'Running…';

    try {
      const raw = $('#address').value.trim();
      const sender = $('#sender').value.trim() || null;
      const t = decideKind(raw);

      const body = { sender, chain_id: 11155111 };
      if (t.kind === 'address') body.address = t.value;
      else body.bytecode = t.value;

      const t0 = performance.now();
      const res = await fetch('/api/contract/sweep', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      let data;
      try { data = await res.json(); }
      catch { throw new Error('Response was not JSON (HTTP ' + res.status + ')'); }
      if (!res.ok) throw new Error(data.detail || ('HTTP ' + res.status));
      const t1 = performance.now();

      render(data, t1 - t0);
      $('#status').textContent = 'Done in ' + (t1 - t0).toFixed(0) + ' ms.';
    } catch (e) {
      $('#status').textContent = 'Error: ' + e.message;
    } finally {
      btn.disabled = false;
    }
  };

  function render(d, elapsed) {
    const dClass = d.decision === 'WARNING' ? 'warning'
                 : d.decision === 'NO_OBSERVED_WARNING' ? 'clear'
                 : 'unknown';
    $('#decision').innerHTML =
      '<div class="decision ' + dClass + '">' +
        '<div class="eyebrow">FINAL VERDICT</div>' +
        '<h2>' + esc(d.decision.replace(/_/g, ' ')) + '</h2>' +
        '<ul class="reasons">' +
          d.reasons.map(r => '<li>' + esc(r.text) + '</li>').join('') +
        '</ul>' +
      '</div>';

    const cards = [];

    // --- ML ---
    const ml = d.cards.ml;
    const mlBig = ml.status === 'scored'
      ? '<div class="big">' + (ml.score != null ? ml.score.toFixed(3) : '—') + '</div>' +
        '<div class="label">threshold ' + ml.threshold + ' · ' +
          (ml.alert ? 'ALERT' : 'no alert') + '</div>'
      : '<div class="big">out of scope</div>' +
        '<div class="label">' + esc(ml.reason || '') + '</div>';
    const mlExtra = ml.contributions
      ? '<details><summary>Why this score</summary><table>' +
        '<tr><th>Feature</th><th>Contribution</th></tr>' +
        ml.contributions.map(c =>
          '<tr><td class="mono">' + esc(c.feature) + '</td><td>' +
            c.contribution.toFixed(3) + '</td></tr>').join('') +
        '</table></details>'
      : '';
    cards.push(card('1. Machine-learning score', mlBig, mlExtra));

    // --- permissions ---
    const perm = d.cards.permissions;
    const permRows = perm.hits.map(h => {
      if (h.error) {
        return '<tr><td>' + esc(h.candidate) + '</td>' +
               '<td colspan="2" class="mono">' + esc(h.error) + '</td></tr>';
      }
      const worst = (h.signals || []).reduce((acc, s) => {
        if (s.severity === 'high_exposure') return 'high';
        if (s.severity === 'exposure' && acc !== 'high') return 'exposure';
        if (s.severity === 'unknown' && !acc) return 'unknown';
        return acc;
      }, null);
      return '<tr><td>' + esc(h.candidate) + '</td>' +
             '<td class="mono">' + esc(h.function || '—') + '</td>' +
             '<td>' + (worst ? '<span class="pill ' + worst + '">' + worst + '</span>' : '—') +
             '</td></tr>';
    }).join('');
    cards.push(card('2. Permission analysis',
      '<div class="big">' + perm.dangerous_found + ' / ' + perm.tested + '</div>' +
      '<div class="label">candidates with broad-authority signals</div>',
      '<table><tr><th>Candidate</th><th>Decoded</th><th>Severity</th></tr>' +
        permRows + '</table>'
    ));

    // --- simulation ---
    const sim = d.cards.simulation;
    if (!sim.available) {
      cards.push(card('3. Simulation',
        '<div class="big">skipped</div>',
        '<div class="label">' + esc(sim.unavailable_reason || 'RPC not configured') + '</div>'));
    } else {
      const rows = sim.results.map(r => {
        if (r.error) {
          return '<tr><td>' + esc(r.candidate) + '</td>' +
                 '<td colspan="2" class="mono">' + esc(r.error) + '</td></tr>';
        }
        const pill = r.status === 'success' ? 'success'
                   : r.status === 'revert' ? 'revert'
                   : 'unavailable';
        const changes = r.changes ? r.changes.length : 0;
        return '<tr><td>' + esc(r.candidate) + '</td>' +
               '<td><span class="pill ' + pill + '">' + esc(r.status) + '</span></td>' +
               '<td>' + changes + ' change' + (changes === 1 ? '' : 's') + '</td></tr>';
      }).join('');
      const note = (sim.with_changes === 0 && sim.succeeded > 0)
        ? '<p class="muted" style="font-size:0.8rem;margin-top:0.5rem">Note: ' +
          sim.succeeded + ' call(s) succeeded but no state changes were observed. ' +
          'This usually means the provider does not support <code>debug_traceCall</code>.</p>'
        : '';
      cards.push(card('3. Simulation',
        '<div class="big">' + sim.with_changes + ' / ' + sim.tested + '</div>' +
        '<div class="label">candidates that produced observable state changes</div>' +
        note,
        '<table><tr><th>Candidate</th><th>Status</th><th>Observed</th></tr>' +
          rows + '</table>'
      ));
    }

    // --- static ---
    const st = d.cards.static;
    cards.push(card('4. Static bytecode analysis',
      '<div class="big">' + (st.candidate ? 'candidate' : 'quiet') + '</div>' +
      '<div class="label">' + (st.size_bytes || '—') + ' bytes · ' +
        (st.conditional_jumps || 0) + ' conditional jumps</div>',
      '<table>' +
        '<tr><th>State opcodes</th><td>' +
          esc((st.state_opcodes || []).join(', ') || 'none') + '</td></tr>' +
        '<tr><th>External calls</th><td>' +
          esc(Object.entries(st.external_calls || {})
              .map(([k, v]) => k + '×' + v).join(', ') || 'none') + '</td></tr>' +
        '<tr><th>DELEGATECALL</th><td>' +
          (st.delegatecall ? 'present' : 'absent') + '</td></tr>' +
      '</table>'
    ));

    $('#cards').innerHTML = cards.join('');
  }

  function card(title, big, extra) {
    return '<div class="card">' +
      '<h3>' + esc(title) + '</h3>' +
      big +
      (extra ? '<div style="margin-top:0.85rem">' + extra + '</div>' : '') +
      '</div>';
  }
})();
