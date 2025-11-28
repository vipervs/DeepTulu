import os
from pypdf import PdfReader

class PDFTool:
    def extract_text(self, file_path: str):
        """
        Extracts text from a PDF file.
        """
        if not os.path.exists(file_path):
            return f"Error: File not found at {file_path}"
            
        try:
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            return f"Error extracting PDF: {str(e)}"
