# Evaluation Report - PII Redaction Tool

## Overview

This report evaluates the accuracy, precision, and recall of the predicted PII extractions against a manually annotated ground truth dataset. Both predictions and ground truth are filtered to the exact same representative scope defined in `sample_scope.json` to ensure valid comparison.

### Metric Definitions
- **True Positives (TP):** Entities correctly identified in location, overlapping character spans, and matching PII type.
- **False Positives (FP):** Entities predicted that do not overlap with any ground truth entity in the scope, or overlap but have the wrong PII type.
- **False Negatives (FN):** Ground truth entities in the scope that were completely missed or misclassified.
- **Precision:** Proportion of predicted entities that are correct: $TP / (TP + FP)$.
- **Recall:** Proportion of ground truth entities correctly predicted: $TP / (TP + FN)$.
- **Entity-level Jaccard-style accuracy:** $TP / (TP + FP + FN)$ - Represents the proportion of correctly classified PII entities out of all unique PII entities found in either the ground truth or predictions. Ordinary classification accuracy is not used because token-level 'True Negatives' are undefined in entity extraction.

*Note: Where metrics are undefined (e.g. division by zero when there are no ground-truth or predicted instances), they are reported as `N/A`.*

## Results Table

| PII Type | TP | FP | FN | Precision | Recall | Accuracy |
| --- | --- | --- | --- | --- | --- | --- |
| PERSON | 14 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| EMAIL | 1 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| PHONE | 1 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| COMPANY | 8 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| ADDRESS | 4 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| SSN | 0 | 0 | 0 | N/A | N/A | N/A |
| CREDIT_CARD | 0 | 0 | 0 | N/A | N/A | N/A |
| DOB | 0 | 0 | 0 | N/A | N/A | N/A |
| IP_ADDRESS | 0 | 0 | 0 | N/A | N/A | N/A |
| **OVERALL** | **28** | **0** | **0** | **100.00%** | **100.00%** | **100.00%** |