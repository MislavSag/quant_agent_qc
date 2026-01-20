# Architecture Guide

This document describes the architecture and design principles of the Quant Strategy Agent.

## Overview

The agent follows Claude's recommended **harness-based architecture** for long-running workflows with:

- **Persistent state management** for resumability
- **Specialized sub-agents** for different tasks
- **Multi-context-window workflow** pattern
- **Automatic checkpointing** for recovery
- **Error recovery** at each stage

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                  Main Orchestrator                      │
│  (QuantStrategyOrchestrator)                           │
│                                                         │
│  - Coordinates workflow stages                         │
│  - Manages state persistence                           │
│  - Handles checkpointing                               │
│  - Implements error recovery                           │
└────────────┬────────────────────────────────────────────┘
             │
             │ Uses specialized agents
             │
    ┌────────┴─────────┬──────────────┬──────────────┐
    │                  │              │              │
┌───▼───┐      ┌───────▼─────┐  ┌────▼─────┐  ┌────▼──────┐
│  PDF  │      │  Strategy   │  │   Code   │  │ Backtest  │
│Analyzer│     │  Validator  │  │Generator │  │  Runner   │
└───────┘      └─────────────┘  └──────────┘  └───────────┘
    │                  │              │              │
    │                  │              │              │
    └──────────┬───────┴──────────────┴──────────────┘
               │
               │ All use
               │
        ┌──────▼────────┐
        │ State Manager │
        │               │
        │ - Persistent  │
        │   storage     │
        │ - Checkpoints │
        └───────────────┘
```

## Core Components

### 1. Orchestrator (`src/agents/orchestrator.py`)

**Responsibility**: Main workflow coordinator

**Key Features**:
- Implements the harness pattern
- Manages workflow state transitions
- Coordinates specialist agents
- Handles periodic checkpointing
- Implements stage-by-stage execution

**Workflow Stages**:
1. INITIALIZED → PDF_ANALYSIS
2. PDF_ANALYSIS → TESTABILITY_CHECK
3. TESTABILITY_CHECK → CODE_GENERATION
4. CODE_GENERATION → BACKTEST_RUNNING
5. BACKTEST_RUNNING → VALIDATION
6. VALIDATION → VARIANT_GENERATION
7. VARIANT_GENERATION → COMPLETED

### 2. State Manager (`src/harness/state_manager.py`)

**Responsibility**: Persistent state handling

**Key Features**:
- JSON-based state persistence
- Workflow resumption support
- Checkpoint creation/restoration
- Stage tracking
- Error logging

**State Structure**:
```python
WorkflowState:
  - workflow_id: Unique identifier
  - stage: Current workflow stage
  - paper_title, strategy_type, etc.
  - base_backtest_attempts: List of attempts
  - variants: List of strategy variants
  - errors: Error log
  - conversation_history: For resumption
```

### 3. Specialist Agents

#### PDF Analyzer (`src/agents/pdf_analyzer.py`)
- Extracts text from PDF papers
- Uses Claude to analyze content
- Identifies strategy components
- Extracts signals, universe, rebalancing rules

#### Strategy Validator (`src/agents/strategy_validator.py`)
- Evaluates testability
- Checks data availability
- Assesses implementation complexity
- Returns confidence score

#### Code Generator (`src/agents/code_generator.py`)
- Generates QuantConnect algorithm code
- Follows QC best practices
- Implements dynamic universe selection
- Creates complete, runnable algorithms

#### Debugger (`src/agents/debugger.py`)
- Fixes compilation errors
- Fixes runtime errors
- Modifies code to generate trades
- Iterative improvement

#### Backtest Runner (`src/agents/backtest_runner.py`)
- Executes backtests on QuantConnect
- Automatic error recovery
- Validates trade generation
- Retries with modifications

#### Variant Generator (`src/agents/variant_generator.py`)
- Creates strategy variants
- Modifies universe, parameters, portfolio construction
- Tests each variant independently

### 4. Integrations

#### QuantConnect Client (`src/integrations/quantconnect.py`)
- API wrapper for QuantConnect
- Project creation and management
- Compilation checking
- Backtest execution
- Results retrieval
- Optional MCP server support

#### PDF Reader (`src/integrations/pdf_reader.py`)
- Multi-library support (PyMuPDF, pdfplumber, PyPDF2)
- Automatic fallback
- Text extraction and cleaning
- Metadata extraction

## Design Principles

### 1. Harness Pattern

Following Claude's [Effective Harnesses for Long-Running Agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents):

- **Persistent State**: All workflow state stored on disk
- **Resumability**: Can resume from any checkpoint
- **Observability**: Complete logging and state tracking
- **Error Recovery**: Automatic retries with fixes

### 2. Multi-Context-Window Workflow

Following Claude's [Multi-Context-Window Workflows](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-4-best-practices#multi-context-window-workflows):

- Break long workflow into stages
- Each stage has focused prompts
- State passed between stages
- No single context explosion

### 3. Specialized Agents

Each agent has a **single responsibility**:
- PDF analysis
- Validation
- Code generation
- Debugging
- Testing

Agents are **composable** and can be used independently.

### 4. Fault Tolerance

Multiple levels of error handling:

1. **API Level**: Retry with exponential backoff
2. **Stage Level**: Catch and log errors, attempt recovery
3. **Workflow Level**: Save state, allow resumption
4. **User Level**: Clear error messages, recovery suggestions

## Data Flow

```
PDF Paper
   │
   ├─→ [PDF Analyzer] → Strategy Info
   │                         │
   │                         ├─→ [Strategy Validator] → Testable?
   │                         │                              │
   │                         │                              ├─→ Yes
   │                         │                              │    │
   │                         │                              │    ├─→ [Code Generator] → QC Code
   │                         │                              │    │                         │
   │                         │                              │    │                         ├─→ [Backtest Runner]
   │                         │                              │    │                         │     ├─ Compile
   │                         │                              │    │                         │     ├─ Fix Errors
   │                         │                              │    │                         │     ├─ Run Backtest
   │                         │                              │    │                         │     └─ Validate Trades
   │                         │                              │    │                         │           │
   │                         │                              │    │                         │           ├─→ Results
   │                         │                              │    │                         │           │
   │                         │                              │    │                         │           └─→ [Variant Gen]
   │                         │                              │    │                         │                   │
   │                         │                              │    │                         │                   ├─→ Variant 1
   │                         │                              │    │                         │                   ├─→ Variant 2
   │                         │                              │    │                         │                   └─→ Variant 3
   │                         │                              │    │                         │
   │                         │                              │    └─→ Save Results
   │                         │                              │
   │                         │                              └─→ No → Skip
   │                         │
   └─ All stages write to → [State Manager] → JSON Files
