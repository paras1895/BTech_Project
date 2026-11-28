/* Transaction review page. Calls POST /api/analyze and renders the full hybrid evidence. */
(function () {
  'use strict';

  const $ = s => document.querySelector(s);
  let lastResponse = null;

  const pad = (hex, bytes) => hex.replace(/^0x/, '').toLowerCase().padStart(bytes * 2, '0');
  const addrWord = a => pad(a, 32);                       // address left-padded to 32 bytes
  const uintWord = n => BigInt(n).toString(16).padStart(64, '0');

  const SPENDER = '0xabababababababababababababababababababab';

  const PRESETS = {
    'unlimited-approve': {
      data: '0x095ea7b3' + addrWord(SPENDER) + 'f'.repeat(64),
      value: '0x0',
    },
    'finite-approve': {
      data: '0x095ea7b3' + addrWord(SPENDER) + uintWord(10n * 10n ** 18n),
      value: '0x0',
    },
    'set-approval-for-all': {
      data: '0xa22cb465' + addrWord(SPENDER) + uintWord(1n),
      value: '0x0',
    },
    'native-transfer': {
      data: '0x',
      value: '0xe8d4a51000',   // 0.000001 ETH
    },
  };

  document.querySelectorAll('[data-preset]').forEach(btn => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.preset;
      if (key === 'clear') {
        $('#data').value = '';
        $('#value').value = '0x0';
        $('#status').textContent = 'Cleared.';
        return;
      }
      const p = PRESETS[key];
      if (!p) return;
      $('#data').value = p.data;
      $('#value').value = p.value;
      $('#status').textContent = 'Preset loaded. Enter your wallet address in "sender", then click Analyze.';
    });
  });

  $('#run').addEventListener('click', async () => {
    const runBtn = $('#run');
    runBtn.disabled = true;
    $('#status').textContent = 'Sending to /api/analyze…';
    $('#result').innerHTML = '';
    $('#download').disabled = true;
    lastResponse = null;

    try {
      const sender = $('#sender').value.trim();
      const to = $('#to').value.trim();
      const data = $('#data').value.trim() || '0x';
      const value = $('#value').value.trim() || '0x0';
      const chainId = parseInt($('#chain').value.trim() || '11155111', 10);

      if (!/^0x[0-9a-fA-F]{40}$/.test(sender)) throw new Error('sender must be a 20-byte hex address starting with 0x');
      if (!/^0x[0-9a-fA-F]{40}$/.test(to)) throw new Error('to must be a 20-byte hex address starting with 0x');
      if (!/^0x(?:[0-9a-fA-F]{2})*$/.test(data)) throw new Error('data must be even-length hex starting with 0x');

      const body = { sender, to, data, value, chain_id: chainId };

      const res = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });

      let json;
      try {
        json = await res.json();
      } catch (parseErr) {
        throw new Error('Response was not JSON (HTTP ' + res.status + ')');
      }
      if (!res.ok) {
        throw new Error(typeof json.detail === 'string' ? json.detail : ('HTTP ' + res.status));
      }

      lastResponse = json;
      $('#result').innerHTML = evidenceHTML(json);

      const decision = (json.risk && json.risk.decision) || 'UNKNOWN';
      const reasons = (json.risk && json.risk.reasons) || [];
      $('#status').textContent =
        'Decision: ' + decision +
        (reasons.length ? ' — ' + reasons.length + ' reason' + (reasons.length === 1 ? '' : 's') : '');
      $('#download').disabled = false;
    } catch (e) {
      $('#status').textContent = 'Error: ' + e.message;
      $('#result').innerHTML =
        '<div class="unknown"><h2>Request failed</h2><p>' + escapeHtml(e.message) + '</p></div>';
    } finally {
      runBtn.disabled = false;
    }
  });

  $('#download').addEventListener('click', () => {
    if (!lastResponse) return;
    downloadJSON('preshield-analyze-response.json', lastResponse);
  });

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  }

  // Prefill sender from query string if provided: ?sender=0x...
  const params = new URLSearchParams(location.search);
  if (params.get('sender')) $('#sender').value = params.get('sender');
  if (params.get('to')) $('#to').value = params.get('to');
})();
