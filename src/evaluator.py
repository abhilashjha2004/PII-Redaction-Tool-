import os
import pandas as pd
import numpy as np
from typing import Dict, Any

import json

def run_evaluation(ground_truth_path: str, predictions_path: str, scope_path: str = None, report_output_path: str = None) -> Dict[str, Any]:
    """
    Evaluates predictions against the ground truth dataset, optionally filtered by an evaluation scope file.
    Calculates TP, FP, FN, Precision, Recall, and Accuracy per PII type and overall.
    Generates a Markdown evaluation report if report_output_path is provided.
    """
    if not os.path.exists(ground_truth_path):
        raise FileNotFoundError(f"Ground truth file not found at {ground_truth_path}")
    if not os.path.exists(predictions_path):
        raise FileNotFoundError(f"Predictions file not found at {predictions_path}")

    # Read the data
    gt_df = pd.read_csv(ground_truth_path)
    pr_df = pd.read_csv(predictions_path)

    # Filter by scope if provided
    if scope_path and os.path.exists(scope_path):
        with open(scope_path, "r") as f:
            scope = json.load(f)
        paragraph_indices = set(str(idx) for idx in scope.get("paragraph_indices", []))
        table_cell_indices = set(str(idx) for idx in scope.get("table_cell_indices", []))
        
        def in_scope(row):
            loc_type = str(row["location_type"])
            loc_idx = str(row["location_index"])
            if loc_type == "paragraph":
                return loc_idx in paragraph_indices
            elif loc_type == "table_cell":
                return any(loc_idx.startswith(cell_idx) for cell_idx in table_cell_indices) or loc_idx in table_cell_indices
            return False
            
        gt_df = gt_df[gt_df.apply(in_scope, axis=1)]
        pr_df = pr_df[pr_df.apply(in_scope, axis=1)]
        print(f"[*] Scope filtering applied using: {scope_path}")
        print(f"[*] Filtered Ground Truth count: {len(gt_df)}")
        print(f"[*] Filtered Predictions count:  {len(pr_df)}")


    # Clean data (ensure columns exist and fill NaNs)
    for col in ["document_id", "location_type", "location_index", "start_offset", "end_offset"]:
        if col not in gt_df.columns:
            raise ValueError(f"Ground truth CSV is missing required column: {col}")
        if col not in pr_df.columns:
            raise ValueError(f"Predictions CSV is missing required column: {col}")

    if "pii_type" not in gt_df.columns:
        raise ValueError("Ground truth CSV is missing column: pii_type")
    if "predicted_type" not in pr_df.columns:
        raise ValueError("Predictions CSV is missing column: predicted_type")

    # Group by location
    gt_groups = {}
    for _, row in gt_df.iterrows():
        key = (str(row["document_id"]), str(row["location_type"]), str(row["location_index"]))
        gt_groups.setdefault(key, []).append({
            "start_offset": int(row["start_offset"]),
            "end_offset": int(row["end_offset"]),
            "pii_type": str(row["pii_type"]).upper(),
            "text": str(row.get("text", ""))
        })

    pr_groups = {}
    for _, row in pr_df.iterrows():
        key = (str(row["document_id"]), str(row["location_type"]), str(row["location_index"]))
        pr_groups.setdefault(key, []).append({
            "start_offset": int(row["start_offset"]),
            "end_offset": int(row["end_offset"]),
            "predicted_type": str(row["predicted_type"]).upper(),
            "original_text": str(row.get("original_text", ""))
        })

    # PII Types to evaluate
    all_types = ["PERSON", "EMAIL", "PHONE", "COMPANY", "ADDRESS", "SSN", "CREDIT_CARD", "DOB", "IP_ADDRESS"]
    
    tps = {t: 0 for t in all_types}
    fps = {t: 0 for t in all_types}
    fns = {t: 0 for t in all_types}

    # Find union of all location keys
    all_keys = set(gt_groups.keys()).union(set(pr_groups.keys()))

    for key in all_keys:
        gts = gt_groups.get(key, [])
        prs = pr_groups.get(key, [])

        matched_gts = set()
        matched_prs = set()

        # 1. Match exact type and overlapping span (True Positives)
        for i, gt in enumerate(gts):
            for j, pr in enumerate(prs):
                if j in matched_prs:
                    continue
                # Overlap check: not (pr_end <= gt_start or pr_start >= gt_end)
                if not (pr["end_offset"] <= gt["start_offset"] or pr["start_offset"] >= gt["end_offset"]):
                    if gt["pii_type"] == pr["predicted_type"]:
                        if gt["pii_type"] in tps:
                            tps[gt["pii_type"]] += 1
                        matched_gts.add(i)
                        matched_prs.add(j)
                        break

        # 2. Match overlapping span with type mismatch (FP for predicted, FN for ground truth)
        for i, gt in enumerate(gts):
            if i in matched_gts:
                continue
            for j, pr in enumerate(prs):
                if j in matched_prs:
                    continue
                if not (pr["end_offset"] <= gt["start_offset"] or pr["start_offset"] >= gt["end_offset"]):
                    if pr["predicted_type"] in fps:
                        fps[pr["predicted_type"]] += 1
                    if gt["pii_type"] in fns:
                        fns[gt["pii_type"]] += 1
                    matched_gts.add(i)
                    matched_prs.add(j)
                    break

        # 3. Unmatched ground truth (False Negatives)
        for i, gt in enumerate(gts):
            if i not in matched_gts:
                if gt["pii_type"] in fns:
                    fns[gt["pii_type"]] += 1

        # 4. Unmatched predictions (False Positives)
        for j, pr in enumerate(prs):
            if j not in matched_prs:
                if pr["predicted_type"] in fps:
                    fps[pr["predicted_type"]] += 1

    # Compute metrics per type
    metrics = {}
    overall_tp = 0
    overall_fp = 0
    overall_fn = 0

    for t in all_types:
        tp = tps[t]
        fp = fps[t]
        fn = fns[t]

        overall_tp += tp
        overall_fp += fp
        overall_fn += fn

        precision = tp / (tp + fp) if (tp + fp) > 0 else np.nan
        recall = tp / (tp + fn) if (tp + fn) > 0 else np.nan
        accuracy = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else np.nan

        metrics[t] = {
            "TP": tp,
            "FP": fp,
            "FN": fn,
            "Precision": precision,
            "Recall": recall,
            "Accuracy": accuracy
        }

    # Compute overall metrics
    overall_precision = overall_tp / (overall_tp + overall_fp) if (overall_tp + overall_fp) > 0 else np.nan
    overall_recall = overall_tp / (overall_tp + overall_fn) if (overall_tp + overall_fn) > 0 else np.nan
    overall_accuracy = overall_tp / (overall_tp + overall_fp + overall_fn) if (overall_tp + overall_fp + overall_fn) > 0 else np.nan

    metrics["OVERALL"] = {
        "TP": overall_tp,
        "FP": overall_fp,
        "FN": overall_fn,
        "Precision": overall_precision,
        "Recall": overall_recall,
        "Accuracy": overall_accuracy
    }

    # Generate Markdown Report
    if report_output_path:
        # Ensure output folder exists
        report_dir = os.path.dirname(report_output_path)
        if report_dir and not os.path.exists(report_dir):
            os.makedirs(report_dir, exist_ok=True)
            
        _write_markdown_report(metrics, report_output_path)

    return metrics

