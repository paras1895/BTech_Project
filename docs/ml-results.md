# Trained model results

Generated from artifacts/metrics/ml.json. No metrics are manually entered.

Seven fitted models; one additional prior reference. This is contract-label classification, not transaction maliciousness.

| Model | Precision | Recall | F1 | Average precision | FPR |
|---|---:|---:|---:|---:|---:|
| logistic_regression | 0.9362 | 0.7338 | 0.8228 | 0.9284 | 0.0558 |
| decision_tree | 0.7483 | 0.1574 | 0.2600 | 0.8201 | 0.0591 |
| random_forest | 0.9210 | 0.8574 | 0.8880 | 0.9548 | 0.0821 |
| extra_trees | 0.9489 | 0.8471 | 0.8951 | 0.9651 | 0.0509 |
| hist_gradient_boosting | 0.9066 | 0.8853 | 0.8958 | 0.9641 | 0.1018 |
| gaussian_naive_bayes | 0.0000 | 0.0000 | 0.0000 | 0.5901 | 0.0000 |
| knn | 0.9502 | 0.8132 | 0.8764 | 0.9628 | 0.0476 |

Gaussian Naive Bayes produced no validation-qualifying alert threshold. Its no-alert precision is reported as zero by convention; ranking metrics still describe its scores.

The negative class is unflagged. Thresholds were selected using validation data. The seven-model extension was specified after the two initial models had been evaluated. It must not be described as a completely untouched confirmatory experiment.

- Unflagged controls are not independently proven benign.
- Structural grouping controls exact opcode shapes, not all near-clones or campaigns.
- No temporal validation or mainnet transaction replay study.
- Classifier output is uncalibrated and tied to the curated class prevalence.
- The UI deployment is a domain shift; controlled fixtures do not validate detector accuracy.
- Contract classification does not establish transaction maliciousness or hybrid superiority.
- Seven-model extension was specified after observing v1 LR/RF test results; this is exploratory, not an untouched preregistered comparison.
