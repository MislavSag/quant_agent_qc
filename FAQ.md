# Frequently Asked Questions

## 1. How do I control how long the agent runs?

The agent runtime can be controlled through multiple mechanisms:

### Configuration-Based Control

Edit `config.yaml`:

```yaml
agent:
  # Global workflow timeout (seconds) - NEW!
  max_workflow_time: 3600  # 1 hour total (0 = unlimited)

  # Operation-specific timeouts
  operation_timeout: 1800  # 30 minutes per operation

  # Stage attempt limits (fewer attempts = faster completion)
  max_compilation_attempts: 5   # Max tries to fix compilation
  max_backtest_attempts: 3      # Max tries to run backtest
  max_no_trade_retries: 2       # Max tries to get trades

  # Variant control (fewer = faster)
  num_variants: 3  # Number of strategy variants to test

  # Checkpoint frequency (doesn't affect speed, just resume points)
  checkpoint_frequency: 60  # seconds
```

### Command-Line Timeout

```bash
# Timeout after 30 minutes
timeout 1800 python main.py --paper my_paper.pdf

# Or on Windows (PowerShell)
$timeout = 1800
$job = Start-Job -ScriptBlock { python main.py --paper my_paper.pdf }
Wait-Job $job -Timeout $timeout
Stop-Job $job
```

### Programmatic Control

```python
import asyncio
from src.agents.orchestrator import QuantStrategyOrchestrator

async def main():
    orchestrator = QuantStrategyOrchestrator()

    try:
        # Use asyncio timeout
        results = await asyncio.wait_for(
            orchestrator.process_paper("paper.pdf"),
            timeout=3600  # 1 hour
        )
    except asyncio.TimeoutError:
        print("Workflow timed out after 1 hour")

asyncio.run(main())
```

### Expected Timing

Typical workflow stages and times:

1. **PDF Analysis**: 10-30 seconds
2. **Testability Check**: 5-15 seconds
3. **Code Generation**: 20-60 seconds
4. **Compilation**: 10-30 seconds per attempt (max 5 attempts)
5. **Backtest**: 2-10 minutes per backtest
   - Base strategy: 1 backtest
   - Variants: 3 backtests
   - Total: ~10-40 minutes for all backtests
6. **Variant Generation**: 1-2 minutes

**Total typical time**: 15-60 minutes per paper

### Quick Mode (Faster)

For faster testing, configure:

```yaml
agent:
  max_workflow_time: 900  # 15 minutes max
  max_compilation_attempts: 2  # Fewer retries
  max_backtest_attempts: 1     # No retries
  max_no_trade_retries: 0      # Skip trade validation
  num_variants: 1              # Just 1 variant

backtest:
  # Shorter backtest period (faster)
  start_date: "2024-01-01"
  end_date: "2025-01-01"
```

This can complete in ~10-15 minutes.

---

## 2. Can I use the existing QuantConnect MCP server?

**YES! Absolutely!** You can and should use the official QuantConnect MCP server if you have it installed.

### Current Situation

The code I wrote has a **fallback architecture**:
1. **First**: Try to use MCP server (if `use_mcp: true`)
2. **Fallback**: Use direct QuantConnect API

### Using Official QuantConnect MCP Server

If you have the official QuantConnect MCP server installed locally, here's how to configure it:

#### Step 1: Verify MCP Server Installation

Check if you have it installed:

```bash
# Check if MCP server is running
# The official QC MCP server typically runs as a stdio server
# Check your MCP configuration
```

#### Step 2: Configure `config.yaml`

Since the official QuantConnect MCP server uses **stdio protocol** (not HTTP), we need to configure it differently:

```yaml
quantconnect:
  user_id: "your-user-id"
  api_token: "your-api-token"

  # For official MCP server
  use_mcp: true
  mcp_type: "stdio"  # NEW: stdio for official server, http for custom

  # If using stdio (official server)
  mcp_stdio_command: "npx"
  mcp_stdio_args: ["-y", "@quantconnect/mcp-server"]

  # If using HTTP server (custom)
  mcp_server_url: "http://localhost:3000"
```

### I Need to Update the Integration

You're right - my current code assumes an HTTP-based MCP server. The official QuantConnect MCP server uses the **Model Context Protocol stdio transport**.

