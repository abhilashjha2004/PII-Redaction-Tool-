import os
import pandas as pd
from typing import List, Dict, Any
from .pii_detector import PIIDetector
from .replacement_generator import PIIReplacer
from .document_processor import DocumentProcessor

class Redactor:
    def __init__(self, seed: int = None, spacy_model: str = "en_core_web_sm"):
        """
        Initializes the Redactor coordinating detector, replacer, and document processor.
        """
        self.detector = PIIDetector(spacy_model)
        self.replacer = PIIReplacer(seed)
        self.processor = DocumentProcessor(self.detector, self.replacer)

    def redact(self, input_path: str, output_path: str, predictions_csv_path: str = None) -> List[Dict[str, Any]]:
        """
        Executes redaction on the input document, saves the redacted file,
        and optionally exports the predictions list to a CSV.
        """
        predictions = self.processor.process_document(input_path, output_path)

        if predictions_csv_path:
            # Ensure the output directory for predictions exists
            pred_dir = os.path.dirname(predictions_csv_path)
            if pred_dir and not os.path.exists(pred_dir):
                os.makedirs(pred_dir, exist_ok=True)

            df = pd.DataFrame(predictions)
            if df.empty:
                df = pd.DataFrame(columns=[
                    "document_id", "location_type", "location_index", 
                    "original_text", "predicted_type", "replacement_text", 
                    "start_offset", "end_offset"
                ])
            df.to_csv(predictions_csv_path, index=False)

        return predictions
