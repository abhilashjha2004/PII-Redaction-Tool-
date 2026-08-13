import argparse
import sys
import os
import pandas as pd
from src.redactor import Redactor
from src.evaluator import run_evaluation

def main():
    parser = argparse.ArgumentParser(
        description="PII Redaction Tool - Detect and redact sensitive entities in DOCX files."
    )
    parser.add_argument(
        "--input",
        default="input/Red Herring Prospectus.docx",
        help="Path to the input DOCX document (default: input/Red Herring Prospectus.docx)"
    )
    parser.add_argument(
        "--output",
        default="output/redacted_output.docx",
        help="Path to save the redacted output DOCX document (default: output/redacted_output.docx)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for Faker replacements reproducibility"
    )
    parser.add_argument(
        "--ground-truth",
        default=None,
        help="Path to the manually labeled ground truth CSV file for evaluation"
    )
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Run evaluation against the ground truth CSV"
    )
    parser.add_argument(
        "--predictions-csv",
        default="evaluation/predictions.csv",
        help="Path to save predicted PII locations CSV (default: evaluation/predictions.csv)"
    )
    parser.add_argument(
        "--scope",
        default="evaluation/sample_scope.json",
        help="Path to the evaluation scope JSON file (default: evaluation/sample_scope.json)"
    )
    parser.add_argument(
        "--spacy-model",
        default="en_core_web_sm",
        help="spaCy model name to use (default: en_core_web_sm)"
    )

    args = parser.parse_args()

    # Verify input file extension for DOCX
    if not args.input.lower().endswith(".docx"):
        print(f"Error: Input file must be a Microsoft Word .docx file. Got: {args.input}", file=sys.stderr)
        sys.exit(1)

    print("=" * 60)
    print("                 PII Redaction Tool Pipeline")
    print("=" * 60)

    predictions = None

    # Step 1: Redaction Process
    if os.path.exists(args.input):
        print(f"[*] Processing document: {args.input}")
        print(f"[*] Target output path:  {args.output}")
        if args.seed is not None:
            print(f"[*] Using Faker seed:    {args.seed}")
            
        try:
            redactor = Redactor(seed=args.seed, spacy_model=args.spacy_model)
            predictions = redactor.redact(args.input, args.output, args.predictions_csv)
            print("[+] Document redacted successfully!")
            print(f"[+] Output saved to:      {args.output}")
            print(f"[+] Predictions saved to: {args.predictions_csv}")
        except OSError as e:
            print(f"Error initializing detector: {e}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"An error occurred during redaction: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            sys.exit(1)
    else:
        # If input file is missing but we're only running evaluation, warn but proceed if possible
        if not args.evaluate:
            print(f"Error: Input file does not exist at {args.input}", file=sys.stderr)
            sys.exit(1)
        else:
            print(f"[!] Input document not found at {args.input}. Skipping redaction phase, running evaluation only.")

    # Step 2: Evaluation Process
    if args.evaluate:
        if not args.ground_truth:
            print("Error: --ground-truth CSV path must be provided when --evaluate is set.", file=sys.stderr)
            sys.exit(1)
        if not os.path.exists(args.ground_truth):
            print(f"Error: Ground truth file not found at {args.ground_truth}", file=sys.stderr)
            sys.exit(1)
        if not os.path.exists(args.predictions_csv):
            print(f"Error: Predictions file not found at {args.predictions_csv}. Run redaction first or supply predictions.", file=sys.stderr)
            sys.exit(1)

        print(f"\n[*] Evaluating predictions against: {args.ground_truth}")
        report_path = "evaluation/evaluation_report.md"
        
        try:
            metrics = run_evaluation(args.ground_truth, args.predictions_csv, args.scope, report_path)
            print("[+] Evaluation complete!")
            print(f"[+] Detailed report saved to: {report_path}\n")

            # Print summary table in terminal
            print("-" * 75)
            print(f"{'PII Type':<15} | {'TP':<4} | {'FP':<4} | {'FN':<4} | {'Precision':<10} | {'Recall':<10} | {'Accuracy':<10}")
            print("-" * 75)
            
            def fmt(val):
                if pd.isna(val):
                    return "N/A"
                return f"{val * 100:.1f}%"
                
            pii_order = ["PERSON", "EMAIL", "PHONE", "COMPANY", "ADDRESS", "SSN", "CREDIT_CARD", "DOB", "IP_ADDRESS"]
            for t in pii_order:
                m = metrics[t]
                print(f"{t:<15} | {m['TP']:<4} | {m['FP']:<4} | {m['FN']:<4} | {fmt(m['Precision']):<10} | {fmt(m['Recall']):<10} | {fmt(m['Accuracy']):<10}")
            
            o = metrics["OVERALL"]
            print("-" * 75)
            print(f"{'OVERALL':<15} | {o['TP']:<4} | {o['FP']:<4} | {o['FN']:<4} | {fmt(o['Precision']):<10} | {fmt(o['Recall']):<10} | {fmt(o['Accuracy']):<10}")
            print("-" * 75)
            
        except Exception as e:
            print(f"An error occurred during evaluation: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == "__main__":
    main()
