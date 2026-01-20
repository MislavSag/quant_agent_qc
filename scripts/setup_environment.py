"""Setup script to initialize the environment."""

import os
import sys
from pathlib import Path


def create_directories():
    """Create necessary directories."""
    directories = [
        "data/papers",
        "data/state/checkpoints",
        "data/results",
        "logs",
        "examples"
    ]

    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {directory}")


def create_config_if_missing():
    """Create config.yaml from example if it doesn't exist."""
    config_path = Path("config.yaml")
    example_path = Path("config.example.yaml")

    if config_path.exists():
        print(f"✓ config.yaml already exists")
        return

    if not example_path.exists():
        print(f"✗ config.example.yaml not found")
        return

    # Copy example to config
    import shutil
    shutil.copy(example_path, config_path)
    print(f"✓ Created config.yaml from config.example.yaml")
    print(f"  → Please edit config.yaml with your API keys")


def check_dependencies():
    """Check if required packages are installed."""
    required = [
        "anthropic",
        "pyyaml",
        "pydantic",
        "requests"
    ]

    optional = [
        ("PyPDF2", "PDF reading"),
        ("pdfplumber", "PDF reading (alternative)"),
        ("fitz", "PDF reading (PyMuPDF, recommended)")
    ]

    print("\nChecking required dependencies...")

    missing_required = []
    for package in required:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - MISSING")
            missing_required.append(package)

    print("\nChecking optional dependencies...")

    missing_optional = []
    for package, purpose in optional:
        try:
            __import__(package)
            print(f"  ✓ {package} ({purpose})")
        except ImportError:
            print(f"  - {package} ({purpose}) - not installed")
            missing_optional.append(package)

    if missing_required:
        print(f"\n✗ Missing required packages: {', '.join(missing_required)}")
        print("  Run: pip install -r requirements.txt")
        return False

    if missing_optional:
        print(f"\n⚠ Optional packages not installed: {', '.join([p for p, _ in optional if p in missing_optional])}")
        print("  At least one PDF library is recommended")

    print("\n✓ All required dependencies installed")
    return True


def check_api_keys():
    """Check if API keys are configured."""
    import yaml

    config_path = Path("config.yaml")

    if not config_path.exists():
        print("\n✗ config.yaml not found")
        return False

    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)

        has_anthropic = bool(
            config.get("anthropic", {}).get("api_key") and
            config["anthropic"]["api_key"] != "your-anthropic-api-key-here"
        )

        has_qc = bool(
            config.get("quantconnect", {}).get("user_id") and
            config.get("quantconnect", {}).get("api_token") and
            config["quantconnect"]["user_id"] != "your-quantconnect-user-id"
        )

        print("\nAPI Keys Configuration:")
        print(f"  {'✓' if has_anthropic else '✗'} Anthropic API key")
        print(f"  {'✓' if has_qc else '✗'} QuantConnect credentials")

        if not (has_anthropic and has_qc):
            print("\n⚠ Please edit config.yaml with your API keys")
            return False

        return True

    except Exception as e:
        print(f"\n✗ Error reading config.yaml: {e}")
        return False


def main():
    """Main setup."""
    print("="*80)
    print("Quant Strategy Agent - Environment Setup")
    print("="*80 + "\n")

    # Create directories
    print("Creating directories...")
    create_directories()

    print("\nSetting up configuration...")
    create_config_if_missing()

    # Check dependencies
    deps_ok = check_dependencies()

    # Check API keys
    keys_ok = check_api_keys()

    # Summary
    print("\n" + "="*80)
    print("Setup Summary")
    print("="*80)

    if deps_ok and keys_ok:
        print("\n✓ Environment ready!")
        print("\nNext steps:")
        print("  1. Add PDF papers to data/papers/")
        print("  2. Run: python main.py --paper data/papers/your_paper.pdf")
        print("  3. Check results in data/results/")
    else:
        print("\n⚠ Setup incomplete")

        if not deps_ok:
            print("  → Install dependencies: pip install -r requirements.txt")

        if not keys_ok:
            print("  → Configure API keys in config.yaml")

    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    main()
