import pdfplumber
from typing import BinaryIO
import io

class PDFExtractor:
    """Service for extracting text from PDF files"""

    @staticmethod
    def extract_text(file_content: bytes) -> str:
        """
        Extract text from a PDF file

        Args:
            file_content: Binary content of the PDF file

        Returns:
            Extracted text as a string
        """
        text_content = []

        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)

        return "\n\n".join(text_content)

    @staticmethod
    def validate_pdf(file_content: bytes) -> bool:
        """
        Validate that the file is a proper PDF

        Args:
            file_content: Binary content of the file

        Returns:
            True if valid PDF, False otherwise
        """
        try:
            with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                return len(pdf.pages) > 0
        except Exception:
            return False
