"""Strategy testability validation agent."""

import json
import logging
from typing import Dict, Any

from anthropic import Anthropic

from ..utils.prompts import TESTABILITY_CHECK_PROMPT


logger = logging.getLogger(__name__)


class StrategyValidator:
    """Validates whether a strategy can be implemented and backtested."""

    def __init__(self, anthropic_client: Anthropic, model: str, config: Any):
        self.client = anthropic_client
        self.model = model
        self.config = config

    async def validate_strategy(
        self,
        paper_summary: str,
        strategy_type: str,
        components: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate if a strategy can be implemented for backtesting.

        Args:
            paper_summary: Summary of the paper
            strategy_type: Type of strategy
            components: Strategy components extracted from paper

        Returns:
            Dictionary with validation results
        """
        logger.info(f"Validating strategy testability: {strategy_type}")

        try:
            validation = await self._validate_with_claude(
                paper_summary,
                strategy_type,
                components
            )

            # Apply threshold
            is_testable = validation.get("is_testable", False)
            confidence = validation.get("confidence", 0.0)
            threshold = self.config.paper_analysis.testability_threshold

            if confidence < threshold:
                logger.warning(
                    f"Confidence {confidence} below threshold {threshold}, "
                    "marking as not testable"
                )
                is_testable = False

            validation["is_testable"] = is_testable
            validation["testability_score"] = confidence

            logger.info(f"Validation result: testable={is_testable}, score={confidence}")

            return validation

        except Exception as e:
            logger.error(f"Failed to validate strategy: {e}")
            raise

    async def _validate_with_claude(
        self,
        summary: str,
        strategy_type: str,
        components: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use Claude to validate strategy testability."""

        components_str = json.dumps(components, indent=2)

        prompt = TESTABILITY_CHECK_PROMPT.format(
            summary=summary,
            strategy_type=strategy_type,
            components=components_str
        )

        message = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            temperature=0.0,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        response_text = message.content[0].text

        # Parse JSON response
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1

            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                validation = json.loads(json_str)
            else:
                validation = json.loads(response_text)

            return validation

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse validation response: {e}")
            logger.error(f"Response: {response_text}")

            # Conservative fallback
            return {
                "is_testable": False,
                "confidence": 0.0,
                "reasoning": "Failed to parse validation response",
                "implementation_challenges": ["Parsing error"],
                "data_requirements": [],
                "recommended": False
            }

    def is_strategy_type_supported(self, strategy_type: str) -> bool:
        """Check if strategy type is in supported list."""
        supported = self.config.paper_analysis.supported_strategy_types
        return strategy_type.lower() in [s.lower() for s in supported]
