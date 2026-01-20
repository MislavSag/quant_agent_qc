"""Main entry point for the Quant Strategy Agent."""

import argparse
import asyncio
import logging
from pathlib import Path

from src.agents.orchestrator import QuantStrategyOrchestrator


logger = logging.getLogger(__name__)


async def process_single_paper(orchestrator: QuantStrategyOrchestrator, paper_path: str):
    """Process a single paper."""
    try:
        results = await orchestrator.process_paper(paper_path)

        print("\n" + "=" * 80)
        print("WORKFLOW COMPLETED")
        print("=" * 80)
        print(f"Paper: {results['paper_title']}")
        print(f"Strategy: {results['strategy_name']}")
        print(f"Type: {results['strategy_type']}")

        base = results['base_backtest']
        if base['results']:
            print(f"\nBase Strategy Results:")
            print(f"  Trades: {base['num_trades']}")
            print(f"  Sharpe Ratio: {base['results'].get('sharpe_ratio', 'N/A'):.2f}")
            print(f"  Total Return: {base['results'].get('total_return', 'N/A'):.2%}")
            print(f"  Max Drawdown: {base['results'].get('max_drawdown', 'N/A'):.2%}")

        if results['variants']:
            print(f"\nVariants Tested: {len(results['variants'])}")
            for v in results['variants']:
                print(f"  - {v['name']}: {v['num_trades']} trades")

        print("=" * 80 + "\n")

        return results

    except Exception as e:
        logger.error(f"Failed to process {paper_path}: {e}", exc_info=True)
        return None


async def process_directory(orchestrator: QuantStrategyOrchestrator, paper_dir: str):
    """Process all PDFs in a directory."""
    paper_dir = Path(paper_dir)

    if not paper_dir.exists():
        print(f"Error: Directory not found: {paper_dir}")
        return

    pdf_files = list(paper_dir.glob("*.pdf"))

    if not pdf_files:
        print(f"No PDF files found in {paper_dir}")
        return

    print(f"Found {len(pdf_files)} PDF files to process\n")

    results = []
    for pdf_file in pdf_files:
        print(f"\nProcessing: {pdf_file.name}")
        print("-" * 80)

        result = await process_single_paper(orchestrator, str(pdf_file))
        if result:
            results.append(result)

        print()

    # Summary
    print("\n" + "=" * 80)
    print("BATCH PROCESSING SUMMARY")
    print("=" * 80)
    print(f"Total papers: {len(pdf_files)}")
    print(f"Successfully processed: {len(results)}")
    print(f"Failed: {len(pdf_files) - len(results)}")
    print("=" * 80 + "\n")


async def resume_workflow(orchestrator: QuantStrategyOrchestrator, checkpoint_path: str):
    """Resume a workflow from a checkpoint."""
    import json

    with open(checkpoint_path, "r") as f:
        checkpoint_data = json.load(f)

    workflow_id = checkpoint_data["workflow_id"]
    paper_path = checkpoint_data["paper_path"]

    print(f"Resuming workflow: {workflow_id}")
    print(f"Paper: {paper_path}")
    print(f"Stage: {checkpoint_data['stage']}")
    print()

    results = await orchestrator.process_paper(
        paper_path=paper_path,
        resume_workflow_id=workflow_id
    )

    return results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Quant Strategy Research-to-Backtest Agent"
    )

    parser.add_argument(
        "--paper",
        type=str,
        help="Path to a single PDF paper"
    )

    parser.add_argument(
        "--paper-dir",
        type=str,
        help="Directory containing PDF papers"
    )

    parser.add_argument(
        "--resume",
        type=str,
        help="Path to checkpoint file to resume"
    )

    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to configuration file (default: config.yaml)"
    )

    args = parser.parse_args()

    # Validate arguments
    if not (args.paper or args.paper_dir or args.resume):
        parser.print_help()
        print("\nError: Must specify --paper, --paper-dir, or --resume")
        return 1

    # Initialize orchestrator
    try:
        orchestrator = QuantStrategyOrchestrator(config_path=args.config)
    except Exception as e:
        print(f"Failed to initialize orchestrator: {e}")
        return 1

    # Run appropriate workflow
    try:
        if args.resume:
            asyncio.run(resume_workflow(orchestrator, args.resume))

        elif args.paper:
            asyncio.run(process_single_paper(orchestrator, args.paper))

        elif args.paper_dir:
            asyncio.run(process_directory(orchestrator, args.paper_dir))

    except KeyboardInterrupt:
        print("\nInterrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