def _write_markdown_report(metrics: Dict[str, Any], output_path: str):
    """
    Writes the metrics dictionary to a clean markdown table report.
    """
    def fmt(val):
        if pd.isna(val):
            return "N/A"
        return f"{val * 100:.2f}%"

    lines = []
    lines.append("# Evaluation Report - PII Redaction Tool\n")
    lines.append("## Overview\n")
    lines.append("This report evaluates the accuracy, precision, and recall of the predicted PII extractions against a manually annotated ground truth dataset. Both predictions and ground truth are filtered to the exact same representative scope defined in `sample_scope.json` to ensure valid comparison.\n")
    lines.append("### Metric Definitions")
    lines.append("- **True Positives (TP):** Entities correctly identified in location, overlapping character spans, and matching PII type.")
    lines.append("- **False Positives (FP):** Entities predicted that do not overlap with any ground truth entity in the scope, or overlap but have the wrong PII type.")
    lines.append("- **False Negatives (FN):** Ground truth entities in the scope that were completely missed or misclassified.")
    lines.append("- **Precision:** Proportion of predicted entities that are correct: $TP / (TP + FP)$.")
    lines.append("- **Recall:** Proportion of ground truth entities correctly predicted: $TP / (TP + FN)$.")
    lines.append("- **Entity-level Jaccard-style accuracy:** $TP / (TP + FP + FN)$ - Represents the proportion of correctly classified PII entities out of all unique PII entities found in either the ground truth or predictions. Ordinary classification accuracy is not used because token-level 'True Negatives' are undefined in entity extraction.")
    lines.append("\n*Note: Where metrics are undefined (e.g. division by zero when there are no ground-truth or predicted instances), they are reported as `N/A`.*\n")

    lines.append("## Results Table\n")
    lines.append("| PII Type | TP | FP | FN | Precision | Recall | Accuracy |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")

    # Sorted list of PII types for table consistency
    pii_order = ["PERSON", "EMAIL", "PHONE", "COMPANY", "ADDRESS", "SSN", "CREDIT_CARD", "DOB", "IP_ADDRESS"]
    for t in pii_order:
        m = metrics[t]
        lines.append(f"| {t} | {m['TP']} | {m['FP']} | {m['FN']} | {fmt(m['Precision'])} | {fmt(m['Recall'])} | {fmt(m['Accuracy'])} |")

    # Add OVERALL row
    o = metrics["OVERALL"]
    lines.append(f"| **OVERALL** | **{o['TP']}** | **{o['FP']}** | **{o['FN']}** | **{fmt(o['Precision'])}** | **{fmt(o['Recall'])}** | **{fmt(o['Accuracy'])}** |")

    with open(output_path, "w") as f:
        f.write("\n".join(lines))
