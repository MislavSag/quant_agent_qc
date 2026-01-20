# Quantitative Strategy Research-to-Backtest Agent

A long-running Claude agent that automatically converts quantitative finance research papers into tested trading strategies on QuantConnect.

## Overview

This agent system implements a multi-stage workflow that:

1. Reads and analyzes academic papers (PDF) on quantitative investment strategies
2. Determines if the paper describes a testable trading strategy
3. Generates QuantConnect algorithm code
4. Compiles and debugs the code
5. Runs backtests with automatic error recovery
6. Validates results (checks for trades)
7. Generates strategy variants
8. Persists all results in JSON format

## Features

- **Long-running agent architecture** based on Claude Agent SDK principles
- **Persistent state management** for resuming interrupted workflows
- **QuantConnect MCP integration** (if available, fallback to API)
- **Automatic error recovery** and code fixing
- **Strategy variant generation** for robustness testing
- **Structured results storage** in JSON format

## Architecture

The system uses a harness-based architecture following Claude's multi-context-window workflow pattern:

```
┌─────────────────────────────────────────────────┐
│         Main Orchestrator Agent                 │
│  - Coordinates workflow stages                  │
│  - Manages state persistence                    │
│  - Handles checkpointing                        │
└─────────────────┬───────────────────────────────┘
                  │
      ┌───────────┴───────────┐
      │                       │
┌─────▼──────┐       ┌────────▼────────┐
│ Specialist │       │   Specialist    │
│  Agents    │       │     Agents      │
│            │       │                 │
│ • PDF      │       │ • Code Gen      │
│   Analyzer │       │ • Debugger      │
│ • Strategy │       │ • Variant Gen   │
│   Validator│       │                 │
└────────────┘       └─────────────────┘
```

## Project Structure

```
quant_agent/
├── src/
│   ├── agents/
│   │   ├── orchestrator.py      # Main workflow coordinator
│   │   ├── pdf_analyzer.py      # Paper reading & analysis
│   │   ├── strategy_validator.py # Testability checker
│   │   ├── code_generator.py    # QC algorithm generator
│   │   ├── debugger.py          # Compilation & error fixing
│   │   ├── backtest_runner.py   # Backtest execution
│   │   └── variant_generator.py # Strategy variations
│   ├── harness/
│   │   ├── state_manager.py     # Persistent state handling
│   │   ├── checkpoint.py        # Save/resume checkpoints
│   │   └── task_queue.py        # Task management
│   ├── integrations/
│   │   ├── quantconnect.py      # QC API/MCP integration
│   │   └── pdf_reader.py        # PDF extraction
│   └── utils/
│       ├── prompts.py           # Agent prompts
│       └── config.py            # Configuration
├── data/
│   ├── papers/                  # Input PDF papers
│   ├── state/                   # Agent state files
│   └── results/                 # Backtest results (JSON)
├── config.yaml                  # Main configuration
├── requirements.txt
└── main.py                      # Entry point
```

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up configuration
cp config.example.yaml config.yaml
# Edit config.yaml with your API keys
```

## Configuration

Edit `config.yaml`:

```yaml
anthropic:
  api_key: "your-api-key"
  model: "claude-sonnet-4-5-20250929"

quantconnect:
  user_id: "your-user-id"
  api_token: "your-api-token"
  use_mcp: true  # Try MCP server first, fallback to API

backtest:
  start_date: "2020-01-01"
  end_date: "2026-01-01"
  resolution: "minute"
  initial_capital: 100000

agent:
  max_retries: 3
  checkpoint_frequency: 60  # seconds
  max_compilation_attempts: 5
  max_backtest_attempts: 3
```

## Usage

### Basic Usage

```bash
# Process a single paper
python main.py --paper data/papers/momentum_strategies.pdf

# Process multiple papers
python main.py --paper-dir data/papers/

# Resume from checkpoint
python main.py --resume data/state/checkpoint_20250120_123456.json
```

### Advanced Usage

```python
from src.agents.orchestrator import QuantStrategyOrchestrator

# Initialize orchestrator
orchestrator = QuantStrategyOrchestrator(
    config_path="config.yaml"
)

# Process a paper
results = await orchestrator.process_paper(
    paper_path="data/papers/my_paper.pdf",
    num_variants=3
)

# Check results
print(f"Strategy created: {results['strategy_name']}")
print(f"Backtest sharpe: {results['base_backtest']['sharpe']}")
print(f"Variants tested: {len(results['variants'])}")
```

## Workflow Details

### Stage 1: Paper Analysis
- Extracts text from PDF
- Identifies strategy components (signals, universe, rebalancing)
- Classifies strategy type (momentum, value, statistical arbitrage, etc.)

### Stage 2: Testability Validation
- Checks if strategy has concrete trading rules
- Verifies data availability on QuantConnect
- Assesses implementation complexity
- Decision: proceed or skip

### Stage 3: Code Generation
- Generates QuantConnect algorithm class
- Implements universe selection (dynamic for equities)
- Creates alpha signal logic
- Sets up portfolio construction and execution
- Always uses minute resolution

### Stage 4: Compilation & Debugging
- Attempts compilation via QC API/MCP
- Analyzes compilation errors
- Automatically fixes common issues
- Retries up to max_compilation_attempts

### Stage 5: Backtest Execution
- Runs backtest for 2020-2026 period
- Monitors for runtime errors
- Validates trade count > 0
- If no trades: modifies parameters and retries

### Stage 6: Variant Generation
- Creates 3+ variants by:
  - Changing universe (e.g., different ETF constituents)
  - Adjusting alpha parameters (lookback periods, thresholds)
  - Modifying portfolio weights
- Tests each variant through stages 4-5

### Stage 7: Results Persistence
- Saves all backtests in JSON format
- Includes strategy code, parameters, and metrics
- Stores in `data/results/` with timestamps

## State Management

The agent automatically saves state at checkpoints, allowing for:
- Resuming after interruptions
- Debugging workflow stages
- Parallel processing of multiple papers
- Audit trail of all decisions

## QuantConnect MCP Integration

If QuantConnect MCP server is available, the agent will use it for:
- Code compilation checks
- Backtest submission
- Results retrieval

Otherwise, it falls back to the QuantConnect API.

## Output Format

Results are saved as JSON files in `data/results/`:

```json
{
  "paper_path": "data/papers/momentum.pdf",
  "paper_title": "Momentum Strategies in Equity Markets",
  "strategy_name": "momentum_equity_strategy",
  "is_testable": true,
  "base_backtest": {
    "code": "...",
    "parameters": {...},
    "results": {
      "total_return": 0.234,
      "sharpe_ratio": 1.45,
      "max_drawdown": -0.12,
      "num_trades": 1523
    }
  },
  "variants": [
    {
      "variant_name": "momentum_sp500",
      "changes": "Changed universe to S&P 500 constituents",
      "results": {...}
    }
  ],
  "timestamp": "2025-01-20T12:34:56"
}
```

## Requirements

- Python 3.9+
- Anthropic API access (Claude 4)
- QuantConnect account
- Sufficient API credits for backtesting

## License

MIT
