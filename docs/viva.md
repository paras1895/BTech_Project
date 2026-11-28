# Viva questions and technically defensible answers

**What are the input and output?** An unsigned transaction plus analysis context enters. Structured permission/effect/code/history evidence and warning/unknown status leave. The wallet signs only after an explicit user decision.

**Is an unlimited approval malicious?** No. It is broad exposure. Malicious intent needs separate evidence. Future token deposits can increase exposure.

**Why not just use eth_call?** It executes one snapshot and usually returns function data rather than complete asset deltas. A successful call does not establish safety or future execution equivalence.

**Is local simulation fake?** No. The experiment executes compiled Solidity on PyEVM and measures fixture state. The contracts and scenarios are synthetic; that limits generalization.

**Do you detect simulation phishing?** We demonstrate feasible preview divergence for a controlled contract and expose candidate static signals. General real-world detection is not yet established.

**Does SLOAD prove evasion?** No. Ordinary applications use storage. Co-occurrence with JUMPI is only coarse triage, not a proven dependency on a harmful path.

**What is the difference between static and dynamic analysis?** Static examines program representations; dynamic observes particular executions. Neither automatically covers all states. Our static version is limited opcode scanning; our local dynamic version executes and rolls back.

**Why do selectors not guarantee meaning?** Collisions and nonstandard implementations exist; ERC20 and ERC721 share some selectors. ABI decoding describes candidate arguments, not trustworthiness.

**What happens with a proxy?** DELEGATECALL is surfaced, but implementation resolution and path analysis are incomplete. We must not silently mark the proxy safe.

**What is your novelty?** No established novelty claim yet. The intended research is a reproducible incremental-evidence evaluation under realistic labels, family separation, state uncertainty and latency. Generic hybrid combination and wallet warnings already exist.

**Where is ML?** Seven models are fitted on a licensed public runtime-bytecode corpus. Logistic regression is the default supporting contract signal; the local model explorer runs all seven. Contract publisher labels support this narrow benchmark, not transaction-theft ground truth.

**Why avoid accuracy?** Rare positive prevalence can make an always-benign classifier look accurate. We need precision, recall, PR ranking measures, coverage and category errors with independent labels.

**What is leakage?** Information that would be unavailable in real deployment, or correlated examples across splits. Examples are future malicious labels, bytecode clones and the same campaign in train and test.

**Why not use previous-block state for every replay?** Prior transactions in the same block may change state. Exact pre-transaction state must include them.

**How are explanations generated?** Deterministic templates from recorded evidence. No LLM invents a consequence. Human usefulness still requires a real user study.

**Do you protect all DApps?** No. Level 1 protects requests routed through our controlled adapter. A browser-wide interceptor has not been built.

**Can your backend steal a seed phrase?** It has no seed/private-key input or signing endpoint. MetaMask retains keys. This does not protect against an already compromised browser/OS.

**Does Reject undo an earlier approval?** No. It discards the current unsent request only. Revoking an existing on-chain allowance requires a separate signed transaction.

**Is the frontend the full security engine?** The hosted static frontend has a limited wallet-RPC preview. The Python EVM/seven-model application runs locally; the same-origin interface uses its API. The hosted page can run the exported logistic model in the browser.

**How should we describe the current results?** A held-out contract-label benchmark with seven models, 10 authored local scenarios across 11 evidence configurations, API/controller tests and measured latency. These support narrower claims than malicious-transaction detection.

**What would cause paper rejection today?** No independently labeled request corpus, weak static baseline, fixture-specific state probes, missing historical analysis, no fair published-system reproduction, and no real-wallet end-to-end validation. The review document records these explicitly.


**Why seven models?** They provide linear, simple-tree, bagging, randomized-tree, boosting, conditional-independence and nearest-neighbor baselines. Model count is not novelty. Fixed configurations and negative results are part of the comparison.

**Did you reproduce PhishingHook?** We reused its attributed public bytecode data, applied our documented exclusions/group split, and trained our own classical baselines. We did not reproduce its published detector or claim a fair direct performance comparison.

**Why does Naive Bayes show zero recall?** No candidate threshold met the validation false-positive target, so its alert policy was disabled. Zero precision is the evaluator's zero-division convention when there are no alerts; it does not mean every contract was classified incorrectly. Ranking metrics remain reported.

**Why not use the model with the highest test score in the wallet?** Selecting on the test leaderboard would weaken our evaluation. Logistic regression remains the previously chosen default for inspectable arithmetic. A deployment-model change should be selected on development data and assessed on a new untouched test set.

**What is the train/validation/test distinction?** Training fits weights and transformations. Validation chooses the warning threshold. Test estimates performance after those choices. A repeated evaluation on the same test data is not an independent study.

**Is 95% precision a 95% chance that my transaction is malicious?** No. Precision describes alerts under the labelled test population and selected threshold. The score is uncalibrated and the target is contract labels. Traffic prevalence, source bias, uncertainty and transaction context differ in deployment.

**How do you prevent clone leakage?** Identical opcode sequences after recognized metadata removal and PUSH-immediate exclusion are grouped into one partition. Conflicting normalized labels are quarantined. Changed instruction sequences or unidentified campaigns can still cross partitions; we disclose this remaining risk.

**What happens when the app cannot analyze a contract?** ML abstains and the engine preserves missing evidence. Permissions and effects can still warn. Unknown is not safe. General proxy/signature/account-abstraction behavior is outside current coverage.
