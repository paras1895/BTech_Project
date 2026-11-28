# Your own MetaMask / Sepolia demonstration

Your team signs transactions in its own MetaMask. The application never handles wallet private keys or seed phrases. Use a separate test wallet with no valuable assets, and Sepolia test ETH. Test contracts enforce allowed development/test chains in their constructors.

1. Run the application locally. Open Sepolia wallet. Connect MetaMask, then Switch to Sepolia. Verify chain ID 11155111 and the displayed address.
2. Deploy the primary token and NFT. Each deployment opens MetaMask and consumes test ETH. Keep the confirmed addresses. The app stores only deployment addresses in your browser under the connected account. It can also accept your saved deployment addresses.
3. Enter a recipient address you control. Review the small ETH transfer, acknowledge the limitations and Continue to MetaMask. Sign in MetaMask. The application waits for a successful receipt.
4. Review a limited approval, then an unlimited approval. Explain that approval changes permission rather than immediately transferring tokens. Reject the unlimited request to demonstrate prevention before wallet authorization.
5. Review NFT collection permission. Explain its collection-specific scope and reject it.

## Extra-transfer / batch demonstration

Deploy a second token and the demo vault. The vault constructor uses the two saved token addresses and the deployment account becomes its controller. The UI encodes these constructor parameters for you.

Review the two allowance actions (100 primary DEMO and 50 secondary DEMO) and sign them if you want to enable the controlled vault. Review Enable extra transfer and sign it. The next deposit is designed to take 10 primary and 50 secondary DEMO. This is an intentionally harmful effect in your isolated test setup, not an attack on another user.

For measured remote state deltas, configure a tracing-capable Sepolia RPC in .env, then restart:

```
PRESHIELD_RPC_URL=https://YOUR_SEPOLIA_RPC_ENDPOINT
PRESHIELD_TOKEN_REGISTRY={}
```

Known demo token runtimes are recognized from our compiler artifacts. Known vault runtime is matched with explicit immutable-byte locations, then its primary/secondary token runtimes are verified and monitored. Arbitrary ERC-20s require an operator-reviewed registry; a selector or token symbol alone is not proof of ERC-20 semantics.

The provider must support debug_traceCall with callTracer/prestateTracer and eth_call state overrides for the additional state-diff path. Missing methods yield explicitly incomplete evidence. This path has deterministic adapter tests, but a live public provider and actual MetaMask signing remain a team-run acceptance test. Do not claim completed Sepolia deployment merely from local tests.

Use the live local demo to reliably show the extra-transfer and setter-transition witness without provider dependencies. There is no general state-evasion search in the remote adapter.

## Record your acceptance evidence

For each signed test action retain: chain ID, wallet address, contract address, pre-signing evidence JSON, transaction hash, receipt status and block. Label screenshots as local PyEVM or Sepolia. The app invalidates reviews after account/network/input changes and rechecks relevant evidence before sending. Even rechecking cannot guarantee the eventual inclusion state.
