# Measured controlled results

Run timestamp (Unix): 1789502037.4144113. Protocol SHA-256: `22d4f80c0b053e548f2b53e546d789e998563d8ae70f8865f2f08b622dd5220a`.

Executed 10 authored local scenarios across 110 configuration evaluations. All 9 declared functional checks passed. These are engineering checks, not independently sampled attacks.

| Configuration | Warnings | Unknown | No observed warning |
|---|---:|---:|---:|
| hybrid | 4 | 5 | 1 |
| rules | 2 | 8 | 0 |
| simulation | 2 | 7 | 1 |
| static | 0 | 10 | 0 |
| historical | 0 | 10 | 0 |
| ml | 0 | 10 | 0 |
| minus_permissions | 2 | 7 | 1 |
| minus_simulation | 2 | 8 | 0 |
| minus_static | 4 | 5 | 1 |
| minus_historical | 4 | 5 | 1 |
| minus_ml | 4 | 5 | 1 |

Warnings combine exposure, intent mismatch and reliability signals. A warning is not a malicious classification. Static/historical single-source configurations are not strong published-system reproductions. An empty historical ablation is uninformative.

| Module | Mean ms | Median ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|
| context | 10.014 | 8.319 | 14.788 | 32.743 |
| semantics | 0.041 | 0.021 | 0.190 | 0.243 |
| permissions | 0.010 | 0.002 | 0.011 | 0.131 |
| simulation | 229.720 | 219.609 | 278.246 | 303.648 |
| static | 0.466 | 0.399 | 0.728 | 0.830 |
| historical | 0.001 | 0.001 | 0.002 | 0.002 |
| ml | 0.543 | 0.456 | 1.002 | 1.289 |
| fusion | 0.008 | 0.005 | 0.009 | 0.051 |
| total | 240.814 | 232.030 | 313.933 | 316.133 |

Single fixture, warm sequential local EVM. No network/provider latency. p99 unstable at n=20.

Only 20 repeated warm runs underpin these percentiles. They do not validate public-wallet latency. Context is included in total. No significance test or maliciousness confidence interval is justified by these authored cases.

## Error analysis

Ordinary token storage/branch use yields static candidates and broad UNKNOWN decisions, illustrating poor specificity. Known local vault/batch ABIs are now matched against compiler runtime artifacts, including immutable locations. Arbitrary unknown ABIs still prevent full interpretation. The fixture probe knows the setter. Unmonitored assets can hide effects. The initial native fixture incorrectly specified empty intent; its correction is documented in protocol-amendments.md. No real-world TP/TN/FP/FN labels can be assigned from these exposure categories.

## Missing research results

Independent request-level precision, recall, F1, PR-AUC, confusion matrices, attack-family recall, adjudicated false positives/negatives, family/temporal holdouts, populated historical ablation, fair published baselines and public-RPC latency remain pending. No values were inserted for these measurements.
