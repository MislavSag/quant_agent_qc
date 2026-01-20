"""Code generation agent for creating QuantConnect algorithms."""

import json
import logging
import re
from typing import Dict, Any

from anthropic import Anthropic

from ..utils.prompts import CODE_GENERATION_PROMPT


logger = logging.getLogger(__name__)


class CodeGenerator:
    """Generates QuantConnect algorithm code from strategy descriptions."""

    def __init__(self, anthropic_client: Anthropic, model: str, config: Any):
        self.client = anthropic_client
        self.model = model
        self.config = config

    async def generate_algorithm(
        self,
        title: str,
        strategy_type: str,
        components: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate QuantConnect algorithm code.

        Args:
            title: Paper title
            strategy_type: Type of strategy
            components: Strategy components

        Returns:
            Dictionary with generated code and metadata
        """
        logger.info(f"Generating code for {strategy_type} strategy")

        # Get configuration
        backtest_config = self.config.backtest
        strategy_prefs = self.config.strategy_preferences

        # Determine universe settings
        universe_size = strategy_prefs.equity.get("universe_size", 500)

        # Generate code with Claude
        try:
            code = await self._generate_with_claude(
                title=title,
                strategy_type=strategy_type,
                components=components,
                start_date=backtest_config.start_date,
                end_date=backtest_config.end_date,
                resolution=backtest_config.resolution,
                initial_capital=backtest_config.initial_capital,
                universe_size=universe_size
            )

            # Extract strategy name from code
            strategy_name = self._extract_class_name(code)

            # Extract parameters
            parameters = self._extract_parameters(code)

            result = {
                "code": code,
                "strategy_name": strategy_name,
                "parameters": parameters,
                "language": "python"
            }

            logger.info(f"Generated algorithm: {strategy_name}")

            return result

        except Exception as e:
            logger.error(f"Failed to generate code: {e}")
            raise

    async def _generate_with_claude(
        self,
        title: str,
        strategy_type: str,
        components: Dict[str, Any],
        start_date: str,
        end_date: str,
        resolution: str,
        initial_capital: int,
        universe_size: int
    ) -> str:
        """Use Claude to generate the algorithm code."""

        components_str = json.dumps(components, indent=2)

        # Format dates for QC
        start_year, start_month, start_day = start_date.split('-')
        end_year, end_month, end_day = end_date.split('-')

        prompt = CODE_GENERATION_PROMPT.format(
            title=title,
            strategy_type=strategy_type,
            components=components_str,
            start_date=f"{start_year}, {int(start_month)}, {int(start_day)}",
            end_date=f"{end_year}, {int(end_month)}, {int(end_day)}",
            resolution=resolution,
            initial_capital=initial_capital,
            universe_size=universe_size
        )

        message = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
            temperature=0.0,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        response_text = message.content[0].text

        # Extract code from response
        code = self._extract_code(response_text)

        # Validate code
        self._validate_code(code)

        return code

    def _extract_code(self, response: str) -> str:
        """Extract Python code from Claude's response."""

        # Look for code blocks
        code_block_pattern = r'```python\n(.*?)\n```'
        matches = re.findall(code_block_pattern, response, re.DOTALL)

        if matches:
            # Return the largest code block
            return max(matches, key=len)

        # If no code blocks, try to find class definition
        if 'class ' in response and 'QCAlgorithm' in response:
            # Extract from first 'class' to end
            start = response.find('class ')
            if start >= 0:
                return response[start:]

        # Fallback: return entire response
        logger.warning("Could not find code block, returning entire response")
        return response

    def _validate_code(self, code: str):
        """Basic validation of generated code."""

        required_elements = [
            ('class ', 'Algorithm class definition'),
            ('QCAlgorithm', 'QCAlgorithm inheritance'),
            ('def Initialize', 'Initialize method'),
            ('SetStartDate', 'Start date setting'),
            ('SetEndDate', 'End date setting'),
        ]

        for element, description in required_elements:
            if element not in code:
                raise ValueError(f"Generated code missing: {description}")

        logger.info("Code validation passed")

    def _extract_class_name(self, code: str) -> str:
        """Extract the algorithm class name from code."""

        match = re.search(r'class\s+(\w+)\s*\(', code)

        if match:
            return match.group(1)

        return "UnknownStrategy"

    def _extract_parameters(self, code: str) -> Dict[str, Any]:
        """Extract key parameters from the generated code."""

        parameters = {}

        # Look for common parameter patterns
        patterns = {
            'lookback_period': r'lookback[_\s]*=\s*(\d+)',
            'rebalance_frequency': r'rebalance.*?(\w+day|\w+week|\w+month)',
            'universe_size': r'universe.*?size.*?=\s*(\d+)',
            'top_percentile': r'top.*?(\d+).*?percent',
        }

        for param_name, pattern in patterns.items():
            match = re.search(pattern, code, re.IGNORECASE)
            if match:
                parameters[param_name] = match.group(1)

        return parameters
