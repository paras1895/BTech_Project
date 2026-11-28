# Run PreShield independently

Use the downloaded source directory containing README.md, backend/, preshield/ and artifacts/. Do not run inside the outer ZIP wrapper or inside dist/.

## First launch

Install Python 3.12. In a terminal in the project directory:

```
python3 scripts/setup.py
python3 scripts/start.py
```

Windows: use `python`. Open http://127.0.0.1:8000. This serves the frontend and API together, so no second frontend server or CORS configuration is needed. There is no `npm start` requirement.

The setup installs pinned Python packages. Precompiled Solidity artifacts, frozen data and trained models are included. After installation, the local EVM demo and model explorer work offline. Do not delete artifacts/models/ or data/corpus/ if you want to show/reproduce the ML work.

## First demonstration

1. Live local demo → ETH transfer → Analyze. Observe request, block, simulation and ML out-of-scope status for an address with no code. Nothing is permanently executed yet.
2. Acknowledge → Execute on local demo chain. A real receipt from the isolated PyEVM chain appears. It is not a Sepolia/mainnet hash.
3. Unlimited approval → Analyze. Inspect spender, unlimited allowance and current exposure. Reject; no request is committed.
4. Unexpected extra token transfer → Analyze. The test vault takes an extra monitored asset beyond the displayed intent limit.
5. State-dependent execution → Analyze. Compare the baseline with the documented authorized setter transition. This is a fixture-specific witness.
6. Model explorer → select an example → Run inference. All seven models load from fitted local artifacts; the model scores and thresholds are calculated anew.
7. Research results → inspect actual tables and confusion matrices. Explain the difference between publisher labels and known transaction intent.

## Show training, not just a saved table

In a second terminal run `python3 scripts/train.py`. This reads the real frozen corpus, fits the seven estimators, selects thresholds using validation, evaluates the fixed test set and regenerates outputs. The terminal prints per-model training/evaluation progress. Restart the app after completion to reload models. Timing can differ across machines; no exact wall-clock promise is made.

Look at artifacts/models/manifest.json, the seven .joblib files, artifacts/metrics/ml-training.log, ml-test-predictions.csv, ml.json and data/manifests/ml-splits.json. The training script and fixed parameters are the evidence of reproducibility. Repeating a fixed test is not collecting a new independent study.

## Troubleshooting

- Port in use: `python3 scripts/start.py --port 8001`, then open that port.
- `python3` not found on Windows: use `python`.
- Models unavailable: verify the archive was fully extracted, run setup, and check artifacts/models/. Run training if files were lost.
- Seven-model requests slow initially: first access loads model files; subsequent requests use the cache.
- Hosted page says local API unavailable: open the laptop URL above. The hosted static page does not run Python or the local EVM.
- Sepolia analysis unavailable: a configured RPC may lack tracing. Local execution is unaffected. Do not interpret missing evidence as a safe verdict.
- After changing .env: restart the server. Never put private keys, seed phrases, or wallet passwords there.
- Empty historical evidence is expected until a provenance-reviewed label file is configured.

## Docker option

The Dockerfile runs the same application on port 8000. Docker is optional and requires an installed daemon. Build/run commands:

```
docker build -t preshield .
docker run --rm -p 127.0.0.1:8000:8000 preshield
```

The Docker route has not been exercised in this workspace because no Docker daemon is available. Native Python is the tested setup.
