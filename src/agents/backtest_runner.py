"""Backtest execution agent with error recovery."""

import logging
from typing import Dict, Any, Optional

from ..integrations.quantconnect import QuantConnectClient
from ..harness.state_manager import BacktestAttempt
from .debugger import Debugger


logger = logging.getLogger(__name__)


class BacktestRunner:
    """Executes backtests on QuantConnect with automatic error recovery."""

    def __init__(
        self,
        qc_client: QuantConnectClient,
        debugger: Debugger,
        config: Any
    ):
        self.qc_client = qc_client
        self.debugger = debugger
        self.config = config

    async def run_backtest_with_recovery(
        self,
        code: str,
        parameters: Dict[str, Any],
        strategy_name: str,
        max_attempts: Optional[int] = None
    ) -> BacktestAttempt:
        """
        Run backtest with automatic error recovery.

        Args:
            code: Algorithm code
            parameters: Strategy parameters
            strategy_name: Name of the strategy
            max_attempts: Maximum compilation attempts (defaults to config)

        Returns:
            BacktestAttempt with results
        """
        if max_attempts is None:
            max_attempts = self.config.agent.max_compilation_attempts

        logger.info(f"Starting backtest for {strategy_name}")

        current_code = code
        attempt_number = 0

        # Create QC project
        project = self.qc_client.create_project(
            name=strategy_name,
            language="Py"
        )
        project_id = project["project_id"]

        try:
            # Try compilation with error recovery
            for attempt in range(1, max_attempts + 1):
                attempt_number = attempt
                logger.info(f"Compilation attempt {attempt}/{max_attempts}")

                # Upload code
                self.qc_client.update_file(
                    project_id=project_id,
                    file_name="main.py",
                    code=current_code
                )

                # Compile
                compile_result = self.qc_client.compile_project(project_id)

                if compile_result["success"]:
                    logger.info("Compilation successful")
                    break

                # Compilation failed
                errors = compile_result.get("errors", [])
                logger.warning(f"Compilation failed: {len(errors)} errors")

                if attempt >= max_attempts:
                    logger.error("Max compilation attempts reached")
                    return BacktestAttempt(
                        attempt_number=attempt_number,
                        code=current_code,
                        parameters=parameters,
                        compilation_success=False,
                        compilation_errors=errors,
                        backtest_success=False,
                        num_trades=0
                    )

                # Try to fix errors
                try:
                    current_code = await self.debugger.fix_compilation_errors(
                        code=current_code,
                        errors=errors
                    )
                except Exception as e:
                    logger.error(f"Failed to fix compilation errors: {e}")
                    return BacktestAttempt(
                        attempt_number=attempt_number,
                        code=current_code,
                        parameters=parameters,
                        compilation_success=False,
                        compilation_errors=errors + [str(e)],
                        backtest_success=False,
                        num_trades=0
                    )

            # Run backtest
            max_backtest_attempts = self.config.agent.max_backtest_attempts

            for bt_attempt in range(1, max_backtest_attempts + 1):
                logger.info(f"Backtest attempt {bt_attempt}/{max_backtest_attempts}")

                backtest_result = self.qc_client.run_backtest(
                    project_id=project_id,
                    name=f"{strategy_name}_bt_{bt_attempt}"
                )

                if backtest_result["success"]:
                    results = backtest_result["results"]
                    num_trades = results.get("num_trades", 0)

                    logger.info(f"Backtest completed: {num_trades} trades")

                    return BacktestAttempt(
                        attempt_number=attempt_number,
                        code=current_code,
                        parameters=parameters,
                        compilation_success=True,
                        compilation_errors=None,
                        backtest_success=True,
                        backtest_errors=None,
                        num_trades=num_trades,
                        results=results
                    )

                # Backtest failed
                errors = backtest_result.get("errors", [])
                logger.warning(f"Backtest failed: {errors}")

                if bt_attempt >= max_backtest_attempts:
                    logger.error("Max backtest attempts reached")
                    return BacktestAttempt(
                        attempt_number=attempt_number,
                        code=current_code,
                        parameters=parameters,
                        compilation_success=True,
                        backtest_success=False,
                        backtest_errors=errors,
                        num_trades=0
                    )

                # Try to fix runtime errors
                try:
                    current_code = await self.debugger.fix_runtime_errors(
                        code=current_code,
                        errors=errors
                    )

                    # Re-upload and compile
                    self.qc_client.update_file(
                        project_id=project_id,
                        file_name="main.py",
                        code=current_code
                    )

                    compile_result = self.qc_client.compile_project(project_id)

                    if not compile_result["success"]:
                        logger.error("Recompilation failed after runtime fix")
                        continue

                except Exception as e:
                    logger.error(f"Failed to fix runtime errors: {e}")
                    continue

        finally:
            # Clean up project
            try:
                self.qc_client.delete_project(project_id)
                logger.info(f"Deleted project {project_id}")
            except Exception as e:
                logger.warning(f"Failed to delete project: {e}")

        # Should not reach here
        return BacktestAttempt(
            attempt_number=attempt_number,
            code=current_code,
            parameters=parameters,
            compilation_success=False,
            backtest_success=False,
            num_trades=0
        )

    async def ensure_trades(
        self,
        code: str,
        parameters: Dict[str, Any],
        strategy_name: str,
        min_trades: Optional[int] = None
    ) -> Optional[BacktestAttempt]:
        """
        Run backtest and modify code until it generates trades.

        Args:
            code: Algorithm code
            parameters: Strategy parameters
            strategy_name: Name of the strategy
            min_trades: Minimum number of trades required

        Returns:
            Successful BacktestAttempt with trades, or None if failed
        """
        if min_trades is None:
            min_trades = self.config.strategy_preferences.general.get(
                "min_trades_required", 10
            )

        max_retries = self.config.agent.max_no_trade_retries
        current_code = code

        for retry in range(max_retries + 1):
            logger.info(f"Trade generation attempt {retry + 1}/{max_retries + 1}")

            # Run backtest
            attempt = await self.run_backtest_with_recovery(
                code=current_code,
                parameters=parameters,
                strategy_name=f"{strategy_name}_retry_{retry}"
            )

            # Check if successful
            if attempt.backtest_success and attempt.num_trades >= min_trades:
                logger.info(f"Success: {attempt.num_trades} trades generated")
                return attempt

            if not attempt.backtest_success:
                logger.error("Backtest failed, cannot continue")
                return None

            # Has trades but not enough
            if attempt.num_trades > 0:
                logger.info(
                    f"Generated {attempt.num_trades} trades "
                    f"(need {min_trades}), will try to increase"
                )

            if retry >= max_retries:
                logger.warning(
                    f"Max retries reached with only {attempt.num_trades} trades"
                )
                # Return what we have if at least some trades
                if attempt.num_trades > 0:
                    return attempt
                return None

            # Try to modify code to generate more trades
            try:
                current_code = await self.debugger.fix_no_trades(
                    code=current_code,
                    parameters=parameters
                )
            except Exception as e:
                logger.error(f"Failed to modify code for more trades: {e}")
                return None

        return None
