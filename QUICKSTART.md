# Quick Start Guide

Get started with the Quant Strategy Agent in 5 minutes.

## 1. Installation

```bash
# Clone or navigate to the project
cd quant_agent

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## 2. Configuration

```bash
# Copy example config
cp config.example.yaml config.yaml

# Edit config.yaml with your API keys
# You need:
# - Anthropic API key
# - QuantConnect user ID and API token
```

Minimum configuration:

```yaml
anthropic:
  api_key: "sk-ant-..."  # Your Anthropic API key

quantconnect:
  user_id: "123456"      # Your QC user ID
  api_token: "abc..."    # Your QC API token
  use_mcp: false         # Set to true if using MCP server
```

## 3. Add a Research Paper

Place your PDF research paper in the `data/papers/` directory:

```bash
# Example
cp ~/Downloads/momentum_paper.pdf data/papers/
```

## 4. Run the Agent

### Process a single paper:

```bash
python main.py --paper data/papers/momentum_paper.pdf
```

### Process all papers in a directory:

```bash
python main.py --paper-dir data/papers/
```

### Resume from a checkpoint:

```bash
python main.py --resume data/state/checkpoints/checkpoint_20250120_123456.json
```

## 5. Check Results

Results are saved in `data/results/` as JSON files:

```bash
# View results
cat data/results/momentum_paper_20250120_123456_results.json
```

Example output:

```json
{
  "paper_title": "Momentum Strategies in Equity Markets",
  "strategy_name": "MomentumEquityStrategy",
  "base_backtest": {
    "results": {
      "sharpe_ratio": 1.45,
      "total_return": 0.234,
      "num_trades": 1523
    }
  },
  "variants": [...]
}
```

## Workflow Overview

The agent automatically:

1. **Reads** the PDF and extracts strategy information
2. **Validates** if it can be backtested
3. **Generates** QuantConnect algorithm code
4. **Compiles** and fixes any errors
5. **Runs** backtest (2020-2026)
6. **Validates** trades were generated
7. **Creates** 3 strategy variants
8. **Saves** all results in JSON

## Monitoring Progress

Watch the logs:

```bash
tail -f logs/agent.log
```

Check workflow state:

```bash
cat data/state/your_workflow_id.json
```

## Troubleshooting

### No config.yaml found
```bash
cp config.example.yaml config.yaml
# Edit config.yaml with your keys
```

### PDF extraction fails
Make sure at least one PDF library is installed:
```bash
pip install PyMuPDF  # Recommended
```

### QuantConnect API errors
- Verify your user ID and API token
- Check you have API credits
- Try setting `use_mcp: false` in config

### No trades generated
The agent will automatically try to fix this by:
- Relaxing signal thresholds
- Increasing universe size
- Adjusting parameters

## Advanced Usage

### Custom configuration:

```bash
python main.py --paper my_paper.pdf --config my_config.yaml
```

### Programmatic usage:

```python
import asyncio
from src.agents.orchestrator import QuantStrategyOrchestrator

async def main():
    orchestrator = QuantStrategyOrchestrator("config.yaml")
    results = await orchestrator.process_paper("data/papers/my_paper.pdf")
    print(f"Sharpe: {results['base_backtest']['results']['sharpe_ratio']}")

asyncio.run(main())
```

## Next Steps

- Read [README.md](README.md) for detailed documentation
- Customize prompts in `src/utils/prompts.py`
- Adjust strategy preferences in `config.yaml`
- Check `data/results/` for backtest performance

## Support

For issues or questions:
- Check logs in `logs/agent.log`
- Review workflow state in `data/state/`
- Examine the generated code in backtest results

Happy backtesting! 🚀
