"""PDF analysis agent for extracting strategy information from research papers."""

import json
import logging
from typing import Dict, Any

from anthropic import Anthropic

from ..integrations.pdf_reader import extract_paper_metadata
from ..utils.prompts import PDF_ANALYSIS_PROMPT


logger = logging.getLogger(__name__)


class PDFAnalyzer:
    """Analyzes research papers and extracts strategy information."""

    def __init__(self, anthropic_client: Anthropic, model: str):
        self.client = anthropic_client
        self.model = model

    async def analyze_paper(self, paper_path: str) -> Dict[str, Any]:
        """
        Analyze a research paper and extract strategy information.

        Args:
            paper_path: Path to the PDF file

        Returns:
            Dictionary with paper analysis results
        """
        logger.info(f"Analyzing paper: {paper_path}")

        # Extract text from PDF
        try:
            paper_data = extract_paper_metadata(paper_path)
            paper_text = paper_data["text"]
            metadata = paper_data["metadata"]

            logger.info(f"Extracted {len(paper_text)} characters from PDF")
            logger.info(f"PDF has {metadata['num_pages']} pages")

        except Exception as e:
            logger.error(f"Failed to extract text from PDF: {e}")
            raise

        # Truncate if too long (Claude has limits)
        max_chars = 100000  # ~25k tokens
        if len(paper_text) > max_chars:
            logger.warning(f"Paper too long ({len(paper_text)} chars), truncating to {max_chars}")
            paper_text = paper_text[:max_chars]

        # Analyze with Claude
        try:
            analysis = await self._analyze_with_claude(paper_text)

            # Add metadata
            analysis["pdf_metadata"] = metadata
            analysis["paper_path"] = paper_path

            logger.info(f"Analysis complete: {analysis.get('title', 'Unknown')}")
            logger.info(f"Strategy type: {analysis.get('strategy_type', 'Unknown')}")

            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze paper with Claude: {e}")
            raise

    async def _analyze_with_claude(self, paper_text: str) -> Dict[str, Any]:
        """Use Claude to analyze the paper text."""

        prompt = PDF_ANALYSIS_PROMPT.format(paper_text=paper_text)

        message = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            temperature=0.0,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        # Extract JSON from response
        response_text = message.content[0].text

        # Try to parse JSON
        try:
            # Look for JSON in response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                analysis = json.loads(json_str)
            else:
                # Fallback: entire response should be JSON
                analysis = json.loads(response_text)

            return analysis

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Claude response: {e}")
            logger.error(f"Response: {response_text}")

            # Return a basic structure
            return {
                "title": "Unknown",
                "authors": [],
                "summary": response_text[:500],
                "strategy_type": "unknown",
                "components": {}
            }
