# Reproduction guide

Start with quickstart.md. The tested authoring environment is Linux, Python 3.12.14 and Node 24; exact packages are pinned in requirements.lock.txt and package-lock.json. Windows/macOS instructions are supplied, but those operating systems were not tested here. Precompiled Solidity and fitted models allow normal application launch without Node.

## Application

```
python3 scripts/setup.py
python3 scripts/start.py
```

Windows uses `python` instead of `python3`. Open http://127.0.0.1:8000. Optional `.env` settings are read by start.py; no RPC is needed for the isolated demo or model explorer. Startup does not train a model or broadcast a transaction.

## Refit the seven models

```
python3 scripts/train.py
```

This uses the included frozen corpus and structural-group splits; it writes fitted estimators, test predictions, metrics, model manifest, training log and plots. Thresholds use validation data only. Stop/restart the application afterwards because model objects are cached. Keep your original result directory if you need to compare runs. A repeated experiment on this split is not a new independent validation.

To reacquire the public source from scratch, run `.venv/bin/python -m scripts.download_ml_data`, then `.venv/bin/python -m experiments.prepare_ml`, then training. The acquisition script downloads the pinned PhishingHook release and verifies its SHA-256; it does not run upstream source code. Derived data may be redistributed under the recorded CC BY 4.0 attribution. See data/THIRD_PARTY_NOTICES.md. Dates and campaign identities unavailable in the extracted subset are not invented.

## Checks and controlled experiments

Use `.venv/Scripts/python` in place of `.venv/bin/python` on Windows.

```
.venv/bin/python -m pytest -q
node --test tests/wallet.test.cjs
.venv/bin/python -m scripts.check_model_parity
.venv/bin/python scripts/check_application_flow.py
.venv/bin/python -m experiments.run_controlled
.venv/bin/python scripts/report_results.py
.venv/bin/python scripts/plot_results.py
```

The application-flow script starts and stops its own temporary local HTTP server. Node executes the real UI controllers with a minimal DOM, using real HTTP requests, compiled Solidity/PyEVM, and fitted estimators. It does not control a real browser or MetaMask. Browser/Python parity checks use all 6,697 frozen corpus rows. Local EVM checks use 10 authored scenarios and 11 configurations, not 110 independent attacks.

`npm ci --ignore-scripts` followed by `npm run compile` recompiles the guarded fixtures using pinned solc 0.8.30, optimizer 200, Shanghai target. The outputs include ABI, runtime code and immutable-reference locations. The Dockerfile is optional and untested here because no daemon is available.

## Expected variation

The corpus/split hashes and configuration should match. Floating-point/library/hardware differences can change last digits; wall-clock timings and local chain timestamps/hashes vary. Never replace changed results with prior numbers. Record dependency versions, hardware, seeds, timestamps and generated hashes. Raw prediction files let reviewers recompute all reported metrics.

## Real wallet and real-chain data

Follow sepolia-demo.md for your own wallet, deployments and receipts. Configure a tracing-capable Sepolia endpoint only if you want backend state-diff analysis; an endpoint that supports eth_call alone is insufficient for full token-delta observation. No external RPC or actual MetaMask signature was exercised by the automated authoring tests.

The archive retrieval script `scripts/recover_requests.py` accepts an authorized mainnet archive RPC through PRESHIELD_ARCHIVE_RPC_URL and is read-only. It does not reconstruct every preceding same-block transaction or adjudicate victim intent. The request-level evaluation gate must stay closed until those inputs are independently checked. The included contract benchmark does not bypass that gate.

## Manual acceptance before faculty demonstration

On your laptop, verify layout, keyboard navigation, model explorer, reject/execute/reset, MetaMask connection, chain/account change, user rejection, mined receipt, RPC failure and expired review. Use only test assets. Preserve your real testnet deployment addresses and transaction receipts. The hosted static site has no supported supervised browser preview in the authoring environment; visual QA and actual MetaMask completion remain team acceptance steps.
