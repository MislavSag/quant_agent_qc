"""PDF text extraction utilities."""

import re
from pathlib import Path
from typing import Dict, Optional

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    from PyPDF2 import PdfReader
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False


class PDFReader:
    """Extract text from PDF files using multiple fallback methods."""

    def __init__(self):
        self.available_methods = []
        if PYMUPDF_AVAILABLE:
            self.available_methods.append("pymupdf")
        if PDFPLUMBER_AVAILABLE:
            self.available_methods.append("pdfplumber")
        if PYPDF2_AVAILABLE:
            self.available_methods.append("pypdf2")

        if not self.available_methods:
            raise RuntimeError(
                "No PDF libraries available. Install at least one of: "
                "PyMuPDF, pdfplumber, or PyPDF2"
            )

    def extract_text(self, pdf_path: str, method: Optional[str] = None) -> Dict[str, any]:
        """
        Extract text from PDF file.

        Args:
            pdf_path: Path to PDF file
            method: Specific method to use (pymupdf, pdfplumber, pypdf2) or None for auto

        Returns:
            Dictionary with text, metadata, and extraction info
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        if method:
            if method not in self.available_methods:
                raise ValueError(
                    f"Method {method} not available. "
                    f"Available: {self.available_methods}"
                )
            methods_to_try = [method]
        else:
            methods_to_try = self.available_methods

        last_error = None
        for method in methods_to_try:
            try:
                if method == "pymupdf":
                    return self._extract_with_pymupdf(pdf_path)
                elif method == "pdfplumber":
                    return self._extract_with_pdfplumber(pdf_path)
                elif method == "pypdf2":
                    return self._extract_with_pypdf2(pdf_path)
            except Exception as e:
                last_error = e
                continue

        raise RuntimeError(
            f"Failed to extract text from PDF with all methods. "
            f"Last error: {last_error}"
        )

    def _extract_with_pymupdf(self, pdf_path: Path) -> Dict:
        """Extract text using PyMuPDF (fastest and most reliable)."""
        doc = fitz.open(pdf_path)

        text_parts = []
        metadata = {
            "num_pages": len(doc),
            "title": doc.metadata.get("title", ""),
            "author": doc.metadata.get("author", ""),
        }

        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            if text.strip():
                text_parts.append(text)

        doc.close()

        full_text = "\n\n".join(text_parts)
        cleaned_text = self._clean_text(full_text)

        return {
            "text": cleaned_text,
            "raw_text": full_text,
            "metadata": metadata,
            "method": "pymupdf"
        }

    def _extract_with_pdfplumber(self, pdf_path: Path) -> Dict:
        """Extract text using pdfplumber."""
        with pdfplumber.open(pdf_path) as pdf:
            metadata = {
                "num_pages": len(pdf.pages),
                "title": pdf.metadata.get("Title", ""),
                "author": pdf.metadata.get("Author", ""),
            }

            text_parts = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)

        full_text = "\n\n".join(text_parts)
        cleaned_text = self._clean_text(full_text)

        return {
            "text": cleaned_text,
            "raw_text": full_text,
            "metadata": metadata,
            "method": "pdfplumber"
        }

    def _extract_with_pypdf2(self, pdf_path: Path) -> Dict:
        """Extract text using PyPDF2 (fallback option)."""
        reader = PdfReader(pdf_path)

        metadata = {
            "num_pages": len(reader.pages),
            "title": reader.metadata.get("/Title", "") if reader.metadata else "",
            "author": reader.metadata.get("/Author", "") if reader.metadata else "",
        }

        text_parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)

        full_text = "\n\n".join(text_parts)
        cleaned_text = self._clean_text(full_text)

        return {
            "text": cleaned_text,
            "raw_text": full_text,
            "metadata": metadata,
            "method": "pypdf2"
        }

    def _clean_text(self, text: str) -> str:
        """Clean extracted text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove page numbers (common patterns)
        text = re.sub(r'\n\d+\n', '\n', text)

        # Remove headers/footers (simple heuristic)
        lines = text.split('\n')
        cleaned_lines = [line.strip() for line in lines if len(line.strip()) > 20]

        return '\n'.join(cleaned_lines)

    def extract_sections(self, pdf_path: str) -> Dict[str, str]:
        """
        Attempt to extract structured sections from the paper.

        Returns dict with sections like: abstract, introduction, methodology, results, etc.
        """
        result = self.extract_text(pdf_path)
        text = result["text"]

        sections = {}

        # Common section headers in academic papers
        section_patterns = [
            (r'abstract', 'abstract'),
            (r'introduction', 'introduction'),
            (r'literature review', 'literature_review'),
            (r'methodology|method|data and methods', 'methodology'),
            (r'results|empirical results', 'results'),
            (r'discussion', 'discussion'),
            (r'conclusion', 'conclusion'),
            (r'references|bibliography', 'references'),
        ]

        # Try to split by sections
        text_lower = text.lower()

        for pattern, section_name in section_patterns:
            match = re.search(pattern, text_lower)
            if match:
                start_pos = match.start()

                # Find next section
                end_pos = len(text)
                for next_pattern, _ in section_patterns:
                    next_match = re.search(next_pattern, text_lower[start_pos + len(pattern):])
                    if next_match:
                        end_pos = min(end_pos, start_pos + len(pattern) + next_match.start())

                section_text = text[start_pos:end_pos].strip()
                sections[section_name] = section_text

        # If no sections found, use full text
        if not sections:
            sections["full_text"] = text

        return sections


def extract_paper_text(pdf_path: str) -> str:
    """
    Convenience function to extract text from a PDF paper.

    Args:
        pdf_path: Path to the PDF file

    Returns:
        Extracted text content
    """
    reader = PDFReader()
    result = reader.extract_text(pdf_path)
    return result["text"]


def extract_paper_metadata(pdf_path: str) -> Dict:
    """
    Extract metadata and structured content from a PDF paper.

    Args:
        pdf_path: Path to the PDF file

    Returns:
        Dictionary with text, metadata, and sections
    """
    reader = PDFReader()
    result = reader.extract_text(pdf_path)
    sections = reader.extract_sections(pdf_path)

    return {
        "text": result["text"],
        "metadata": result["metadata"],
        "sections": sections,
        "extraction_method": result["method"]
    }
