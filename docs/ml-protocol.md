# Contract ML protocol v1 — frozen before model fitting

Date: 2026-09-14. This adds a trained contract-evidence component to the original PreShield problem. It does not replace the transaction-level research question.

Data: PhishingHook v5, Zenodo 15076626, original archive SHA-256 a3a0adf6b344e142a84e7106b01389c483af710f7ddacc6bebbde8f322fdaf6d. Labels are publisher phishing/Phish-Hack versus unflagged; unflagged is not proven benign. Only the released runtime bytecode subset is used. No controlled demo contract is training data.

Exclusions: invalid/empty bytecode, exact bytecode with conflicting labels, and metadata-stripped bytecode with conflicting labels. Report counts, never resolve by choosing the convenient label. Valid Solidity CBOR trailers are removed when a recognized compiler metadata key exists; otherwise retain bytes. PUSH arguments are skipped during disassembly. Truncated PUSH tails are zero-padded by the EVM; keep the instruction but record truncation.

Split: identical opcode sequences with PUSH values removed share one structural group. Fixed-seed group shuffle: 60% groups train, 20% validation, 20% test (sample proportions may differ). Seed 20260914. No repeated split hunting. All sets must have both classes. Exact runtime and structural groups must be disjoint. Structural groups approximate clone families, not known attacker campaigns. Unknown deployment/label times in this subset prevent temporal claims. Near-clone leakage remains possible and is a limitation, not automatically removed by exact grouping.

Features: opcode frequencies (256), log(1+metadata-stripped byte length), log(1+instruction count). No addresses, label-source identifiers, embedded PUSH values, metadata, transaction history, or future information. Scaling learned only on train.

Models: Dummy prior baseline; logistic regression C=1, max_iter=2000 with StandardScaler; random forest 200 trees, max_depth=16, min_samples_leaf=3, class_weight=balanced_subsample, n_jobs=2. Fixed seed. No hyperparameter search. Primary deployable model is logistic regression for portable, auditable exact explanations; random forest is a comparison and will not replace it after viewing test results.

Threshold: choose on validation from 0.50–0.99 in steps of 0.01, maximizing recall subject to validation false-positive rate <=0.05, breaking ties by higher precision then higher threshold. If no threshold qualifies, disable model-driven alerts. Always report threshold=0.5 metrics too. This is an empirical operating point, not a calibrated real-world maliciousness probability.

Evaluation: untouched test set once after selecting threshold. Precision, recall, F1, average precision (step-integrated PR-AUC), ROC-AUC, FPR/FNR, confusion matrix, Brier score and reliability bins. Report prevalence and sample counts. Group bootstrap 500 draws for 95% intervals on precision/recall/F1/AP/FPR, with degenerate draws excluded. Report group-balanced metrics as sensitivity to large families. Log model training duration and per-sample inference latency. Save all held-out predictions and deterministic representative TP/TN/FP/FN cases. Feature attribution explains model arithmetic, not causal malicious behavior.

Deployment: model scores only runtime contract code, never declares transaction maliciousness. Empty code, malformed code, delegation markers, and code outside the training length range produce no model alert. Proxy bytecode must be treated as proxy evidence; no claim to classify hidden implementations. Model unavailability cannot suppress permission/effect warnings. Security decisions remain structured evidence plus explicit deterministic policy. Bytecode on Sepolia/local fixtures is a domain shift; scores there demonstrate plumbing, not real-world performance.

Hypothesis tested: a simple bytecode baseline has discrimination above the prior baseline on this released corpus under structural grouping. Separate, still untested: whether this evidence improves transaction-level hybrid detection on independently adjudicated requests.
