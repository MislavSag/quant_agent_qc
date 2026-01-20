# Quick Reference Card

## Setup (First Time Only)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Copy config
cp config.example.yaml config.yaml

# 3. Edit config.yaml with your API keys
# - Anthropic API key
# - QuantConnect user_id and api_token
# - Set use_mcp: false (recommended)
```

## Basic Usage

```bash
# Single paper
python main.py --paper data/papers/my_paper.pdf

# All papers in directory
python main.py --paper-dir data/papers/

# Resume from checkpoint
python main.py --resume data/state/checkpoints/checkpoint.json
```

## Monitoring

```bash
# Watch logs
tail -f logs/agent.log

# Check state
cat data/state/*.json | grep stage

# View results
cat data/results/*_results.json
```

## Control Runtime

### In config.yaml:

```yaml
agent:
  max_workflow_time: 3600  # 1 hour (0 = unlimited)
  num_variants: 3          # Reduce to 1 for faster runs
```

### Quick Mode (15 min):

```yaml
agent:
  max_workflow_time: 900
  num_variants: 1
  max_compilation_attempts: 2

backtest:
  start_date: "2024-01-01"
  end_date: "2025-01-01"
```

### Command timeout:

```bash
# Linux/Mac
timeout 1800 python main.py --paper my_paper.pdf

# Windows (Ctrl+C to stop, then resume later)
```

## Configuration Quick Reference

```yaml
# Minimal config
anthropic:
  api_key: "sk-ant-..."

quantconnect:
  user_id: "123456"
  api_token: "abc..."
  use_mcp: false  # Recommended: use direct API

agent:
  max_workflow_time: 3600  # 1 hour
  num_variants: 3

backtest:
  start_date: "2020-01-01"
  end_date: "2026-01-01"
  resolution: "minute"
```

## Expected Runtime

| Configuration | Time |
|--------------|------|
| Full (3 variants, 2020-2026) | 20-30 min |
| Quick (1 variant, 2024-2025) | 10-15 min |
| Minimal (1 variant, 1 year) | 5-10 min |

## Common Commands

```bash
# Setup environment
python scripts/setup_environment.py

# Test installation
python scripts/test_installation.py

# Run examples
python examples/basic_usage.py

# View help
python main.py --help
```

## QuantConnect MCP Server

**Recommended**: Use direct API
```yaml
use_mcp: false
```

**If you want MCP support**: Let me know and I can add proper stdio integration for the official QC MCP server.

## Troubleshooting

```bash
# Check logs
cat logs/agent.log | grep ERROR

# Check state
cat data/state/*.json | python -m json.tool

# Test API keys
python scripts/test_installation.py
```

## Stop and Resume

```bash
# Stop: Press Ctrl+C

# Resume:
ls data/state/checkpoints/  # Find checkpoint
python main.py --resume data/state/checkpoints/checkpoint_*.json
```

## File Locations

- **Papers**: `data/papers/*.pdf`
- **State**: `data/state/*.json`
- **Results**: `data/results/*_results.json`
- **Logs**: `logs/agent.log`
- **Config**: `config.yaml`

## Getting Help

1. **FAQ**: [FAQ.md](FAQ.md)
2. **Detailed Answers**: [YOUR_QUESTIONS_ANSWERED.md](YOUR_QUESTIONS_ANSWERED.md)
3. **Getting Started**: [GETTING_STARTED.md](GETTING_STARTED.md)
4. **Full Docs**: [README.md](README.md)
5. **Logs**: `logs/agent.log`

---

## Cheat Sheet

```bash
# Full workflow
pip install -r requirements.txt
cp config.example.yaml config.yaml
# Edit config.yaml
python main.py --paper data/papers/my_paper.pdf

# Quick mode (fast testing)
# Set in config.yaml:
#   max_workflow_time: 900
#   num_variants: 1
#   start_date: "2024-01-01"

# Monitor progress
tail -f logs/agent.log

# Stop and resume
Ctrl+C  # Stop
python main.py --resume data/state/checkpoints/latest.json  # Resume
```
