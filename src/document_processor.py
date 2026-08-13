import os
from docx import Document
from typing import List, Dict, Any, Tuple
from .pii_detector import PIIDetector
from .replacement_generator import PIIReplacer

class DocumentProcessor:
    def __init__(self, detector: PIIDetector, replacer: PIIReplacer):
        """
        Initializes the document processor with a detector and replacer.
        """
        self.detector = detector
        self.replacer = replacer

    def process_document(self, input_path: str, output_path: str, document_id: str = "doc_1") -> List[Dict[str, Any]]:
        """
        Processes a Word document: detects PII, replaces it, saves the new document,
        and returns a list of predicted PII entities for the evaluation report.
        """
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"Input document not found at {input_path}")
            
        doc = Document(input_path)
        predictions = []

        # 1. Process root paragraphs
        for p_idx, paragraph in enumerate(doc.paragraphs):
            text = paragraph.text
            if not text.strip():
                continue
                
            detections = self.detector.detect(text)
            if detections:
                # Apply redactions to this paragraph and record predictions
                self._redact_paragraph(paragraph, detections, "paragraph", str(p_idx), document_id, predictions)

        # 2. Process tables
        for t_idx, table in enumerate(doc.tables):
            for r_idx, row in enumerate(table.rows):
                for c_idx, cell in enumerate(row.cells):
                    # We must be careful because in python-docx, merged cells might represent the same cell
                    # but processing their paragraphs is safe.
                    location_idx = f"table_{t_idx}_row_{r_idx}_col_{c_idx}"
                    
                    for p_idx, paragraph in enumerate(cell.paragraphs):
                        text = paragraph.text
                        if not text.strip():
                            continue
                            
                        detections = self.detector.detect(text)
                        if detections:
                            # Use detailed cell paragraph location index
                            loc = f"{location_idx}_para_{p_idx}"
                            self._redact_paragraph(paragraph, detections, "table_cell", loc, document_id, predictions)

        # 3. Ensure the output directory exists
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        doc.save(output_path)
        return predictions

    def _redact_paragraph(
        self, 
        paragraph: Any, 
        detections: List[Dict[str, Any]], 
        location_type: str, 
        location_index: str,
        document_id: str,
        predictions_out: List[Dict[str, Any]]
    ):
        """
        Redacts a paragraph in place, preserving run-level formatting,
        and appends predictions to predictions_out.
        """
        # If there are no runs but there is text, add a run to edit
        if not paragraph.runs and paragraph.text:
            paragraph.add_run(paragraph.text)
            paragraph.text = ""

        # We must process detections in REVERSE order of start character offset.
        # This prevents modifying offsets of subsequent matches as text length changes.
        sorted_detections = sorted(detections, key=lambda x: x["start"], reverse=True)

        for det in sorted_detections:
            start_char = det["start"]
            end_char = det["end"]
            original_text = det["text"]
            pii_type = det["type"]

            # Generate the consistent replacement
            replacement_text = self.replacer.get_replacement(pii_type, original_text)

            # Record prediction
            predictions_out.append({
                "document_id": document_id,
                "location_type": location_type,
                "location_index": location_index,
                "original_text": original_text,
                "predicted_type": pii_type,
                "replacement_text": replacement_text,
                "start_offset": start_char,
                "end_offset": end_char
            })

            # Replace the text across runs
            self._replace_text_in_runs(paragraph, start_char, end_char, replacement_text)

    def _replace_text_in_runs(self, paragraph: Any, start_char: int, end_char: int, replacement_text: str):
        """
        Modifies paragraph runs to replace text within range [start_char, end_char]
        while preserving font styles and other formatting.
        """
        run_ranges = []
        current_idx = 0
        for r in paragraph.runs:
            text_len = len(r.text)
            run_ranges.append((current_idx, current_idx + text_len, r))
            current_idx += text_len

        # Find overlapping runs
        runs_to_modify = []
        for run_start, run_end, run in run_ranges:
            # Overlap condition
            if run_start < end_char and run_end > start_char:
                runs_to_modify.append((run_start, run_end, run))

        if not runs_to_modify:
            return

        # Identify first and last overlapping runs
        first_start, first_end, r_first = runs_to_modify[0]
        last_start, last_end, r_last = runs_to_modify[-1]

        # Case 1: All in a single run
        if r_first == r_last:
            offset_in_run = start_char - first_start
            match_len = end_char - start_char
            orig_text = r_first.text
            r_first.text = orig_text[:offset_in_run] + replacement_text + orig_text[offset_in_run + match_len:]
            
        # Case 2: Spans multiple runs
        else:
            # Modify first run: keep prefix and append replacement
            offset_in_first = start_char - first_start
            r_first.text = r_first.text[:offset_in_first] + replacement_text

            # Empty all middle runs
            for _, _, r_mid in runs_to_modify[1:-1]:
                r_mid.text = ""

            # Modify last run: keep suffix only
            offset_in_last = end_char - last_start
            r_last.text = r_last.text[offset_in_last:]
