"""Strategy variant generation agent."""

import json
import logging
import re
from typing import Dict, Any, List

from anthropic import Anthropic

from ..utils.prompts import VARIANT_GENERATION_PROMPT
from ..harness.state_manager import StrategyVariant


logger = logging.getLogger(__name__)


class VariantGenerator:
    """Generates variants of a base trading strategy."""

    def __init__(self, anthropic_client: Anthropic, model: str, config: Any):
        self.client = anthropic_client
        self.model = model
        self.config = config

    async def generate_variants(
        self,
        base_code: str,
        base_parameters: Dict[str, Any],
        num_variants: int = 3
    ) -> List[StrategyVariant]:
        """
        Generate strategy variants.

        Args:
            base_code: Original algorithm code
            base_parameters: Original parameters
            num_variants: Number of variants to generate

        Returns:
            List of StrategyVariant objects
        """
        logger.info(f"Generating {num_variants} strategy variants")

        variants = []
        variant_types = ["universe", "parameter", "portfolio"]

        for i in range(num_variants):
            variant_type = variant_types[i % len(variant_types)]

            try:
                variant = await self._generate_single_variant(
                    base_code=base_code,
                    base_parameters=base_parameters,
                    variant_type=variant_type,
                    variant_num=i + 1
                )

                variants.append(variant)
                logger.info(f"Generated variant: {variant.variant_name}")

            except Exception as e:
                logger.error(f"Failed to generate variant {i+1}: {e}")
                continue

        return variants

    async def _generate_single_variant(
        self,
        base_code: str,
        base_parameters: Dict[str, Any],
        variant_type: str,
        variant_num: int
    ) -> StrategyVariant:
        """Generate a single strategy variant."""

        parameters_str = json.dumps(base_parameters, indent=2)

        prompt = VARIANT_GENERATION_PROMPT.format(
            base_code=base_code,
            base_parameters=parameters_str,
            variant_type=variant_type
        )

        message = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
            temperature=0.3,  # Slightly higher for creativity
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        response_text = message.content[0].text

        # Parse response
        try:
            variant_data = self._parse_variant_response(response_text)

            return StrategyVariant(
                variant_name=variant_data.get("variant_name", f"variant_{variant_num}"),
                description=variant_data.get("description", ""),
                changes=variant_data.get("changes", {}),
                backtest_attempt=None  # Will be filled later
            )

        except Exception as e:
            logger.error(f"Failed to parse variant response: {e}")

            # Fallback: create a simple variant
            return self._create_fallback_variant(
                base_code,
                variant_type,
                variant_num
            )

    def _parse_variant_response(self, response: str) -> Dict[str, Any]:
        """Parse variant generation response."""

        # Look for JSON
        json_start = response.find('{')
        json_end = response.rfind('}') + 1

        if json_start >= 0 and json_end > json_start:
            json_str = response[json_start:json_end]
            data = json.loads(json_str)

            # Extract code if embedded
            if "code" in data and isinstance(data["code"], str):
                # Already has code
                pass
            else:
                # Try to extract code from response
                code = self._extract_code(response)
                data["code"] = code

            return data

        raise ValueError("Could not find JSON in response")

    def _extract_code(self, response: str) -> str:
        """Extract code from response."""

        # Look for code blocks
        code_block_pattern = r'```python\n(.*?)\n```'
        matches = re.findall(code_block_pattern, response, re.DOTALL)

        if matches:
            return max(matches, key=len)

        # Look for class definition
        if 'class ' in response:
            start = response.find('class ')
            if start >= 0:
                return response[start:]

        return ""

    def _create_fallback_variant(
        self,
        base_code: str,
        variant_type: str,
        variant_num: int
    ) -> StrategyVariant:
        """Create a simple fallback variant when generation fails."""

        # Make simple modifications to the code
        modified_code = base_code

        changes = {}

        if variant_type == "universe":
            # Try to change universe size
            modified_code = re.sub(
                r'universe.*?=\s*(\d+)',
                lambda m: f"universe = {int(m.group(1)) * 2}",
                modified_code,
                count=1
            )
            changes["universe_size"] = "doubled"

        elif variant_type == "parameter":
            # Try to change lookback period
            modified_code = re.sub(
                r'lookback\s*=\s*(\d+)',
                lambda m: f"lookback = {int(m.group(1)) + 20}",
                modified_code,
                count=1
            )
            changes["lookback"] = "increased by 20"

        elif variant_type == "portfolio":
            # Try to change portfolio weights
            changes["portfolio_construction"] = "modified"

        return StrategyVariant(
            variant_name=f"fallback_variant_{variant_num}",
            description=f"Fallback {variant_type} variant",
            changes=changes,
            backtest_attempt=None
        )
