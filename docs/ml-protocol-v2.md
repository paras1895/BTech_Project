# Seven-model extension — 2026-09-15

This is a user-requested extension after the v1 logistic-regression and random-forest test results were observed. It is an exploratory baseline expansion, not a fresh preregistered experiment or independent replication. The existing corpus, labels, features, seed, structural-group split, validation-only threshold rule and bootstrap procedure remain frozen. No new split or threshold is selected using test performance. Preserve the v1 outputs under artifacts/metrics/v1/.

Seven learned models plus a non-learning prior reference:

| Model | Fixed configuration | Purpose |
|---|---|---|
| Logistic regression | StandardScaler; C=1; max_iter=2000 | Auditable linear baseline; default application model |
| Decision tree | max_depth=10; min_samples_leaf=5; class_weight=balanced | Simple nonlinear baseline |
| Random forest | 200 trees; max_depth=16; min_samples_leaf=3; balanced_subsample | Bagged trees |
| Extra Trees | 200 trees; max_depth=16; min_samples_leaf=3; class_weight=balanced | Randomized split ensemble |
| Histogram gradient boosting | 150 iterations; learning_rate=0.1; max_leaf_nodes=15; l2_regularization=1; early_stopping=False | Sequential boosting without a hidden random validation split |
| Gaussian Naive Bayes | StandardScaler; var_smoothing=1e-8 | Conditional-independence baseline |
| K-nearest neighbors | StandardScaler; k=15; distance weights | Instance-based baseline |

All randomized estimators use seed 20260914. Model selection is not a contribution. Do not automatically switch the default security policy to the best observed test model. All seven are available for explicit comparison in the local application. Persist the fitted estimators, training-only transformations, threshold, feature schema, dataset hash and software versions. Load only project-generated local model artifacts, never user-supplied pickle files.

Report both the full classifier benchmark and application-policy coverage. The deployed policy abstains for empty/unsupported/delegated code, DELEGATECALL, and code outside training length bounds. These exclusions are not silently removed from security recall: count abstentions and report positive alert recall across all test samples. Test FPR is a measured result; the <=5% criterion is a validation target only.

Dataset assessment: CONDITIONAL GO for released contract-bytecode classification and engineering integration. NOT sufficient for claims of malicious transaction detection, unseen-campaign robustness, real-time phishing prevalence, or simulation-evasion detection. Preserve the original broader transaction-level RQ as not yet answered by this ML benchmark.
