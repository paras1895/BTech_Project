# PreShield 0.2 architecture

The input is an unsigned Ethereum request: sender, destination, calldata and ETH value. Analysis attaches a chain/block snapshot and declared effect limits where available. The output separates permission exposure, observed effects, static evidence, historical labels, contract-model scores and uncertainty. The application never turns an unlimited approval alone into a malicious label.

```mermaid
flowchart TD
 A["DApp request"] --> B["Capture and decode"]
 B --> C["Permissions and simulation"]
 B --> D["Bytecode: static and trained ML"]
 B --> E["History at evidence cutoff"]
 C --> F["Evidence fusion and explanation"]
 D --> F
 E --> F
 F --> G{"User decision"}
 G -->|Reject| H["Discard request"]
 G -->|Continue| I["Recheck request and evidence"]
 I --> J["Local test execution or MetaMask"]
```

This is a conceptual diagram. The Python engine currently executes modules sequentially, with explicit timing per module. ML and static scanning share bytecode and must not be counted as independent sources.

## Runtime paths

| Path | Execution | Where models run | What it establishes |
|---|---|---|---|
| Local app: Live local demo | Compiled Solidity in isolated PyEVM; simulation snapshots and rolls back; Continue commits locally | Python, default logistic model | End-to-end engineering behavior with controlled test assets |
| Local app: Model explorer | No transaction; supplied runtime bytecode only | Seven hash-checked fitted estimators | Fresh inference for contract-label comparison |
| Local app: Sepolia wallet | Read-only analysis RPC when configured; MetaMask signs and submits after Continue | Python hybrid when available; portable browser logistic otherwise | Wallet adapter implementation; actual testnet completion must be rehearsed by the team |
| Private hosted interface | Static pages, measured outputs, wallet-RPC preview | Portable browser logistic only | Review interface and result sharing; Python/API/local lab require laptop deployment |

The backend is a single FastAPI process serving its own frontend. No separate Node server, database or cloud service is needed for the local lab. Demo state lives in memory and resets on restart. Local snapshot operations are serialized by a lock. Do not use multiple Uvicorn workers for this in-memory demo service.

## Module responsibilities

- **Decoder:** validates selected ERC20/ERC721/ERC1155 layouts, bounded bytes-array multicalls and exact known demo ABIs. Recognizes compiled fixture runtimes while masking compiler-declared immutable locations. Arbitrary selector matches remain candidates, not proof of behavior.
- **Permissions:** reports spender/operator, old/new allowance, MAX_UINT exposure, and current balance cap. Uses integer token units. Unknown state remains unknown. Specific NFT approval is distinct from ERC20 allowance.
- **Local simulation:** captures monitored token balances, allowances, NFT ownership/operator state, native balances and receipt. Executes then rolls back. The state-sensitive probe changes the known fixture controller setting and reruns the exact request; it does not discover arbitrary evasive contracts.
- **RPC simulation:** pins a block, uses eth_call, optional callTracer and prestateTracer state differences, and selected post-state queries through state overrides. Cleared/deleted storage is handled. Provider support varies; complete effects are never claimed. Mainnet is read-only; the wallet sending UI is Sepolia-only.
- **Static analysis:** removes recognized Solidity metadata, skips PUSH operands, reports state/branch/call opcodes and DELEGATECALL. Co-occurrence is coarse triage, not request-reachable data-flow analysis.
- **Historical context:** filters validated, source-linked label records by known_at cutoff and target. An empty file yields unavailable evidence. Snapshot nonce/balance fields are not transaction-count or graph history. No GNN is used.
- **Contract ML:** extracts 258 opcode/length features. Logistic regression supplies the default supporting signal; the comparison API exposes seven models. Training and validation are offline. No learning occurs when a user clicks Analyze. Unsupported, delegated and out-of-distribution-length code yields abstention.
- **Fusion:** deterministic warning/unknown/no-observed-warning categories. Model alerts can add review reasons; a low model score cannot suppress observed exposure or unexpected effects. The corpus score is not a calibrated probability of transaction theft.
- **Explanation:** deterministic templates quote the structured evidence. No LLM is required or used to classify requests.

## Review and signing boundary

Local reviews have a one-use opaque token, exact captured request, block hash and 60-second expiry. Rejection consumes the review. Execution consumes and validates it before committing only to the isolated test chain. Reset invalidates pending reviews.

The MetaMask flow requires explicit connect, Sepolia, a stable account/request, acknowledgement and a fresh preview before eth_sendTransaction. Input, chain or account changes invalidate review. Keys stay in the wallet. Pending approvals cannot be undone by rejecting a new request. Blockchain state may change after preview or while MetaMask is open; reanalysis does not guarantee execution equivalence.

The API accepts no caller-selected RPC URL, seed phrase, private key or model file. The RPC endpoint is configured server-side, with read-only method allowlisting and response/time budgets. Cross-origin POSTs are refused. The native launcher binds to 127.0.0.1. This is a single-user local application; remote multi-user deployment requires a separate authentication, resource isolation and rate-limiting design.

## File map

`preshield/` is the analysis package; `backend/` provides HTTP/local-lab lifecycle; `dist/` contains the authored frontend; `contracts/` contains test Solidity; `experiments/` contains dataset preparation and evaluation; `artifacts/` contains fitted models and actual outputs; `data/` contains the frozen corpus and provenance manifests. See feature-coverage.md for supported and unsupported surfaces.
