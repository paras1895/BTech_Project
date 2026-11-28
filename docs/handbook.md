# PreShield project handbook

## Explain the project in one minute

A wallet confirmation often shows a contract address and function name. It may not clearly explain that approving a spender gives that spender permission to take tokens later. PreShield inspects a proposed transaction before the wallet is asked to sign. It combines several kinds of evidence, explains observable consequences, and tells the user when evidence is incomplete. Our research asks which sources help and what they cost. We have built a runnable local application with trained contract models and controlled EVM execution. Universal fraud detection is not established.

## What Ethereum stores

Ethereum maintains account balances and contract state. An ordinary account is controlled by a signing key. A contract account contains EVM bytecode and persistent storage. A transaction requests execution, specifying sender, destination, value and calldata. The EVM runs the code against state. A successful transaction can change balances, permissions, ownership and other storage, and emit logs. A receipt reports execution status and logs; it does not explain the user's intent.

Gas measures computational work and storage costs. A low gas fee does not imply a low-risk action. Contract calls may invoke other contracts. A top-level function name therefore does not describe every internal effect. Logs can be emitted by malicious contracts and are not by themselves proof that a legitimate token balance changed.

## Transfers versus approvals

A transfer moves an asset now. An ERC20 approval changes the allowance that a spender can use later through transferFrom. MAX_UINT is conventionally treated as unlimited exposure. It can be legitimate, so our output must say what permission changes rather than asserting theft. If the wallet owns 70 tokens and approves 100, up to 70 current tokens are exposed under standard semantics. Future deposits may increase later exposure. We cannot predict the future monetary loss.

NFT operator approval applies to a collection, not just the NFT currently shown in the interface. ERC721 token-specific approve has different semantics from ERC20 approve despite sharing a selector. Our decoder records that ambiguity. Token decimals are display metadata; all arithmetic uses integers in raw units to avoid floating-point rounding.

## Calldata and ABI

The first four bytes are a selector derived from a function signature. Following words encode arguments according to the ABI. Different signatures may collide, and familiar selectors may be implemented with nonstandard behavior. Selector databases are hints. Verified source or a trusted demo deployment gives stronger interface context, but does not prove behavior is benign. Unknown input must remain unknown.

## What simulation can and cannot tell us

Simulation asks what a request does under particular inputs, code, state and block context. It is not a forecast of every possible future execution. State may change before inclusion. A successful eth_call returns data but does not normally supply complete asset deltas. Traces give execution details, and selected pre/post queries give stronger evidence about monitored assets. Missing trace support is missing evidence.

Our local simulator executes on an ephemeral PyEVM chain and rolls back. It measures actual fixture balances rather than inventing a UI outcome. This is genuine EVM execution, but synthetic contracts and local timing cannot demonstrate real-world generalization or public RPC latency.

## Why multiple sources

Semantics explains requested operations. Permission analysis estimates exposure. Simulation observes one execution. Static analysis examines code without executing every possible state. Historical evidence supplies context available before the request. Their combination may help, but may also duplicate assumptions and produce false warnings. The ablation study removes one source at a time to see what changes. Our current static signal is coarse and historical data are unavailable, so the present ablations cannot establish a research advantage.

## The research contribution we can defend today

Today: a documented audit, a runnable local application, seven trained classical models on a released real-bytecode corpus, grouped held-out contract metrics, controlled EVM experiments, a tested warning pipeline, and explicit limits. We cannot yet defend superior maliciousness detection, novelty over SIMGUARD, or calibrated risk prediction. The next contribution depends on an independently adjudicated corpus and fair baselines. The original problem statement remains unchanged; we tightened the evidence standards, not the purpose.

## What the team should learn and own

Student 1: data provenance, request roles, historical replay and split integrity. Student 2: decoder, permission semantics, API and security tests. Student 3: EVM simulation, static-analysis improvement, baseline implementation and latency. Student 4, if available: wallet integration, evidence UI, experiments and documentation. With three students, share UI/documentation and reduce optional features. Every student should reproduce the local suite and explain at least one false warning and one blind spot.

