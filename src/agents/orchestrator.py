"""Main orchestrator for the quant strategy research-to-backtest workflow."""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from anthropic import Anthropic

from ..utils.config import Config, load_config
from ..harness.state_manager import (
    StateManager,
    WorkflowState,
    WorkflowStage,
    BacktestAttempt
)
from ..integrations.quantconnect import QuantConnectClient
from .pdf_analyzer import PDFAnalyzer
from .strategy_validator import StrategyValidator
from .code_generator import CodeGenerator
from .debugger import Debugger
from .backtest_runner import BacktestRunner
from .variant_generator import VariantGenerator


logger = logging.getLogger(__name__)


class QuantStrategyOrchestrator:
    """
    Main orchestrator for the long-running agent workflow.

    This implements the harness pattern for managing multi-stage
    research paper to backtest conversion.
    """

    def __init__(self, config_path: Optional[str] = None):
        # Load configuration
        self.config = load_config(config_path)

        # Setup logging
        self._setup_logging()

        # Initialize Anthropic client
        self.anthropic = Anthropic(api_key=self.config.anthropic.api_key)

        # Initialize QuantConnect client
        self.qc_client = QuantConnectClient(self.config)

        # Initialize state manager
        self.state_manager = StateManager(self.config.paths.state)

        # Initialize specialized agents
        self.pdf_analyzer = PDFAnalyzer(
            anthropic_client=self.anthropic,
            model=self.config.anthropic.model
        )

        self.strategy_validator = StrategyValidator(
            anthropic_client=self.anthropic,
            model=self.config.anthropic.model,
            config=self.config
        )

        self.code_generator = CodeGenerator(
            anthropic_client=self.anthropic,
            model=self.config.anthropic.model,
            config=self.config
        )

        self.debugger = Debugger(
            anthropic_client=self.anthropic,
            model=self.config.anthropic.model,
            config=self.config
        )

        self.backtest_runner = BacktestRunner(
            qc_client=self.qc_client,
            debugger=self.debugger,
            config=self.config
        )

        self.variant_generator = VariantGenerator(
            anthropic_client=self.anthropic,
            model=self.config.anthropic.model,
            config=self.config
        )

        logger.info("QuantStrategyOrchestrator initialized")

    def _setup_logging(self):
        """Configure logging."""
        log_config = self.config.logging

        logging.basicConfig(
            level=getattr(logging, log_config["level"]),
            format=log_config["format"],
            handlers=[
                logging.FileHandler(log_config["file"]),
                logging.StreamHandler()
            ]
        )

    async def process_paper(
        self,
        paper_path: str,
        resume_workflow_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a research paper through the full workflow.

        Args:
            paper_path: Path to PDF file
            resume_workflow_id: Optional workflow ID to resume

        Returns:
            Dictionary with final results
        """
        # Create or load workflow state
        if resume_workflow_id:
            state = self.state_manager.load_state(resume_workflow_id)
            if not state:
                raise ValueError(f"Workflow {resume_workflow_id} not found")
            logger.info(f"Resuming workflow: {resume_workflow_id}")
        else:
            state = self.state_manager.create_workflow(paper_path)
            logger.info(f"Created new workflow: {state.workflow_id}")

        # Checkpoint saver task
        checkpoint_task = asyncio.create_task(
            self._periodic_checkpoint(state)
        )

        try:
            # Execute workflow stages
            await self._execute_workflow(state)

            # Save final state
            self.state_manager.save_state(state)

            # Save results
            results_path = await self._save_results(state)

            logger.info(f"Workflow completed: {state.workflow_id}")
            logger.info(f"Results saved to: {results_path}")

            return state.final_results

        except Exception as e:
            logger.error(f"Workflow failed: {e}", exc_info=True)
            state.mark_failed(str(e))
            self.state_manager.save_state(state)
            raise

        finally:
            # Cancel checkpoint task
            checkpoint_task.cancel()
            try:
                await checkpoint_task
            except asyncio.CancelledError:
                pass

    async def _execute_workflow(self, state: WorkflowState):
        """Execute the workflow stages."""

        # Stage 1: PDF Analysis
        if state.stage == WorkflowStage.INITIALIZED:
            await self._stage_pdf_analysis(state)

        # Stage 2: Testability Check
        if state.stage == WorkflowStage.PDF_ANALYSIS:
            await self._stage_testability_check(state)

        # Stage 3: Code Generation
        if state.stage == WorkflowStage.TESTABILITY_CHECK:
            if not state.is_testable:
                state.mark_failed("Strategy not testable")
                return
            await self._stage_code_generation(state)

        # Stage 4-6: Compilation, Backtest, Validation
        if state.stage == WorkflowStage.CODE_GENERATION:
            await self._stage_backtest_execution(state)

        # Stage 7: Variant Generation
        if state.stage == WorkflowStage.VALIDATION:
            await self._stage_variant_generation(state)

        # Finalize
        if state.stage == WorkflowStage.VARIANT_GENERATION:
            await self._finalize_workflow(state)

    async def _stage_pdf_analysis(self, state: WorkflowState):
        """Stage 1: Analyze PDF and extract strategy information."""
        logger.info(f"[{state.workflow_id}] Stage 1: PDF Analysis")

        state.update_stage(WorkflowStage.PDF_ANALYSIS, "Analyzing PDF")
        self.state_manager.save_state(state)

        try:
            analysis = await self.pdf_analyzer.analyze_paper(state.paper_path)

            state.paper_title = analysis.get("title", "Unknown")
            state.paper_summary = analysis.get("summary", "")
            state.strategy_type = analysis.get("strategy_type", "unknown")
            state.strategy_components = analysis.get("components", {})

            logger.info(f"Analyzed: {state.paper_title}")

        except Exception as e:
            state.add_error("pdf_analysis", str(e))
            raise

    async def _stage_testability_check(self, state: WorkflowState):
        """Stage 2: Check if strategy is testable."""
        logger.info(f"[{state.workflow_id}] Stage 2: Testability Check")

        state.update_stage(WorkflowStage.TESTABILITY_CHECK, "Validating testability")
        self.state_manager.save_state(state)

        try:
            validation = await self.strategy_validator.validate_strategy(
                paper_summary=state.paper_summary,
                strategy_type=state.strategy_type,
                components=state.strategy_components
            )

            state.is_testable = validation["is_testable"]
            state.testability_reasoning = validation.get("reasoning", "")
            state.testability_score = validation.get("testability_score", 0.0)

            logger.info(f"Testable: {state.is_testable} (score: {state.testability_score})")

        except Exception as e:
            state.add_error("testability_check", str(e))
            raise

    async def _stage_code_generation(self, state: WorkflowState):
        """Stage 3: Generate QuantConnect algorithm code."""
        logger.info(f"[{state.workflow_id}] Stage 3: Code Generation")

        state.update_stage(WorkflowStage.CODE_GENERATION, "Generating code")
        self.state_manager.save_state(state)

        try:
            code_result = await self.code_generator.generate_algorithm(
                title=state.paper_title,
                strategy_type=state.strategy_type,
                components=state.strategy_components
            )

            state.base_strategy_code = code_result["code"]
            state.strategy_name = code_result["strategy_name"]

            logger.info(f"Generated: {state.strategy_name}")

        except Exception as e:
            state.add_error("code_generation", str(e))
            raise

    async def _stage_backtest_execution(self, state: WorkflowState):
        """Stages 4-6: Compile, run backtest, validate trades."""
        logger.info(f"[{state.workflow_id}] Stages 4-6: Backtest Execution")

        state.update_stage(WorkflowStage.BACKTEST_RUNNING, "Running backtest")
        self.state_manager.save_state(state)

        try:
            # Extract parameters from code
            from ..agents.code_generator import CodeGenerator
            parameters = CodeGenerator._extract_parameters(
                None,
                state.base_strategy_code
            )

            # Run backtest with trade validation
            attempt = await self.backtest_runner.ensure_trades(
                code=state.base_strategy_code,
                parameters=parameters,
                strategy_name=state.strategy_name
            )

            if not attempt:
                state.mark_failed("Failed to generate backtest with trades")
                return

            state.add_backtest_attempt(attempt)

            logger.info(f"Backtest successful: {attempt.num_trades} trades")

            state.update_stage(WorkflowStage.VALIDATION, "Backtest validated")

        except Exception as e:
            state.add_error("backtest_execution", str(e))
            raise

    async def _stage_variant_generation(self, state: WorkflowState):
        """Stage 7: Generate and test strategy variants."""
        logger.info(f"[{state.workflow_id}] Stage 7: Variant Generation")

        state.update_stage(WorkflowStage.VARIANT_GENERATION, "Generating variants")
        self.state_manager.save_state(state)

        try:
            # Get base parameters
            base_attempt = state.successful_base_backtest
            if not base_attempt:
                logger.warning("No successful base backtest, skipping variants")
                return

            # Generate variants
            num_variants = self.config.agent.num_variants
            variants = await self.variant_generator.generate_variants(
                base_code=base_attempt.code,
                base_parameters=base_attempt.parameters,
                num_variants=num_variants
            )

            # Test each variant
            for variant in variants:
                logger.info(f"Testing variant: {variant.variant_name}")

                try:
                    # Get variant code (should be in changes or regenerate)
                    variant_code = variant.changes.get("code", base_attempt.code)

                    attempt = await self.backtest_runner.run_backtest_with_recovery(
                        code=variant_code,
                        parameters=variant.changes,
                        strategy_name=variant.variant_name
                    )

                    variant.backtest_attempt = attempt
                    state.add_variant(variant)

                    logger.info(
                        f"Variant {variant.variant_name}: "
                        f"{attempt.num_trades} trades"
                    )

                except Exception as e:
                    logger.error(f"Failed to test variant {variant.variant_name}: {e}")
                    continue

        except Exception as e:
            state.add_error("variant_generation", str(e))
            # Don't raise - variants are optional
            logger.warning(f"Variant generation failed, continuing: {e}")

    async def _finalize_workflow(self, state: WorkflowState):
        """Finalize the workflow and prepare results."""
        logger.info(f"[{state.workflow_id}] Finalizing workflow")

        base = state.successful_base_backtest

        results = {
            "workflow_id": state.workflow_id,
            "paper_path": state.paper_path,
            "paper_title": state.paper_title,
            "strategy_name": state.strategy_name,
            "strategy_type": state.strategy_type,
            "is_testable": state.is_testable,
            "base_backtest": {
                "code": base.code if base else None,
                "parameters": base.parameters if base else {},
                "results": base.results if base else None,
                "num_trades": base.num_trades if base else 0
            },
            "variants": [
                {
                    "name": v.variant_name,
                    "description": v.description,
                    "changes": v.changes,
                    "results": v.backtest_attempt.results if v.backtest_attempt else None,
                    "num_trades": v.backtest_attempt.num_trades if v.backtest_attempt else 0
                }
                for v in state.variants
            ],
            "timestamp": datetime.utcnow().isoformat()
        }

        state.mark_completed(results)

    async def _save_results(self, state: WorkflowState) -> Path:
        """Save workflow results to JSON file."""
        results_dir = Path(self.config.paths.results)
        results_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{state.workflow_id}_results.json"
        results_path = results_dir / filename

        with open(results_path, "w") as f:
            json.dump(state.final_results, f, indent=2)

        return results_path

    async def _periodic_checkpoint(self, state: WorkflowState):
        """Periodically save checkpoints."""
        frequency = self.config.agent.checkpoint_frequency

        try:
            while True:
                await asyncio.sleep(frequency)
                self.state_manager.create_checkpoint(state)
                logger.debug(f"Checkpoint saved for {state.workflow_id}")
        except asyncio.CancelledError:
            # Final checkpoint before exit
            self.state_manager.create_checkpoint(state)
            logger.info(f"Final checkpoint saved for {state.workflow_id}")
