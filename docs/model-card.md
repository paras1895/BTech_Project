# PreShield contract-model card

## Intended use

Supporting bytecode evidence during a controlled Ethereum pre-signing research workflow, and comparative undergraduate ML experiments. Default: logistic regression. The model does not replace permission/effect analysis, label a transaction malicious, or certify safety.

Seven estimators are trained and persisted: logistic regression, decision tree, random forest, Extra Trees, histogram gradient boosting, Gaussian Naive Bayes, K-nearest neighbors. Exact settings are frozen in ml-protocol-v2.md and implemented in experiments/train_ml.py. The prior reference is not counted as a learned model.

## Data and target

PhishingHook v5 runtime bytecodes, CC BY 4.0, DOI 10.5281/zenodo.15076626. The paper describes Ethereum contracts collected over October 2023–October 2024. Our subset provides runtime code and publisher labels, not per-request intent, exact pre-state, campaign membership, reliable deployment timestamps, or independently adjudicated benign status.

Target 1: publisher phishing/Phish-Hack flag. Target 0: publisher unflagged class. 29 exact bytecodes appear in both classes. After recognized Solidity metadata removal, 56 normalized codes have conflicting labels; 303 associated rows are quarantined. This is a limitation of a bytecode-only task, not necessarily proof that the publisher mislabelled deployed contracts: identical code can be used in different contexts.

Remaining 6,697 rows form 3,559 exact opcode-sequence groups. Train 4,179 / validation 1,229 / test 1,289 samples; group counts 2,135 / 712 / 712. PUSH values and recognized metadata are excluded from features. Exact opcode sequence determines split grouping. Near-clones with changed sequences and shared campaigns can remain across splits. There is no temporal-split claim.

## Features and thresholds

258 features: frequencies for 256 opcode values and log-transformed byte/instruction lengths. Disassembly skips PUSH operands. Scalers fit only the training partition. Thresholds are selected on validation to maximize recall subject to FPR <=5% among thresholds 0.50–0.99. If none qualifies, the alert threshold is disabled. Test FPR may exceed the target.

Outputs are uncalibrated corpus scores. The release reports Brier scores and reliability plots to expose calibration limitations. It does not claim population-level maliciousness probabilities. The binary labels, curated prevalence and source-selection process limit transportability to wallet traffic.

## Reported evaluation

See ml-results.md and artifacts/metrics/ml.json. Every prediction is in ml-test-predictions.csv. Group bootstrap intervals, group-balanced sensitivity, confusion matrices, threshold=0.5 results and validation threshold sensitivity are included. Fixed held-out examples provide model arithmetic and disagreements; causal error adjudication of transaction effects remains unavailable.

The seven-model extension was requested after v1 LR/RF results were seen. It is explicitly exploratory. V1 outputs are preserved. The default model was not switched based on the expanded test leaderboard.

## Application policy

Empty runtime code, delegated account markers, any DELEGATECALL, and bytecode lengths outside the training range produce ML abstention. A negative model prediction cannot clear a permission/effect warning. Report the abstention count and positive alert recall over ALL test samples as well as classifier metrics. Static triage and ML share bytecode inputs; they are not statistically independent evidence sources.

The browser's portable logistic implementation is checked against Python on all 6,697 corpus rows. The local comparison API loads seven project-generated, hash-checked fitted estimators from a fixed directory; it accepts no model-file uploads. Joblib files must only come from the trusted project/training pipeline. Dependencies are pinned for compatibility.

## Non-uses

No mainnet-fund protection guarantee, drainer campaign attribution, future-loss estimate, generic simulation-evasion verdict, independent user-study claim, commercial-wallet superiority, or claim that seven models constitute novelty.