An appropriate semester sequence is fundamentals and reproduction, data/replay pilot, stronger baselines, improved contract analysis, real-world freeze and evaluation, then error analysis and writing. Stop adding modules if they cannot test a hypothesis. No GNN, LLM classifier, Kafka or Kubernetes is needed for the present questions.

## How to discuss negative results

If all ordinary ERC20 code triggers static suspicion, report that the signal lacks specificity and needs path-relevant analysis. If historical evidence adds nothing because there is no historical corpus, report the ablation as uninformative—not evidence that history never helps. If the UI is clear to the developers, do not call it a user study. If 10 authored scenarios pass, say 10 authored scenarios were exercised; do not call it 100% attack detection.


## How a trained model fits into this application

A dataset row here is runtime bytecode plus a publisher label. Bytecode is the machine program executed by the EVM. An opcode is one machine instruction. We count opcode frequencies and code lengths to turn each program into 258 numbers called features. A model learns patterns connecting those numbers with the supplied contract labels. The model does not see user private keys or an Ethereum account balance unless separately supplied to another analysis module.

Training is an offline operation: `scripts/train.py` reads the frozen corpus, fits seven algorithms, chooses thresholds on validation examples and writes model files. Inference is a later operation: when you click Analyze, the application extracts the same features from the target runtime code and applies saved model parameters. The Model explorer displays this computation for all seven algorithms. An .joblib file stores a fitted estimator; the manifest records its hash and configuration. Only trusted project-created files should be loaded.

The test partition has 1,289 contracts. It is used to calculate errors and ranking quality, not to fit weights. A false positive means an unflagged publisher example raised a model alert; a false negative means a publisher-positive example did not. These are errors relative to dataset labels, not independently proven theft outcomes. Average precision summarizes the precision–recall ranking. FPR divides false alerts by negative examples. Precision divides positive-labelled alerts by all alerts. They answer different questions.

## The smallest complete request walkthrough

Choose a local token transfer. The UI sends an unsigned request description to FastAPI. The engine reads the local block/state, decodes transfer arguments, inspects permissions, simulates the compiled contract on a snapshot, measures monitored balances, scans runtime code, computes the logistic model result and looks up configured historical records. Fusion creates the warning/unknown result and evidence-based text. Simulation is rolled back. Reject discards the request; explicit acknowledged local execution commits it to the isolated chain and returns a receipt.

Choose the Sepolia tab for a public testnet workflow. MetaMask supplies your public account. The application prepares a request and previews it. If backend RPC is configured, extra analysis is attached; otherwise the visible coverage is limited. Continue asks MetaMask to sign and submit. The application never obtains the private signing key. A pending transaction and a confirmed transaction are different states, so wait for the actual receipt.

## Where deployment happens

You deploy the complete application on your own laptop with the two commands in quickstart.md. FastAPI serves both the interface and Python API at one local address. Your professor can watch fresh executions, inference and retraining there. The supplied hosted page is convenient for viewing results but cannot run seven Python estimators or a PyEVM chain by itself. You do not need a paid cloud service or someone else's deployment to demonstrate the project.

Deploying a Solidity contract is a separate action from starting the web application. On Sepolia, a deployment is a transaction creating a contract address. The wallet panel submits the included guarded test-contract bytecode through your MetaMask confirmation. Save your actual deployment receipts and addresses. The local EVM demo deploys its own fixtures automatically and has no public-chain addresses you should cite as Sepolia evidence.

## Learning order for the team

First launch the app and explain transfer versus approval using test assets. Next inspect one request JSON and locate sender, target, calldata, value and block. Then read the corresponding Solidity function and compare simulated before/after balances. Next read the data manifest and run one model example; only then study training features, thresholds and metrics. Finally reproduce tests and rehearse your own MetaMask run. Use viva.md to check whether you can explain each claim in plain language without memorizing a script.