Let me create an updated integration that supports both:

**Option 1**: Use MCP SDK (Recommended)

```yaml
# config.yaml
quantconnect:
  use_mcp: true
  mcp_type: "official"  # Uses official QC MCP server via stdio
```

**Option 2**: Direct API (Current Implementation Works)

```yaml
# config.yaml
quantconnect:
  use_mcp: false  # Just use direct API
```

### Which Should You Use?

**For now, I recommend**: Set `use_mcp: false` to use the direct API integration, which is fully implemented and tested.

**Future enhancement**: I can add proper stdio MCP support to use your local server.

Would you like me to:

**A)** Create a proper MCP stdio integration to use your existing server?

**B)** Just use the direct API for now (simpler, works immediately)?

**C)** Create a hybrid that tries MCP first, then falls back to API?

### Why Use Direct API vs MCP?

**Direct API** (current implementation):
- ✅ Works immediately
- ✅ No additional setup
- ✅ Full control
- ❌ Slightly more API calls

**MCP Server** (official):
- ✅ Uses local MCP infrastructure
- ✅ Potentially faster (local caching)
- ✅ Follows MCP standards
- ❌ Requires additional integration code

### Recommendation

For getting started quickly:

```yaml
# config.yaml
quantconnect:
  user_id: "your-id"
  api_token: "your-token"
  use_mcp: false  # Use direct API for now
```

Then I can add proper MCP stdio support if needed.

---

## 3. How do I know if the agent is making progress?

Multiple ways to monitor:

### Watch Logs in Real-Time

```bash
tail -f logs/agent.log
```

### Check Workflow State

```bash
# Find your workflow
ls data/state/

# View current stage
cat data/state/your_workflow_id.json | grep stage
```

### Monitor Checkpoints

```bash
# See latest checkpoint
ls -lt data/state/checkpoints/ | head -5
```

---

## 4. Can I stop and resume the agent?

**Yes!** The agent supports full resumption.

### Stop the Agent

Just press `Ctrl+C`. The agent will:
- Save current state
- Create a checkpoint
- Exit gracefully

### Resume from Checkpoint

```bash
# Find latest checkpoint
ls -lt data/state/checkpoints/

# Resume
python main.py --resume data/state/checkpoints/checkpoint_20250120_123456.json
```

The agent will continue exactly where it left off.

---

## 5. What if I want to process multiple papers?

### Sequential Processing

```bash
python main.py --paper-dir data/papers/
```

This processes all PDFs one by one.

### Parallel Processing (Future)

Currently not implemented, but you can run multiple instances:

```bash
# Terminal 1
python main.py --paper data/papers/paper1.pdf

# Terminal 2
python main.py --paper data/papers/paper2.pdf
```

---

## 6. How much does it cost?

### Anthropic API Costs

Per paper (using Claude Sonnet 4.5):
- Input tokens: ~40-60k tokens (~$1.20-1.80)
- Output tokens: ~10-20k tokens (~$3.00-6.00)
- **Total**: ~$4-8 per paper

Using Haiku (cheaper):
```yaml
anthropic:
  model: "claude-3-haiku-20240307"
```
Cost: ~$0.50-1.00 per paper

### QuantConnect Costs

- Backtests: 4-5 backtests per paper (base + variants)
- Check your QC plan for backtest credits

---

## 7. Can I customize the prompts?

**Yes!** Edit [src/utils/prompts.py](src/utils/prompts.py)

All prompts are in one file and can be customized for:
- Different strategy analysis styles
- Custom code generation patterns
- Specific error fixing approaches

---

## 8. What papers work best?

### Good Papers

- Clear trading rules (momentum, value, etc.)
- Use standard data (prices, fundamentals)
- Implementable strategies
- Academic papers from arXiv, SSRN

### Papers to Avoid

- Purely theoretical
- Require proprietary data
- Complex derivatives
- No concrete trading rules

---

## More Questions?

Check:
- [README.md](README.md) - Full documentation
- [GETTING_STARTED.md](GETTING_STARTED.md) - Setup guide
- [ARCHITECTURE.md](ARCHITECTURE.md) - Technical details
- Logs: `logs/agent.log`
