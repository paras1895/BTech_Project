# Ten-minute faculty demonstration

Rehearse on your own laptop using quickstart.md. Have the local app running, training log and dataset manifest ready, and a test-only MetaMask account with Sepolia test ETH. Deploy test contracts before the timed demo. Prepare a short recording of your own successful Sepolia run as a network-failure fallback, labelled as a recording.

| Time | Show | Explain accurately |
|---|---|---|
| 0–1 min | One approval request | A wallet authorizes execution or permissions; gas cost does not describe all consequences. Unlimited permission can be legitimate but exposes assets. |
| 1–2 min | docs/architecture.md | Decode → permission/simulation/code/history evidence → deterministic explanation → review. The model contributes contract evidence; it does not decide theft with certainty. |
| 2–3 min | Live local demo: token transfer | Analyze executes compiled Solidity and rolls back. Acknowledge and Execute produces a local EVM receipt and changes test balances. Clearly identify the isolated chain. |
| 3–4 min | Unlimited approval, then Reject | Show spender, requested allowance, current exposure. Rejection prevents this new request from being committed; it does not revoke previous approvals. |
| 4–5 min | NFT collection permission and extra-transfer case | Explain collection-wide operator authority, then show the second token leaving in the controlled vault. The extra effect is measured, not inferred from a scary address. |
| 5–6 min | State-dependent execution | Show the same request under two feasible states and the known controller transition. This demonstrates a preview limitation, not universal simulation-evasion detection. |
| 6–7 min | Model explorer and training artifacts | Select held-out bytecode and run all seven fitted models. Open train_ml.py, frozen splits, .joblib files and ml-training.log. Explain that training happened offline and inference happens on each request. |
| 7–8 min | Research dashboard | 6,697 usable real bytecodes, 1,289 test examples; compare precision/recall/AP and confusion matrices. Show the failed Naive Bayes operating point as well as the stronger models. |
| 8–9 min | Your MetaMask on Sepolia | Connect and show network/account. Analyze a small test transfer, continue, approve in MetaMask and wait for your actual receipt. If network is slow, show the genuine pending status rather than a fabricated confirmation. |
| 9–10 min | Limitations and contribution | Explain source labels, grouped split, remaining campaign/temporal leakage, model abstention, and missing transaction-level ground truth. Contribution is a reproducible implementation and measured baseline study; superiority and publication readiness remain unproven. |

Do a full retraining before the faculty meeting, not in the middle of the ten-minute talk. You can start scripts/train.py in a second terminal to show genuine progress if time permits. It is acceptable that training takes time. Restart the app only after training finishes. Do not repeatedly tune to the same test set.

## Four-person preparation

1. Blockchain/API owner explains transaction fields, approvals, EVM snapshots, RPC limits and Python integration tests.
2. Data/ML owner explains provenance, label conflicts, group splits, features, thresholds, seven model differences and errors.
3. Frontend/wallet owner demonstrates reject/reanalysis/MetaMask/testnet receipt and explains key isolation.
4. Research/reproduction owner maintains protocol, plots, citations, model card, threat model and critical review.

For three students, combine the last two roles. Every member should independently launch the app and explain the entire pipeline; role division is not a reason to know only one screen.

## Evidence to submit

Submit source, pinned dependencies, model artifacts, dataset/split manifests, generated predictions/metrics/plots, test logs, this demo script, and your own receipt/evidence exports. State which code was assisted and which checks you personally reproduced according to your department's rules. Maximum marks cannot be guaranteed; a reproducible demo and technically honest answers are stronger than unsupported accuracy claims.
