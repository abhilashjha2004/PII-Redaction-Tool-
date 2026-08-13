# PII Redaction Tool

A production-grade Python utility designed to detect personally identifiable information (PII) within Microsoft Word `.docx` documents, replace them with realistic, consistent fake alternatives, and output a redacted `.docx` document. The tool preserves the document's original structure (headings, tables, paragraphs) and formatting.

It also includes a comprehensive evaluation system to calculate Precision, Recall, and Accuracy (Jaccard Index) against a manually labeled ground truth CSV dataset.

---

## Supported PII Types

The tool supports detection and replacement of the following 9 PII categories:

1. **Full Names (`PERSON`):** Identifies human names, focusing on multi-part titles and context-aware headers.
2. **Email Addresses (`EMAIL`):** Detects standard email syntaxes.
3. **Phone Numbers (`PHONE`):** Support for both Indian and international mobile and landline numbers.
4. **Company Names (`COMPANY`):** Recognizes organizations by suffixes (Ltd, Pvt Ltd, Inc) and labels (Issuer, Banker, etc.).
5. **Physical/Mailing Addresses (`ADDRESS`):** Captures multi-line physical addresses, with specific optimizations for Indian addresses (Marg, Nagar, PIN code).
6. **Social Security Numbers (`SSN`):** Matches US SSN format (`###-##-####`).
7. **Credit Card Numbers (`CREDIT_CARD`):** Identifies 13-19 digit card patterns and validates them via Luhn checksum.
8. **Dates of Birth (`DOB`):** Distinguishes personal birth dates from generic business dates using contextual keywords (DOB, born, birth).
9. **IP Addresses (`IP_ADDRESS`):** Detects IPv4 addresses and validates octet boundaries.

---

## Technical Approach

The tool employs a **hybrid detection and validation pipeline**:

```
INPUT DOCX
   │
   ├──> Traverses Paragraphs & Tables
   ├──> Extracts clean text blocks
   │
   ├──> Hybrid PII Detection
   │       ├──> A. Regex (EMAIL, PHONE, SSN, CREDIT_CARD, IP, DOB candidates)
   │       └──> B. spaCy NER + Rule-based fallback (PERSON, COMPANY, ADDRESS)
   │
   ├──> Validators (Luhn checksum, IP octet boundary, DOB proximity context)
   │
   ├──> Overlap Resolver (Priority-sorted interval scheduler)
   │
   ├──> Faker Replacement Engine (Consistent mapping & relationship links)
   │
   ├──> Run-Level DOCX Replacer (Formatting preservation)
   │
   └──> Saves Predictions CSV
```

### 1. Hybrid Detection
*   **Regex-based detection** for structured entities (emails, card numbers, SSNs, IPs, raw date shapes).
*   **NLP/NER (spaCy `en_core_web_sm`)** combined with contextual rules to find names and organization entities.
*   **Address parser** that triggers on Indian PIN code structures and scans backwards for street and wing keywords.

### 2. Strict False Positive Controls
*   **Luhn Check:** Prevents ordinary long numbers from being flagged as credit cards.
*   **Date-of-Birth Context Check:** Ensures only dates containing birth-related keywords (e.g. "born", "DOB", "birth date") in their immediate context are redacted. Other dates (e.g. "October 10, 2026") are preserved.
*   **Phone Pre-filters:** Discards strings with commas (financial numbers) or those preceded by currency markers (e.g. "Rs.", "shares").
*   **Blacklists:** Excludes generic terms (e.g., "the Board", "the Company", "SEBI", "BRLM") from names and organization detections.

### 3. Consistent Replacements
*   **Faker Library:** Used to generate realistic dummy alternatives (e.g. replacing a real name with "John Doe" rather than `[REDACTED]`).
*   **Consistent Mapping:** Keeps a memory cache of all replacements. If a name appears 10 times in a document, it will always be replaced by the exact same fake name.
*   **Relationship Linker:** Links related PII. For example, if "Rashi Patil" is mapped to "John Doe", a detected email like `rashi.patil@gmail.com` is automatically mapped to `john.doe@gmail.com`.

### 4. Word Formatting Preservation
*   Instead of replacing paragraph text directly, which resets MS Word formatting styles (bold, colors, fonts), the tool maps character offsets of detected PII back to individual Word `Runs`.
*   If an entity spans across multiple runs, it merges them, replaces the text inside the first run, and empties subsequent runs, ensuring styles are preserved.

---

## Directory Structure

