# PII Redaction Tool - Evaluation System

This directory contains resources for evaluating the PII Redaction Tool's performance.

## Files

- `ground_truth_template.csv`: Template file for writing human-annotated ground-truth PII occurrences.
- `predictions_template.csv`: Template showing the columns output by the tool.
- `README.md`: This instruction file.

## Ground Truth Schema

To perform an evaluation, you must create a CSV file (e.g. `evaluation/ground_truth.csv`) with the following columns:

| Column Name | Description | Example |
| --- | --- | --- |
| `document_id` | Unique string identifying the doc | `doc_1` |
| `location_type` | Type of section: `paragraph` or `table_cell` | `paragraph` |
| `location_index` | Index of the paragraph (0-based) or table cell (`table_T_row_R_col_C_para_P`) | `0` or `table_0_row_1_col_2_para_0` |
| `text` | The exact original text of the PII | `Rajesh Kumar` |
| `pii_type` | One of: `PERSON`, `EMAIL`, `PHONE`, `COMPANY`, `ADDRESS`, `SSN`, `CREDIT_CARD`, `DOB`, `IP_ADDRESS` | `PERSON` |
| `start_offset` | 0-based character start index of the PII inside that location text | `16` |
| `end_offset` | 0-based character end index (exclusive) of the PII | `28` |

## Evaluation Methodology

The evaluator loads your `ground_truth.csv` and the generated `predictions.csv` and matches them by grouping items at each `(document_id, location_type, location_index)`.

### Matching Rules
1. **True Positive (TP):** A predicted PII entity overlaps in character span with a ground truth entity and has the exact same type.
2. **False Positive (FP):**
   - A predicted entity that has no overlapping ground truth entity.
   - A predicted entity that overlaps but has a mismatching PII type (counts as FP for predicted type).
3. **False Negative (FN):**
   - A ground truth entity that is completely missed by the predictions.
   - A ground truth entity that overlaps but has a mismatching type (counts as FN for ground truth type).

### Metrics
- **Precision:** $TP / (TP + FP)$
- **Recall:** $TP / (TP + FN)$
- **Accuracy (Entity Jaccard Index):** $TP / (TP + FP + FN)$

## Scope-Based Evaluation Workflow

Because the Red Herring Prospectus is very large, evaluating predictions against a partially annotated ground truth would result in a massive false positive count. We restrict evaluation to a representative sample scope:

1. **Configure Scope:** Define the paragraph indices of interest in `evaluation/sample_scope.json`.
2. **Generate Annotation Files:** Run the helper script to extract the text of these paragraphs to `evaluation/sample_text_for_annotation.txt` and generate the template CSV:
   ```bash
   python -m src.annotation_helper
   ```
3. **Annotate PII:** Open `evaluation/sample_text_for_annotation.txt`, count offsets of all PII inside the text, and write them into `evaluation/ground_truth.csv`.
4. **Run Evaluation:** Run the CLI passing the ground truth and the scope configuration:
   ```bash
   python main.py --evaluate --ground-truth evaluation/ground_truth.csv --scope evaluation/sample_scope.json
   ```
   Both the predictions and the ground truth will be filtered to the exact same scope defined in `sample_scope.json` before metrics are calculated.

