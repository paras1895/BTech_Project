# Threat model

Protected decision: an Ethereum user deciding whether to authorize the exact displayed transaction through our controlled DApp before MetaMask receives it. The analyzer never holds wallet private keys or seed phrases. Local ephemeral EVM test accounts are isolated to a development chain and never represent user keys.

Attacker may deploy contracts, control their own contract state and frontend claims, request permissions, nest calls, and change reachable state between preview and inclusion. An attacker cannot be assumed to control arbitrary storage, user keys, every block variable or the trusted confirmation UI.

Trust: wallet, host browser, our independent confirmation UI and analysis service; configured RPC for returned state with its block hash; explicitly adjudicated timestamped historical records. An external malicious DApp outside this adapter is NOT intercepted. A misleading intent supplied by an attacker cannot be treated as trusted user intent. Different modules may share providers and assumptions and are not statistically independent.

In scope: permission exposure, unexpected observed effects, malicious interactions with time-valid supporting labels, ambiguous ABI, simulation failure, candidate state dependencies and controlled feasible divergence. Out of scope: OS malware, key theft, compromised hardware wallets, wallet zero-days, consensus and bridge-consensus attacks. EIP-712/Permit2/orders, ERC-4337 bundles and EIP-7702 authorization lists are explicitly unsupported in version 0.2; they must not silently pass as ordinary transactions.

Security boundaries: server RPC endpoint fixed by environment; no user supplied endpoint or raw signing API. Default backend binds loopback; hosted frontend holds no secrets. Live sending only from explicit Continue button after account, chain, request digest and analysis freshness checks. Default target network Sepolia, real-value mainnet broadcasting prohibited in demo. Any RPC error causes insufficient evidence, not safe. Recheck before signing reduces but cannot remove time-of-check/time-of-use races.