```
PII_Redaction_Tool/
├── main.py                     # CLI entrypoint
├── requirements.txt            # Package dependencies
├── README.md                   # Project documentation
├── .gitignore                  # Git exclusions
├── src/
│   ├── __init__.py
│   ├── document_processor.py   # Traverses DOCX paragraphs & tables
│   ├── pii_detector.py         # Matches regex and spaCy NER entities
│   ├── replacement_generator.py# Seeded Faker mapper
│   ├── redactor.py             # Redaction orchestrator
│   ├── validators.py           # Luhn, IP, and DOB context checkers
│   └── evaluator.py            # Evaluation and report writer
├── input/
│   └── Red Herring Prospectus.docx
├── output/
│   └── redacted_output.docx
├── evaluation/
│   ├── ground_truth_template.csv
│   ├── predictions_template.csv
│   ├── README.md               # Schema instructions
│   └── evaluation_report.md    # Generated metrics report
└── tests/
    ├── test_validators.py      # Tests validators
    ├── test_pii_detector.py    # Tests entity extraction
    └── test_replacements.py    # Tests consistent replacements
```

---

## Installation

1.  **Clone / Copy** the project to your directory.
2.  **Create a Virtual Environment:**
    ```bash
    python -m venv .venv
    ```
3.  **Activate Virtual Environment:**
    *   **Windows (PowerShell):**
        ```powershell
        .venv\Scripts\Activate.ps1
        ```
    *   **Windows (CMD):**
        ```cmd
        .venv\Scripts\activate.bat
        ```
    *   **macOS/Linux:**
        ```bash
        source .venv/bin/activate
        ```
4.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
5.  **Download spaCy Model:**
    ```bash
    python -m spacy download en_core_web_sm
    ```

---

## Usage

### 1. Execute Redaction
Run the script to redact a Word document. **Note: The original source document is strictly preserved and never modified.** The tool always outputs a separate redacted document.
```bash
python main.py --input "input/Red Herring Prospectus.docx" --output "output/redacted_output.docx" --seed 42
```
*   `--input`: Path to the input document (default: `input/Red Herring Prospectus.docx`).
*   `--output`: Path to write the redacted output (default: `output/redacted_output.docx`).
*   `--seed`: Numeric seed (e.g. `42`) to make Faker replacements reproducible.
*   `--predictions-csv`: Path to save prediction offsets (default: `evaluation/predictions.csv`).

### 2. Scope-Based Evaluation Workflow
Because the Red Herring Prospectus is very large, comparing predictions against a partially annotated ground truth would result in a massive false positive count. We restrict evaluation to a representative sample scope where all PII is manually annotated.

1. **Configure Evaluation Scope:** Define the paragraph indices of interest in `evaluation/sample_scope.json`.
2. **Generate Annotation Materials:** Run the helper script to extract the original text from these paragraphs to `evaluation/sample_text_for_annotation.txt` and generate `evaluation/ground_truth_template.csv`:
   ```bash
   python -m src.annotation_helper
   ```
3. **Annotate PII:** Open `evaluation/sample_text_for_annotation.txt`, identify all PII occurrences, count character offsets, and record them in `evaluation/ground_truth.csv`.
4. **Execute Evaluation:** Run the CLI passing the ground-truth CSV and the scope JSON file:
   ```bash
   python main.py --evaluate --ground-truth evaluation/ground_truth.csv --scope evaluation/sample_scope.json
   ```
   Both the predictions and the ground truth will be filtered to the exact same scope defined in `sample_scope.json` before metrics are calculated.

---

## Evaluation Metrics Definition

*   **True Positives (TP):** Predicted PII entity overlaps in character span with a ground truth entity and has the exact same type.
*   **False Positives (FP):** Predicted entity has no overlapping ground truth entity in the scope, or overlaps but has the wrong type.
*   **False Negatives (FN):** Ground truth entity in the scope was completely missed, or has a mismatched type in predictions.
*   **Precision:** $TP / (TP + FP)$ - Proportion of predicted entities that are correct.
*   **Recall:** $TP / (TP + FN)$ - Proportion of ground truth entities correctly predicted.
*   **Accuracy (Jaccard Index):** $TP / (TP + FP + FN)$ - Represents the proportion of correctly classified entities out of all unique entities involved in either the ground truth or predictions. This instance-level metric is used because token-level 'True Negatives' are undefined in entity extraction tasks.

Where metrics are undefined (e.g. division by zero when there are no instances), they are reported as `N/A`.


---

## Tradeoffs and Limitations

1.  **Run-Level Styles:** If a single PII name starts in regular font and ends in bold, merging them will apply the first run's formatting to the whole replacement name.
2.  **Addresses Span Boundaries:** Because physical addresses do not follow rigid syntaxes (other than ending in PIN codes), boundaries of multi-line addresses might slightly omit leading room numbers or capture a preceding company name.
3.  **spaCy NER Limitations:** Small language models (`en_core_web_sm`) can sometimes misclassify unknown Indian names or companies as general nouns if they do not match standard patterns. Rule-based regexes (like suffix and prefix matches) are added to mitigate this.
