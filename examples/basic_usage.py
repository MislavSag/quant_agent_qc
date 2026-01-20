"""
Basic usage examples for the Quant Strategy Agent.

This script demonstrates how to use the agent programmatically.
"""

import asyncio
import json
from pathlib import Path

from src.agents.orchestrator import QuantStrategyOrchestrator


async def example_1_process_single_paper():
    """Example 1: Process a single research paper."""

    print("\n" + "="*80)
    print("Example 1: Process Single Paper")
    print("="*80 + "\n")

    # Initialize orchestrator
    orchestrator = QuantStrategyOrchestrator(config_path="config.yaml")

    # Process paper
    paper_path = "data/papers/my_momentum_paper.pdf"

    results = await orchestrator.process_paper(paper_path)

    # Print results
    print(f"Paper: {results['paper_title']}")
    print(f"Strategy: {results['strategy_name']}")

    if results['base_backtest']['results']:
        print(f"\nBacktest Results:")
        print(f"  Sharpe Ratio: {results['base_backtest']['results']['sharpe_ratio']:.2f}")
        print(f"  Total Return: {results['base_backtest']['results']['total_return']:.2%}")
        print(f"  Number of Trades: {results['base_backtest']['num_trades']}")

    print(f"\nVariants Tested: {len(results['variants'])}")


async def example_2_batch_processing():
    """Example 2: Batch process multiple papers."""

    print("\n" + "="*80)
    print("Example 2: Batch Processing")
    print("="*80 + "\n")

    orchestrator = QuantStrategyOrchestrator()

    papers_dir = Path("data/papers")
    papers = list(papers_dir.glob("*.pdf"))

    results_summary = []

    for paper in papers:
        print(f"\nProcessing: {paper.name}")

        try:
            results = await orchestrator.process_paper(str(paper))

            results_summary.append({
                "paper": paper.name,
                "strategy": results['strategy_name'],
                "success": True,
                "sharpe": results['base_backtest']['results']['sharpe_ratio']
                         if results['base_backtest']['results'] else None
            })

        except Exception as e:
            print(f"Failed: {e}")
            results_summary.append({
                "paper": paper.name,
                "success": False,
                "error": str(e)
            })

    # Print summary
    print("\n" + "="*80)
    print("BATCH SUMMARY")
    print("="*80)

    for item in results_summary:
        if item['success']:
            print(f"✓ {item['paper']}: Sharpe={item['sharpe']:.2f}")
        else:
            print(f"✗ {item['paper']}: {item['error']}")


async def example_3_resume_workflow():
    """Example 3: Resume a workflow from checkpoint."""

    print("\n" + "="*80)
    print("Example 3: Resume Workflow")
    print("="*80 + "\n")

    orchestrator = QuantStrategyOrchestrator()

    # Find latest checkpoint
    checkpoints_dir = Path("data/state/checkpoints")

    if not checkpoints_dir.exists():
        print("No checkpoints found")
        return

    checkpoints = sorted(checkpoints_dir.glob("*.json"))

    if not checkpoints:
        print("No checkpoints found")
        return

    latest_checkpoint = checkpoints[-1]
    print(f"Resuming from: {latest_checkpoint.name}\n")

    # Load checkpoint to get workflow ID
    with open(latest_checkpoint) as f:
        checkpoint_data = json.load(f)

    workflow_id = checkpoint_data["workflow_id"]
    paper_path = checkpoint_data["paper_path"]

    # Resume
    results = await orchestrator.process_paper(
        paper_path=paper_path,
        resume_workflow_id=workflow_id
    )

    print(f"Resumed and completed: {results['strategy_name']}")


async def example_4_custom_configuration():
    """Example 4: Use custom configuration."""

    print("\n" + "="*80)
    print("Example 4: Custom Configuration")
    print("="*80 + "\n")

    from src.utils.config import Config

    # Load and modify config
    config = Config.from_yaml("config.yaml")

    # Customize settings
    config.agent.num_variants = 5  # Generate 5 variants instead of 3
    config.backtest.start_date = "2022-01-01"  # Different date range
    config.strategy_preferences.equity["universe_size"] = 1000  # Larger universe

    print(f"Custom settings:")
    print(f"  Variants: {config.agent.num_variants}")
    print(f"  Start date: {config.backtest.start_date}")
    print(f"  Universe size: {config.strategy_preferences.equity['universe_size']}")

    # Note: To use custom config with orchestrator, you'd need to
    # modify the orchestrator to accept a Config object instead of path


async def example_5_analyze_results():
    """Example 5: Analyze saved results."""

    print("\n" + "="*80)
    print("Example 5: Analyze Results")
    print("="*80 + "\n")

    results_dir = Path("data/results")

    if not results_dir.exists():
        print("No results found")
        return

    results_files = list(results_dir.glob("*_results.json"))

    if not results_files:
        print("No results found")
        return

    print(f"Found {len(results_files)} result files\n")

    # Analyze all results
    all_results = []

    for results_file in results_files:
        with open(results_file) as f:
            data = json.load(f)
            all_results.append(data)

    # Find best strategy
    valid_results = [
        r for r in all_results
        if r['base_backtest']['results'] is not None
    ]

    if not valid_results:
        print("No valid results")
        return

    best_strategy = max(
        valid_results,
        key=lambda r: r['base_backtest']['results']['sharpe_ratio']
    )

    print("Best Strategy:")
    print(f"  Paper: {best_strategy['paper_title']}")
    print(f"  Strategy: {best_strategy['strategy_name']}")
    print(f"  Sharpe: {best_strategy['base_backtest']['results']['sharpe_ratio']:.2f}")
    print(f"  Return: {best_strategy['base_backtest']['results']['total_return']:.2%}")

    # Average performance
    avg_sharpe = sum(
        r['base_backtest']['results']['sharpe_ratio']
        for r in valid_results
    ) / len(valid_results)

    print(f"\nAverage Sharpe Ratio: {avg_sharpe:.2f}")
    print(f"Total Strategies: {len(valid_results)}")


async def main():
    """Run all examples."""

    # Note: You can run individual examples by commenting out others

    try:
        # await example_1_process_single_paper()
        # await example_2_batch_processing()
        # await example_3_resume_workflow()
        # await example_4_custom_configuration()
        await example_5_analyze_results()

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("\n" + "="*80)
    print("Quant Strategy Agent - Usage Examples")
    print("="*80)

    asyncio.run(main())

    print("\n" + "="*80)
    print("Examples Complete")
    print("="*80 + "\n")
