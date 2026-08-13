import os
import json
import pandas as pd
from docx import Document

def generate_annotation_resources():
    doc_path = "input/Red Herring Prospectus.docx"
    scope_path = "evaluation/sample_scope.json"
    output_text_path = "evaluation/sample_text_for_annotation.txt"
    output_csv_path = "evaluation/ground_truth_template.csv"
    
    if not os.path.exists(doc_path):
        print(f"Error: Original source document not found at {doc_path}")
        return
        
    if not os.path.exists(scope_path):
        print(f"Error: Scope configuration not found at {scope_path}")
        return
        
    with open(scope_path, "r") as f:
        scope = json.load(f)
        
    paragraph_indices = scope.get("paragraph_indices", [])
    table_cell_indices = scope.get("table_cell_indices", [])
    
    doc = Document(doc_path)
    
    lines = []
    lines.append("=" * 80)
    lines.append("EVALUATION SAMPLE TEXT FOR ANNOTATION")
    lines.append("=" * 80)
    lines.append("Below is the exact text of the paragraphs selected in evaluation/sample_scope.json.")
    lines.append("Use this file to count character offsets (0-indexed) for all PII instances,")
    lines.append("then fill out evaluation/ground_truth.csv with the correct values.\n")
    
    template_rows = []
    
    # Process Paragraphs
    lines.append("--- PARAGRAPHS ---")
    for idx in paragraph_indices:
        if idx < len(doc.paragraphs):
            text = doc.paragraphs[idx].text
            lines.append(f"\n[Paragraph {idx}]")
            lines.append(text)
            
            # Put a reference example in the template for the user
            template_rows.append({
                "document_id": "doc_1",
                "location_type": "paragraph",
                "location_index": idx,
                "text": "ENTER_PII_TEXT_HERE",
                "pii_type": "ENTER_PII_TYPE_HERE",
                "start_offset": 0,
                "end_offset": 0
            })
            
    # Process Table Cells
    if table_cell_indices:
        lines.append("\n--- TABLE CELLS ---")
        for cell_key in table_cell_indices:
            parts = cell_key.split("_")
            try:
                t_idx = int(parts[1])
                r_idx = int(parts[3])
                c_idx = int(parts[5])
                p_idx = int(parts[7]) if len(parts) > 7 else 0
                
                if t_idx < len(doc.tables):
                    table = doc.tables[t_idx]
                    if r_idx < len(table.rows):
                        row = table.rows[r_idx]
                        if c_idx < len(row.cells):
                            cell = row.cells[c_idx]
                            if p_idx < len(cell.paragraphs):
                                text = cell.paragraphs[p_idx].text
                                lines.append(f"\n[Table Cell {cell_key}]")
                                lines.append(text)
                                
                                template_rows.append({
                                    "document_id": "doc_1",
                                    "location_type": "table_cell",
                                    "location_index": cell_key,
                                    "text": "ENTER_PII_TEXT_HERE",
                                    "pii_type": "ENTER_PII_TYPE_HERE",
                                    "start_offset": 0,
                                    "end_offset": 0
                                })
            except Exception as e:
                print(f"Warning: Could not parse cell key {cell_key}: {e}")
                
    # Save text
    with open(output_text_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
        
    # Save template CSV
    df = pd.DataFrame(template_rows)
    df.to_csv(output_csv_path, index=False)
    
    print(f"[+] Annotation text exported to:     {output_text_path}")
    print(f"[+] Ground truth template generated: {output_csv_path}")

if __name__ == "__main__":
    generate_annotation_resources()
