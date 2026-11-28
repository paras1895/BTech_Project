# Release capability and evidence boundary

| Capability | Implemented behavior | Verification / limit |
|---|---|---|
| Local application | One FastAPI process serves API and browser interface | Native Python path tested; Docker supplied, not run |
| Live local pipeline | Decode → permissions → simulation → static → history → ML → fusion → explanation | Fresh EVM/API execution; pipeline is sequential |
| Local execution decision | Review, reject, one-use execute, state binding, expiry | Tested using isolated PyEVM receipts |
| Token/NFT decoder | Common ERC20/721 operations, ERC1155 single/batch, bounded bytes[] multicall, known vault batch | Selector candidates remain uncertain; no universal ABI resolver |
| Permission exposure | Allowance/current balance cap, unlimited, NFT collection/token permission | Future loss cannot be inferred |
| Simulation | Local snapshot rollback; RPC eth_call and optional traces/state overrides | Monitored universe only; complete arbitrary asset effects not established |
| Static evidence | PUSH-aware, metadata-aware opcode triage | No taint/CFG proof or symbolic execution |
| Model component | Seven fitted models, default logistic; score/threshold/abstention and arithmetic explanations | Contract publisher labels, not transaction maliciousness |
| Historical context | Optional validated labels filtered by availability cutoff; RPC nonce/balance | No included campaign feed; nonce is not interaction count |
| Disagreement | Fixture-specific authorized setter witness | Not general evasion detection |
| Wallet workflow | EIP1193 connection, Sepolia guard, deployments, review, reject, recheck, send, receipt | Provider/DOM harness tested; actual user-wallet acceptance pending |
| Seven-model research | Fixed splits, validation thresholds, test predictions, CIs, error examples, curves | Exploratory corpus study with weak negative labels |
| Research dashboard | Generated artifact-driven tables, errors, ablations and latency | No hard-coded invented metrics |
| Hosted interface | Static dashboard, browser logistic inference, wallet preview | Python/local EVM/seven-model inference run on the user's laptop |
| Out of scope | EIP712/Permit2/orders, 4337, 7702 execution, browser-wide interception, full proxy paths | Unsupported interactions must not be declared safe |

A complete runnable scoped application is distinct from proving the full research hypothesis. Real-request label acquisition, fair reproduction of strong published systems, campaign/temporal validation, and a team-operated Sepolia demo remain necessary for stronger paper claims.
