# Implementation corrections

After initial controlled runs, context latency was exposed as its own measured field and native EOA effect coverage was distinguished from incomplete contract effects. No hypothesis or real-world test split changed.

A controlled native-transfer fixture incorrectly declared an empty permitted-effect map despite intentionally sending test ETH. Corrected the fixture's declared intent to allow exactly the requested value. The earlier warning was consistent with the incorrect empty intent, not a detector discovery. All configuration runs and generated summaries were regenerated from the corrected fixture. This is disclosed as a test-fixture correction after inspection, not presented as a preregistered performance improvement.


## 0.2 application extension, 2026-09-15

The user requested seven fitted models and complete local interaction. ML training follows ml-protocol-v2.md, which explicitly records the post-v1 exploratory expansion. Controlled modes now add ML-only and minus-ML (11 total). The previous unknown demo-batch check is replaced by a compiler-runtime-matched ABI check, and a trained-model-attachment engineering check is added (9 checks total). These are release conformance checks, not newly independent security hypotheses or attacks. The 10 fixture cases are unchanged.
