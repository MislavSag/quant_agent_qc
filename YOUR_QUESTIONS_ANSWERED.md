# Your Questions Answered

## Question 1: Can I control for how long the agent will run?

### Short Answer: YES - Multiple ways to control runtime

### Method 1: Configuration File (Recommended)

Edit `config.yaml`:

```yaml
agent:
  # NEW: Global workflow timeout
  max_workflow_time: 3600  # 1 hour max (0 = unlimited)

  # Reduce these for faster runs
  max_compilation_attempts: 2  # Fewer retry attempts
  max_backtest_attempts: 1     # No retries on backtest
  num_variants: 1              # Just 1 variant instead of 3
```

### Method 2: Shorter Backtest Period

```yaml
backtest:
  # Shorter period = faster backtests
  start_date: "2024-01-01"
  end_date: "2025-01-01"
```

### Method 3: Command-Line Timeout

**Linux/Mac:**
```bash
timeout 1800 python main.py --paper my_paper.pdf  # 30 min timeout
```

**Windows PowerShell:**
```powershell
$timeout = 1800  # 30 minutes
$job = Start-Job -ScriptBlock { python main.py --paper my_paper.pdf }
Wait-Job $job -Timeout $timeout
Stop-Job $job
```

### Expected Runtime Breakdown

For a typical paper:

| Stage | Time |
|-------|------|
| PDF Analysis | 30 sec |
| Validation | 15 sec |
| Code Generation | 60 sec |
| Compilation | 30 sec |
| Base Backtest | 5 min |
| Variant 1 Backtest | 5 min |
| Variant 2 Backtest | 5 min |
| Variant 3 Backtest | 5 min |
| **Total** | **~20-25 min** |

### Quick Mode (10-15 minutes)

Use this configuration for faster testing:

```yaml
agent:
  max_workflow_time: 900  # 15 min max
  max_compilation_attempts: 2
  max_backtest_attempts: 1
  max_no_trade_retries: 0
  num_variants: 1  # Just 1 variant

backtest:
  start_date: "2024-01-01"
  end_date: "2025-01-01"
```

---

## Question 2: Can't you just use the existing QuantConnect MCP server?

### Short Answer: YES - But for now, use direct API (simpler)

### Current Situation

You're absolutely right! There is an official QuantConnect MCP server. However, there are two approaches:

#### Option A: Direct API (Current - Works Now) ✅ RECOMMENDED

```yaml
# config.yaml
quantconnect:
  user_id: "your-id"
  api_token: "your-token"
  use_mcp: false  # Use direct QuantConnect API
```

**Pros:**
- ✅ Works immediately
- ✅ No additional setup needed
- ✅ Fully implemented and tested
- ✅ Straightforward

**Cons:**
- Slightly more API calls to QuantConnect

#### Option B: MCP Server (Future Enhancement)

The official QuantConnect MCP server uses **stdio protocol**, not HTTP. My current code assumes HTTP-based MCP.

To properly support it, I would need to:
1. Install MCP SDK for Python
2. Create stdio transport integration
3. Handle MCP protocol properly

```yaml
# Future configuration
quantconnect:
  use_mcp: true
  mcp_type: "stdio"  # Official QC MCP uses stdio
  mcp_command: "npx"
  mcp_args: ["-y", "@quantconnect/mcp-server"]
```

### My Recommendation

**For immediate use**: Set `use_mcp: false` and use the direct API

**Why:**
1. It's fully implemented and tested
2. Works immediately with no additional setup
3. The direct API is reliable and well-documented
4. You can start processing papers right away

**Future:** If you really want to use your local MCP server, I can add proper stdio MCP support. Just let me know!

### What About Your Local MCP Server?

If you have the QuantConnect MCP server installed and want to use it:

**Option 1 (Recommended)**: Just use direct API for now
- Set `use_mcp: false` in config
- The agent will work perfectly

**Option 2**: I can add proper MCP stdio integration
- This requires additional code
- But would let you use your local server
- Would you like me to implement this?

---

## Summary & Quick Start

### To Get Started Right Now:

1. **Edit config.yaml:**

```yaml
anthropic:
  api_key: "your-anthropic-key"

quantconnect:
  user_id: "your-qc-id"
  api_token: "your-qc-token"
  use_mcp: false  # Use direct API (simple and works)

agent:
  max_workflow_time: 3600  # 1 hour timeout
  num_variants: 3  # Or reduce to 1 for faster runs

backtest:
  start_date: "2020-01-01"  # Or "2024-01-01" for faster
  end_date: "2026-01-01"
```

2. **Run:**

```bash
python main.py --paper data/papers/your_paper.pdf
```

3. **Monitor:**

```bash
# Watch progress
tail -f logs/agent.log

# Check if it's taking too long
# Just press Ctrl+C to stop (it will save state and you can resume)
```

### Want Faster Runs?

Use this "quick mode" config:

```yaml
agent:
  max_workflow_time: 900  # 15 minutes
  num_variants: 1
  max_compilation_attempts: 2
  max_backtest_attempts: 1

backtest:
  start_date: "2024-01-01"
  end_date: "2025-01-01"
```

---

## Additional Notes

### Can I Resume if Timeout?

**YES!** If the agent times out or you stop it:

```bash
# Find checkpoint
ls data/state/checkpoints/

# Resume
python main.py --resume data/state/checkpoints/latest.json
```

### What if I want to use my MCP server?

Let me know and I can:
1. Add proper MCP stdio transport support
2. Create integration with your local server
3. Test it with your setup

For now, the direct API is the simplest path forward.

---

## Need More Help?

See also:
- [FAQ.md](FAQ.md) - More detailed FAQ
- [GETTING_STARTED.md](GETTING_STARTED.md) - Setup guide
- [README.md](README.md) - Full documentation
