#!/bin/sh
set -eu
# Full Linux/macOS reproduction. Uses the fixed dataset; does not tune to the test set.
npm ci --ignore-scripts
npm run compile
python3 scripts/setup.py
python3 scripts/train.py
.venv/bin/python -m pytest -q
node --test tests/wallet.test.cjs
.venv/bin/python -m scripts.check_model_parity
.venv/bin/python scripts/check_application_flow.py
.venv/bin/python -m experiments.run_controlled
.venv/bin/python scripts/report_results.py
.venv/bin/python scripts/plot_results.py
