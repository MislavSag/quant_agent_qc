# Getting Started with Quant Strategy Agent

Complete step-by-step guide to get your agent up and running.

## Prerequisites

Before you begin, ensure you have:

1. **Python 3.9 or higher**
   ```bash
   python --version  # Should be 3.9+
   ```

2. **Anthropic API Key**
   - Sign up at [Anthropic Console](https://console.anthropic.com/)
   - Create an API key
   - Have some credits available

3. **QuantConnect Account**
   - Sign up at [QuantConnect](https://www.quantconnect.com/)
   - Get your User ID and API Token from [Account Settings](https://www.quantconnect.com/account)

4. **Research Papers** (PDFs)
   - Papers about quantitative trading strategies
   - From arXiv, SSRN, academic journals, etc.

## Installation Steps

### Step 1: Clone/Download Project

If you have this project:
```bash
cd quant_agent
```

### Step 2: Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- anthropic (Claude API)
- PyMuPDF (PDF reading)
- pydantic (configuration)
- requests (HTTP client)
- And other dependencies

**Expected output:**
```
Successfully installed anthropic-0.40.0 PyMuPDF-1.23.0 ...
```

### Step 4: Setup Environment

Run the setup script:
```bash
python scripts/setup_environment.py
```

This will:
- Create necessary directories
- Copy config.example.yaml to config.yaml
- Check dependencies

**Expected output:**
```
✓ Created directory: data/papers
✓ Created directory: data/state
✓ Created config.yaml from config.example.yaml
```

### Step 5: Configure API Keys

Edit `config.yaml` with your API credentials:

```bash
# Windows
notepad config.yaml

# Linux/Mac
nano config.yaml
# or
vim config.yaml
```

**Minimal configuration:**

```yaml
anthropic:
  api_key: "sk-ant-api03-..."  # Your Anthropic API key
  model: "claude-sonnet-4-5-20250929"

quantconnect:
  user_id: "123456"              # Your QC user ID
  api_token: "abc123..."         # Your QC API token
  use_mcp: false                 # Set to true if using MCP server

backtest:
  start_date: "2020-01-01"
  end_date: "2026-01-01"
  resolution: "minute"
  initial_capital: 100000
```

**Save and close** the file.

### Step 6: Test Installation

Run the test script:
```bash
python scripts/test_installation.py
```

**Expected output:**
```
Testing directory structure...
  ✓ data/papers
  ✓ data/state
  ...

Testing module imports...
  ✓ Configuration
  ✓ PDF Reader
  ...

✓ All tests passed!
```

If any tests fail, fix the issues before continuing.

## Your First Run

### Step 1: Add a Paper

Place a PDF research paper in `data/papers/`:

```bash
# Example: Download a paper from arXiv
# Then copy it:
cp ~/Downloads/momentum_paper.pdf data/papers/
```

**Good papers to try:**
- Momentum strategies
- Value investing
- Low volatility anomalies
- Factor investing
- Mean reversion strategies

**Papers to avoid (for now):**
- Purely theoretical papers
- Papers requiring proprietary data
- Complex derivatives pricing

### Step 2: Run the Agent

```bash
python main.py --paper data/papers/momentum_paper.pdf
```

**What happens:**

1. Agent reads the PDF
2. Analyzes the strategy
3. Checks if it's testable
4. Generates QuantConnect code
5. Compiles the code
6. Runs backtest (2020-2026)
7. Creates 3 variants
8. Saves results

**Expected timeline:**
- PDF analysis: ~30 seconds
- Code generation: ~1 minute
- Backtest: 2-5 minutes per strategy
- Total: ~10-15 minutes

### Step 3: Monitor Progress

**Watch logs in real-time:**
```bash
# In a separate terminal
tail -f logs/agent.log
```

**Check workflow state:**
```bash
# Find your workflow
ls data/state/

# View state
cat data/state/momentum_paper_20250120_*.json
```

### Step 4: View Results

Results are saved in `data/results/`:

```bash
# List results
ls data/results/

# View results (pretty print)
cat data/results/momentum_paper_*_results.json | python -m json.tool
```

**Example output:**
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

## Common Workflows

### Batch Processing

Process all papers in a directory:

```bash
python main.py --paper-dir data/papers/
```

### Resume from Checkpoint

If the agent is interrupted:

```bash
# Find latest checkpoint
ls data/state/checkpoints/

# Resume
python main.py --resume data/state/checkpoints/checkpoint_*.json
```

### Custom Configuration

Use a different config file:

```bash
python main.py --paper my_paper.pdf --config my_config.yaml
```

## Understanding Results

### Base Backtest

The main strategy from the paper:
- **code**: Full QuantConnect algorithm
- **parameters**: Extracted parameters
- **results**: Performance metrics
  - `sharpe_ratio`: Risk-adjusted return
  - `total_return`: Total percentage return
  - `max_drawdown`: Maximum decline
  - `num_trades`: Number of trades executed

### Variants

Three modified versions:
1. **Universe variant**: Different stock selection
2. **Parameter variant**: Modified lookback/threshold
3. **Portfolio variant**: Different position sizing

## Troubleshooting

### Problem: "No PDF libraries available"

**Solution:**
```bash
pip install PyMuPDF
```

### Problem: "Anthropic API key not configured"

**Solution:**
1. Check `config.yaml`
2. Ensure `api_key` is set
3. Verify key starts with `sk-ant-`

### Problem: "QuantConnect API errors"

**Solutions:**
1. Verify user ID and API token
2. Check you have backtest credits
3. Try `use_mcp: false` in config

### Problem: "Compilation failed"

**What happens:**
- Agent automatically tries to fix (up to 5 attempts)
- If it can't fix, check logs for details
- Strategy may be too complex

### Problem: "No trades generated"

**What happens:**
- Agent automatically relaxes constraints
- Retries with looser parameters
- If still no trades, strategy may not be suitable

### Problem: "PDF extraction failed"

**Solutions:**
1. Try different PDF library
2. Check PDF isn't corrupted
3. Ensure PDF has extractable text (not just images)

## Advanced Usage

### Programmatic API

```python
import asyncio
from src.agents.orchestrator import QuantStrategyOrchestrator

async def main():
    orchestrator = QuantStrategyOrchestrator("config.yaml")

    results = await orchestrator.process_paper(
        "data/papers/my_paper.pdf"
    )

    print(f"Strategy: {results['strategy_name']}")
    print(f"Sharpe: {results['base_backtest']['results']['sharpe_ratio']}")

asyncio.run(main())
```

### Custom Prompts

Edit `src/utils/prompts.py` to customize how the agent analyzes papers and generates code.

### Configuration Tuning

Adjust in `config.yaml`:
- `agent.num_variants`: Number of variants (default: 3)
- `agent.max_compilation_attempts`: Compilation retries (default: 5)
- `strategy_preferences.equity.universe_size`: Universe size (default: 500)

## Next Steps

### Learn More
1. Read [README.md](README.md) - Full documentation
2. Review [ARCHITECTURE.md](ARCHITECTURE.md) - How it works
3. Study [examples/basic_usage.py](examples/basic_usage.py) - Code examples

### Try Examples
```bash
python examples/basic_usage.py
```

### Explore Code
- `src/agents/orchestrator.py` - Main workflow
- `src/agents/code_generator.py` - Code generation
- `src/utils/prompts.py` - Agent prompts

### Customize
1. Add your own strategy types
2. Modify prompts for better code
3. Adjust backtest parameters
4. Create custom variants

## Getting Help

### Check Logs
```bash
tail -f logs/agent.log
```

### Inspect State
```bash
cat data/state/{workflow_id}.json | python -m json.tool
```

### Common Issues
1. **Out of memory**: Use smaller PDFs or reduce universe size
2. **API rate limits**: Add delays between papers
3. **No trades**: Strategy may be too conservative

## Tips for Success

1. **Start simple**: Try basic momentum/value papers first
2. **Check logs**: Monitor progress in real-time
3. **Verify results**: Always review generated code
4. **Use checkpoints**: Resume if interrupted
5. **Batch process**: Run multiple papers overnight

## Example Papers to Try

### Good Starting Papers
- "Momentum Strategies in Stock Markets"
- "Value Investing: The Graham and Dodd Approach"
- "Low Volatility Anomaly"
- "Size and Value Premium"

### Where to Find Papers
- [arXiv.org](https://arxiv.org/) - Search "quantitative trading"
- [SSRN](https://www.ssrn.com/) - Finance research
- Academic journals
- Industry blogs (QuantPedia, etc.)

## Success Checklist

Before your first run:
- [ ] Python 3.9+ installed
- [ ] Virtual environment activated
- [ ] Dependencies installed
- [ ] config.yaml configured with API keys
- [ ] Test script passes
- [ ] At least one PDF paper in data/papers/

Ready to go? 🚀

```bash
python main.py --paper data/papers/your_paper.pdf
```

---

**Questions?**
- Check the logs: `logs/agent.log`
- Review documentation: `README.md`
- Inspect state: `data/state/*.json`

Happy backtesting!
