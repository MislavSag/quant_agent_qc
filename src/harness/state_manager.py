"""State management for long-running agent workflows.

This implements persistent state handling following Claude's agent harness patterns.
"""

import json
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class WorkflowStage(str, Enum):
    """Workflow stages for the agent."""
    INITIALIZED = "initialized"
    PDF_ANALYSIS = "pdf_analysis"
    TESTABILITY_CHECK = "testability_check"
    CODE_GENERATION = "code_generation"
    COMPILATION = "compilation"
    BACKTEST_RUNNING = "backtest_running"
    VALIDATION = "validation"
    VARIANT_GENERATION = "variant_generation"
    COMPLETED = "completed"
    FAILED = "failed"


class BacktestAttempt(BaseModel):
    """Record of a backtest attempt."""
    attempt_number: int
    code: str
    parameters: Dict[str, Any]
    compilation_success: bool
    compilation_errors: Optional[List[str]] = None
    backtest_success: bool
    backtest_errors: Optional[List[str]] = None
    num_trades: int = 0
    results: Optional[Dict[str, Any]] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class StrategyVariant(BaseModel):
    """A variant of the base strategy."""
    variant_name: str
    description: str
    changes: Dict[str, Any]
    backtest_attempt: Optional[BacktestAttempt] = None


class WorkflowState(BaseModel):
    """Complete state of the workflow."""

    # Identification
    workflow_id: str
    paper_path: str
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    # Current status
    stage: WorkflowStage = WorkflowStage.INITIALIZED
    status_message: str = ""

    # Paper analysis results
    paper_title: Optional[str] = None
    paper_summary: Optional[str] = None
    strategy_type: Optional[str] = None
    is_testable: Optional[bool] = None
    testability_reasoning: Optional[str] = None
    testability_score: Optional[float] = None

    # Strategy components identified
    strategy_components: Dict[str, Any] = Field(default_factory=dict)

    # Code generation
    base_strategy_code: Optional[str] = None
    strategy_name: Optional[str] = None

    # Backtest attempts
    base_backtest_attempts: List[BacktestAttempt] = Field(default_factory=list)
    successful_base_backtest: Optional[BacktestAttempt] = None

    # Strategy variants
    variants: List[StrategyVariant] = Field(default_factory=list)

    # Errors and retries
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    retry_count: int = 0

    # Agent conversation context (for resumption)
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list)

    # Final results
    final_results: Optional[Dict[str, Any]] = None

    def update_stage(self, stage: WorkflowStage, message: str = ""):
        """Update the current workflow stage."""
        self.stage = stage
        self.status_message = message
        self.updated_at = datetime.utcnow().isoformat()

    def add_error(self, error_type: str, message: str, details: Optional[Dict] = None):
        """Record an error."""
        self.errors.append({
            "type": error_type,
            "message": message,
            "details": details or {},
            "timestamp": datetime.utcnow().isoformat(),
            "stage": self.stage
        })
        self.updated_at = datetime.utcnow().isoformat()

    def add_backtest_attempt(self, attempt: BacktestAttempt):
        """Record a backtest attempt."""
        self.base_backtest_attempts.append(attempt)
        if attempt.backtest_success and attempt.num_trades > 0:
            self.successful_base_backtest = attempt
        self.updated_at = datetime.utcnow().isoformat()

    def add_variant(self, variant: StrategyVariant):
        """Add a strategy variant."""
        self.variants.append(variant)
        self.updated_at = datetime.utcnow().isoformat()

    def mark_completed(self, results: Dict[str, Any]):
        """Mark the workflow as completed."""
        self.stage = WorkflowStage.COMPLETED
        self.final_results = results
        self.updated_at = datetime.utcnow().isoformat()

    def mark_failed(self, reason: str):
        """Mark the workflow as failed."""
        self.stage = WorkflowStage.FAILED
        self.status_message = reason
        self.updated_at = datetime.utcnow().isoformat()


class StateManager:
    """Manages persistent state for agent workflows."""

    def __init__(self, state_dir: str = "data/state"):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)

    def create_workflow(self, paper_path: str) -> WorkflowState:
        """Create a new workflow state."""
        workflow_id = self._generate_workflow_id(paper_path)
        return WorkflowState(
            workflow_id=workflow_id,
            paper_path=paper_path
        )

    def save_state(self, state: WorkflowState) -> Path:
        """Save workflow state to disk."""
        state.updated_at = datetime.utcnow().isoformat()
        state_path = self.state_dir / f"{state.workflow_id}.json"

        with open(state_path, "w") as f:
            json.dump(state.model_dump(), f, indent=2)

        return state_path

    def load_state(self, workflow_id: str) -> Optional[WorkflowState]:
        """Load workflow state from disk."""
        state_path = self.state_dir / f"{workflow_id}.json"

        if not state_path.exists():
            return None

        with open(state_path, "r") as f:
            data = json.load(f)

        return WorkflowState(**data)

    def list_workflows(self, stage: Optional[WorkflowStage] = None) -> List[WorkflowState]:
        """List all workflows, optionally filtered by stage."""
        workflows = []

        for state_file in self.state_dir.glob("*.json"):
            with open(state_file, "r") as f:
                data = json.load(f)

            workflow = WorkflowState(**data)

            if stage is None or workflow.stage == stage:
                workflows.append(workflow)

        return sorted(workflows, key=lambda w: w.created_at, reverse=True)

    def cleanup_old_states(self, days: int = 30):
        """Remove state files older than specified days."""
        cutoff = datetime.utcnow().timestamp() - (days * 24 * 60 * 60)

        for state_file in self.state_dir.glob("*.json"):
            if state_file.stat().st_mtime < cutoff:
                state_file.unlink()

    def _generate_workflow_id(self, paper_path: str) -> str:
        """Generate a unique workflow ID."""
        paper_name = Path(paper_path).stem
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return f"{paper_name}_{timestamp}"

    def create_checkpoint(self, state: WorkflowState) -> Path:
        """Create a checkpoint of the current state."""
        checkpoint_dir = self.state_dir / "checkpoints"
        checkpoint_dir.mkdir(exist_ok=True)

        checkpoint_name = f"{state.workflow_id}_checkpoint_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        checkpoint_path = checkpoint_dir / checkpoint_name

        with open(checkpoint_path, "w") as f:
            json.dump(state.model_dump(), f, indent=2)

        return checkpoint_path

    def load_checkpoint(self, checkpoint_path: str) -> WorkflowState:
        """Load a workflow state from a checkpoint."""
        with open(checkpoint_path, "r") as f:
            data = json.load(f)

        return WorkflowState(**data)
