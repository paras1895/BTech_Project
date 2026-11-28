# Application release 0.2 validation

Measured in the authoring Linux/Python 3.12 environment on 2026-09-15. See the logs and JSON under artifacts/metrics/. These are actual executions; manual acceptance items are not included in pass totals.

| Check | Result | Scope |
|---|---|---|
| Python suite | 31 passed; 2 third-party deprecation warnings | Analysis/API/lab/model integrity, state overrides and ABI cases |
| Wallet provider/DOM harness | 9 passed | Exact request, acknowledgement, rejection, expiry, chain/account/input changes and fresh evidence |
| UI-controller integration | 8 checks passed; 25 real HTTP requests | UI → FastAPI → PyEVM and seven fitted estimators; balance rollback/commit, reset, mismatch and divergence |
| Portable feature/inference parity | All 6,697 corpus rows passed | Node implementation compared with Python; max feature error about 8.88e-16 |
| Controlled experiment | 9 checks passed; 10 scenarios × 11 modes | Fresh compiled-contract execution; 110 evaluations are not independent attack samples |
| Seven-model training | Completed; predictions and fitted artifacts saved | Fixed structural-group train/validation/test split; exploratory expanded comparison |
| JavaScript syntax | Passed for application scripts | Parse validity, not browser rendering |
| Native setup | Completed in existing tested virtual environment | Pinned dependencies and editable package installation; not a fresh Windows/macOS install |
| Static figures | Comparison and confusion-matrix PNGs visually inspected | Readable labels; measured outputs only |

## Not exercised here

Actual MetaMask extension, user-signed Sepolia transactions, live public-RPC trace/state-override capability, browser layout/mobile/keyboard acceptance, Docker runtime and XeLaTeX compilation. The packaged wallet/deployment code and runbooks support these team checks; supplied logs do not claim they occurred.

The complete Python/local-EVM application is a local single-user deployment. The hosted static interface does not run the backend or seven Python estimators. The broader publication checkpoint remains partial because independent harmful-transaction labels, campaign/temporal tests, strong published baseline reproduction and general simulation-evasion analysis are missing.