```

## Configuration System

Configuration is managed through `config.yaml`:

```yaml
anthropic:
  # Claude API settings

quantconnect:
  # QuantConnect credentials

backtest:
  # Backtest parameters (dates, resolution)

agent:
  # Agent behavior (retries, timeouts)

strategy_preferences:
  # Strategy generation preferences

paper_analysis:
  # Paper analysis settings
```

Configuration is loaded via Pydantic models for validation.

## State Persistence

### Workflow State Files

Location: `data/state/{workflow_id}.json`

Contains complete workflow state for resumption.

### Checkpoints

Location: `data/state/checkpoints/{workflow_id}_checkpoint_{timestamp}.json`

Periodic snapshots for recovery.

### Results

Location: `data/results/{workflow_id}_results.json`

Final backtest results with all variants.

## Error Handling Strategy

### Compilation Errors
1. Attempt compilation
2. If errors, use Debugger agent to fix
3. Retry up to `max_compilation_attempts`
4. If still failing, mark as failed

### Runtime Errors
1. Run backtest
2. If runtime errors, use Debugger to fix
3. Recompile and retry
4. Up to `max_backtest_attempts`

### No Trades
1. Run backtest successfully
2. Check trade count
3. If zero trades, use Debugger to relax constraints
4. Retry up to `max_no_trade_retries`

## Extensibility

### Adding New Strategy Types

1. Add to `paper_analysis.supported_strategy_types` in config
2. Update prompts in `src/utils/prompts.py` if needed
3. No code changes required

### Adding New Variant Types

1. Extend `variant_generator.py`
2. Add new variant type to generation logic
3. Update prompts

### Custom Agents

Create new agent in `src/agents/`:

```python
class MyCustomAgent:
    def __init__(self, anthropic_client, model, config):
        self.client = anthropic_client
        self.model = model
        self.config = config

    async def do_something(self, ...):
        # Use Claude API
        message = self.client.messages.create(...)
        # Process results
        return results
```

Register in orchestrator.

## Performance Considerations

### Token Usage
- Each stage uses a fresh context
- Avoids context window limits
- Estimated: 50-100k tokens per paper

### API Costs
- PDF analysis: ~10k tokens
- Validation: ~5k tokens
- Code generation: ~10k tokens
- Debugging: ~5k tokens per attempt
- Variants: ~10k tokens each

Total: ~40-80k tokens per paper

### Time
- PDF analysis: 10-30s
- Code generation: 20-60s
- Backtest: 2-10 minutes (depends on QC)
- Total: 5-15 minutes per paper

## Security Considerations

1. **API Keys**: Stored in config.yaml (gitignored)
2. **Code Execution**: Only on QuantConnect (sandboxed)
3. **State Files**: Contain no sensitive data
4. **Generated Code**: Review before production use

## Monitoring and Debugging

### Logs
- Location: `logs/agent.log`
- Levels: DEBUG, INFO, WARNING, ERROR
- Includes timestamps, stage info

### State Inspection
```bash
# View current state
cat data/state/{workflow_id}.json | jq

# View checkpoints
ls data/state/checkpoints/

# View results
cat data/results/{workflow_id}_results.json | jq
```

### Resume from Failure
```bash
python main.py --resume data/state/checkpoints/latest.json
```

## Testing

Run installation tests:
```bash
python scripts/test_installation.py
```

Run example workflows:
```bash
python examples/basic_usage.py
```

## Future Enhancements

Potential improvements:

1. **Parallel Processing**: Process multiple papers concurrently
2. **Live Trading**: Integration with live QuantConnect deployment
3. **Performance Database**: Store and compare all strategies
4. **Strategy Optimization**: Hyperparameter tuning
5. **Paper Comparison**: Compare similar strategies across papers
6. **Web Interface**: Dashboard for monitoring workflows
7. **Advanced Variants**: ML-based variant generation

## References

- [Effective Harnesses for Long-Running Agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview)
- [Claude 4 Best Practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-4-best-practices)
- [QuantConnect Documentation](https://www.quantconnect.com/docs)
