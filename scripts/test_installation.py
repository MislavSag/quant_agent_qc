"""Test script to verify installation and configuration."""

import sys
from pathlib import Path


def test_imports():
    """Test if all modules can be imported."""
    print("\nTesting module imports...")

    modules = [
        ("src.utils.config", "Configuration"),
        ("src.harness.state_manager", "State Manager"),
        ("src.integrations.pdf_reader", "PDF Reader"),
        ("src.integrations.quantconnect", "QuantConnect Client"),
        ("src.agents.pdf_analyzer", "PDF Analyzer"),
        ("src.agents.strategy_validator", "Strategy Validator"),
        ("src.agents.code_generator", "Code Generator"),
        ("src.agents.debugger", "Debugger"),
        ("src.agents.backtest_runner", "Backtest Runner"),
        ("src.agents.variant_generator", "Variant Generator"),
        ("src.agents.orchestrator", "Orchestrator"),
    ]

    failed = []

    for module, name in modules:
        try:
            __import__(module)
            print(f"  ✓ {name}")
        except Exception as e:
            print(f"  ✗ {name}: {e}")
            failed.append((name, str(e)))

    return len(failed) == 0, failed


def test_config():
    """Test configuration loading."""
    print("\nTesting configuration...")

    try:
        from src.utils.config import load_config

        config = load_config()
        print(f"  ✓ Configuration loaded")
        print(f"    - Model: {config.anthropic.model}")
        print(f"    - Backtest period: {config.backtest.start_date} to {config.backtest.end_date}")

        # Check if keys are set
        has_api_key = (
            config.anthropic.api_key and
            config.anthropic.api_key != "your-anthropic-api-key-here"
        )

        if has_api_key:
            print(f"    - Anthropic API key: configured")
        else:
            print(f"    - Anthropic API key: NOT CONFIGURED")

        return True, None

    except Exception as e:
        print(f"  ✗ Configuration error: {e}")
        return False, str(e)


def test_pdf_reader():
    """Test PDF reading capabilities."""
    print("\nTesting PDF reader...")

    try:
        from src.integrations.pdf_reader import PDFReader

        reader = PDFReader()
        print(f"  ✓ PDF Reader initialized")
        print(f"    - Available methods: {', '.join(reader.available_methods)}")

        return True, None

    except Exception as e:
        print(f"  ✗ PDF Reader error: {e}")
        return False, str(e)


def test_state_manager():
    """Test state management."""
    print("\nTesting state manager...")

    try:
        from src.harness.state_manager import StateManager, WorkflowStage

        manager = StateManager("data/state")
        print(f"  ✓ State Manager initialized")

        # Create test workflow
        state = manager.create_workflow("test_paper.pdf")
        print(f"    - Created test workflow: {state.workflow_id}")

        # Save and load
        manager.save_state(state)
        loaded = manager.load_state(state.workflow_id)

        if loaded:
            print(f"    - State persistence: working")
        else:
            print(f"    - State persistence: FAILED")
            return False, "Could not load saved state"

        # Cleanup
        import os
        state_file = Path("data/state") / f"{state.workflow_id}.json"
        if state_file.exists():
            os.remove(state_file)

        return True, None

    except Exception as e:
        print(f"  ✗ State Manager error: {e}")
        return False, str(e)


def test_anthropic_client():
    """Test Anthropic API connection."""
    print("\nTesting Anthropic API...")

    try:
        from anthropic import Anthropic
        from src.utils.config import load_config

        config = load_config()

        if not config.anthropic.api_key or config.anthropic.api_key == "your-anthropic-api-key-here":
            print(f"  - Skipped: API key not configured")
            return True, None

        client = Anthropic(api_key=config.anthropic.api_key)
        print(f"  ✓ Anthropic client initialized")

        # Try a simple API call
        try:
            message = client.messages.create(
                model="claude-3-haiku-20240307",  # Use cheaper model for test
                max_tokens=100,
                messages=[{"role": "user", "content": "Say 'test successful' and nothing else."}]
            )

            response = message.content[0].text
            print(f"    - API test: {response[:50]}")
            return True, None

        except Exception as e:
            print(f"  ⚠ API call failed: {e}")
            print(f"    - Client initialized but API call failed")
            print(f"    - Check your API key and credits")
            return False, str(e)

    except Exception as e:
        print(f"  ✗ Anthropic client error: {e}")
        return False, str(e)


def test_directory_structure():
    """Test if all necessary directories exist."""
    print("\nTesting directory structure...")

    required_dirs = [
        "data/papers",
        "data/state",
        "data/results",
        "logs",
        "src/agents",
        "src/harness",
        "src/integrations",
        "src/utils"
    ]

    missing = []

    for directory in required_dirs:
        path = Path(directory)
        if path.exists():
            print(f"  ✓ {directory}")
        else:
            print(f"  ✗ {directory} - missing")
            missing.append(directory)

    if missing:
        print(f"\n  Run: python scripts/setup_environment.py")
        return False, f"Missing directories: {', '.join(missing)}"

    return True, None


def main():
    """Run all tests."""
    print("="*80)
    print("Quant Strategy Agent - Installation Test")
    print("="*80)

    tests = [
        ("Directory Structure", test_directory_structure),
        ("Module Imports", test_imports),
        ("Configuration", test_config),
        ("PDF Reader", test_pdf_reader),
        ("State Manager", test_state_manager),
        ("Anthropic API", test_anthropic_client),
    ]

    results = []

    for name, test_func in tests:
        try:
            success, error = test_func()
            results.append((name, success, error))
        except Exception as e:
            print(f"\n✗ Test '{name}' crashed: {e}")
            results.append((name, False, str(e)))

    # Summary
    print("\n" + "="*80)
    print("Test Summary")
    print("="*80 + "\n")

    passed = sum(1 for _, success, _ in results if success)
    total = len(results)

    for name, success, error in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {name}")
        if error:
            print(f"  └─ {error}")

    print(f"\nPassed: {passed}/{total}")

    if passed == total:
        print("\n✓ All tests passed!")
        print("\nYour installation is ready to use.")
        print("\nNext steps:")
        print("  1. Add a PDF paper to data/papers/")
        print("  2. Run: python main.py --paper data/papers/your_paper.pdf")
        return 0
    else:
        print("\n✗ Some tests failed")
        print("\nPlease fix the issues above before using the agent.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
