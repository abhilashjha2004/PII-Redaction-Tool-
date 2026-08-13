import os
import pandas as pd
from docx import Document

def main():
    doc_path = "input/Red Herring Prospectus.docx"
    output_csv_path = "evaluation/ground_truth.csv"
    
    if not os.path.exists(doc_path):
        print(f"Error: Original source document not found at {doc_path}")
        return
        
    doc = Document(doc_path)
    
    # We define the exact PII occurrences per paragraph index.
    # Format: (paragraph_index, pii_text, pii_type)
    pii_annotations = [
        # Paragraph 26
        (26, "11/3, 11/4 and 11/5, Village Birdewadi, Chakan Taluka - Khed, Pune – 410 501, Maharashtra, India", "ADDRESS"),
        
        # Paragraph 27
        (27, "201, Tower 2, Montreal Business Centre, Off Pallod Farms, Baner, Pune – 411 045, Maharashtra, India", "ADDRESS"),
        
        # Paragraph 28
        (28, "Sarthak Malvadkar", "PERSON"),
        (28, "+ 91 20 4505 3237", "PHONE"),
        
        # Paragraph 29
        (29, "cs.connect@kshinternational.com", "EMAIL"),
        
        # Paragraph 48
        (48, "KSH International Limited", "COMPANY"),
        (48, "11/3, 11/4 and 11/5, Village Birdewadi, Chakan Taluka - Khed, Pune – 410 501, Maharashtra, India", "ADDRESS"),
        (48, "201, Tower 2, Montreal Business Centre, Off Pallod Farms, Baner, Pune – 411 045, Maharashtra, India", "ADDRESS"),
        
        # Paragraph 166
        (166, "Kushal Subbayya Hegde", "PERSON"),
        (166, "Pushpa Kushal Hegde", "PERSON"),
        (166, "Rajesh Kushal Hegde", "PERSON"),
        (166, "Rohit Kushal Hegde", "PERSON"),
        (166, "Rakhi Girija Shetty", "PERSON"),
        (166, "Dhaulagiri Family Trust", "COMPANY"),
        (166, "Everest Family Trust", "COMPANY"),
        (166, "Makalu Family Trust", "COMPANY"),
        (166, "Broad Family Trust", "COMPANY"),
        (166, "Annapurna Family Trust", "COMPANY"),
        (166, "Kanchenjunga Family Trust", "COMPANY"),
        (166, "Waterloo Industrial Park VI Private Limited", "COMPANY"),
        
        # Paragraph 225
        (225, "Kushal Subbayya Hegde", "PERSON"),
        (225, "Rajesh Kushal Hegde", "PERSON"),
        (225, "Rohit Kushal Hegde", "PERSON"),
        (225, "Rakhi Girija Shetty", "PERSON"),
        
        # Paragraph 226
        (226, "Sandesh Bhagwat", "PERSON"),
        (226, "Amod Joshi", "PERSON"),
        (226, "Sarthak Malvadkar", "PERSON"),
        (226, "Ganesh Prasad", "PERSON")
    ]
    
    gt_rows = []
    
    for idx, text_substring, pii_type in pii_annotations:
        if idx >= len(doc.paragraphs):
            print(f"Warning: paragraph index {idx} out of range")
            continue
            
        para_text = doc.paragraphs[idx].text
        start_idx = para_text.find(text_substring)
        
        if start_idx == -1:
            print(f"Warning: Could not find substring '{text_substring}' in paragraph {idx}")
            continue
            
        end_idx = start_idx + len(text_substring)
        
        gt_rows.append({
            "document_id": "doc_1",
            "location_type": "paragraph",
            "location_index": idx,
            "text": text_substring,
            "pii_type": pii_type,
            "start_offset": start_idx,
            "end_offset": end_idx
        })
        
    df = pd.DataFrame(gt_rows)
    df.to_csv(output_csv_path, index=False)
    print(f"[+] Ground truth generated successfully with {len(df)} rows at: {output_csv_path}")

if __name__ == "__main__":
    main()
