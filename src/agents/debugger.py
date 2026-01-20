"""Code debugging agent for fixing compilation and runtime errors."""

import logging
import re
from typing import Dict, Any, List, Optional

from anthropic import Anthropic

from ..utils.prompts import (
    COMPILATION_ERROR_FIX_PROMPT,
    BACKTEST_ERROR_FIX_PROMPT,
    NO_TRADES_FIX_PROMPT
)


logger = logging.getLogger(__name__)


class Debugger:
    """Fixes compilation and runtime errors in generated code."""

    def __init__(self, anthropic_client: Anthropic, model: str, config: Any):
        self.client = anthropic_client
        self.model = model
        self.config = config

    async def fix_compilation_errors(
        self,
        code: str,
        errors: List[str]
    ) -> str:
        """
        Fix compilation errors in the code.

        Args:
            code: Current algorithm code
            errors: List of compilation error messages

        Returns:
            Fixed code
        """
        logger.info(f"Fixing {len(errors)} compilation errors")

        errors_str = "\n".join(errors)

        prompt = COMPILATION_ERROR_FIX_PROMPT.format(
            code=code,
            errors=errors_str
        )

        try:
            fixed_code = await self._get_fixed_code(prompt)
            logger.info("Code fixes generated")
            return fixed_code

        except Exception as e:
            logger.error(f"Failed to fix compilation errors: {e}")
            raise

    async def fix_runtime_errors(
        self,
        code: str,
        errors: List[str]
    ) -> str:
        """
        Fix runtime errors in the code.

        Args:
            code: Current algorithm code
            errors: List of runtime error messages

        Returns:
            Fixed code
        """
        logger.info(f"Fixing {len(errors)} runtime errors")

        errors_str = "\n".join(errors)

        prompt = BACKTEST_ERROR_FIX_PROMPT.format(
            code=code,
            errors=errors_str
        )

        try:
            fixed_code = await self._get_fixed_code(prompt)
            logger.info("Runtime fixes generated")
            return fixed_code

        except Exception as e:
            logger.error(f"Failed to fix runtime errors: {e}")
            raise

    async def fix_no_trades(
        self,
        code: str,
        parameters: Dict[str, Any]
    ) -> str:
        """
        Modify code to make it more likely to generate trades.

        Args:
            code: Current algorithm code
            parameters: Current strategy parameters

        Returns:
            Modified code
        """
        logger.info("Modifying code to generate trades")

        import json
        parameters_str = json.dumps(parameters, indent=2)

        prompt = NO_TRADES_FIX_PROMPT.format(
            code=code,
            parameters=parameters_str
        )

        try:
            fixed_code = await self._get_fixed_code(prompt)
            logger.info("No-trades fixes generated")
            return fixed_code

        except Exception as e:
            logger.error(f"Failed to fix no-trades issue: {e}")
            raise

    async def _get_fixed_code(self, prompt: str) -> str:
        """Get fixed code from Claude."""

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

        # Extract code
        code = self._extract_code(response_text)

        return code

    def _extract_code(self, response: str) -> str:
        """Extract Python code from response."""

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

        # Return entire response as fallback
        logger.warning("Could not extract code block, returning full response")
        return response
