"""QuantConnect LEAN CLI integration.

This module uses the LEAN CLI to run backtests on QuantConnect cloud
without consuming API credits.

Installation:
    pip install lean
    lean login

Documentation:
    https://www.lean.io/docs/v2/lean-cli
"""

import json
import logging
import subprocess
import time
from pathlib import Path
from typing import Dict, Any, Optional, List
import tempfile
import shutil

logger = logging.getLogger(__name__)


class QuantConnectLeanClient:
    """
    Client for interacting with QuantConnect via LEAN CLI.

    This uses the free cloud backtesting feature of LEAN CLI,
    which doesn't consume API credits.
    """

    def __init__(self, config: Any):
        self.config = config
        self.workspace_dir = Path(tempfile.mkdtemp(prefix="qc_lean_"))

        # Check if LEAN is installed
        if not self._check_lean_installed():
            raise RuntimeError(
                "LEAN CLI not found. Install with: pip install lean\n"
                "Then login with: lean login"
            )

        logger.info(f"LEAN Client initialized (workspace: {self.workspace_dir})")

    def _check_lean_installed(self) -> bool:
        """Check if LEAN CLI is installed."""
        try:
            result = subprocess.run(
                ["lean", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def create_project(self, name: str, language: str = "python") -> Dict[str, Any]:
        """
        Create a new LEAN project.

        Args:
            name: Project name
            language: Programming language (python or csharp)

        Returns:
            Dictionary with project info
        """
        project_dir = self.workspace_dir / name

        try:
            # Create project using LEAN CLI
            result = subprocess.run(
                ["lean", "project-create", name, "--language", language],
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                raise Exception(f"Failed to create project: {result.stderr}")

            logger.info(f"Created LEAN project: {name}")

            return {
                "project_name": name,
                "project_dir": str(project_dir),
                "language": language
            }

        except subprocess.TimeoutExpired:
            raise Exception("Project creation timed out")

    def update_algorithm_file(
        self,
        project_name: str,
        code: str,
        filename: str = "main.py"
    ) -> bool:
        """
        Update the algorithm file in the project.

        Args:
            project_name: Name of the project
            code: Algorithm code
            filename: File to update (default: main.py)

        Returns:
            True if successful
        """
        project_dir = self.workspace_dir / project_name
        file_path = project_dir / filename

        try:
            with open(file_path, 'w') as f:
                f.write(code)

            logger.info(f"Updated {filename} in {project_name}")
            return True

        except Exception as e:
            logger.error(f"Failed to update file: {e}")
            return False

    def push_to_cloud(self, project_name: str) -> bool:
        """
        Push project to QuantConnect cloud.

        Args:
            project_name: Name of the project

        Returns:
            True if successful
        """
        try:
            result = subprocess.run(
                ["lean", "cloud", "push", "--project", project_name],
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=120
            )

            if result.returncode != 0:
                logger.error(f"Failed to push to cloud: {result.stderr}")
                return False

            logger.info(f"Pushed {project_name} to cloud")
            return True

        except subprocess.TimeoutExpired:
            logger.error("Push to cloud timed out")
            return False

    def run_cloud_backtest(
        self,
        project_name: str,
        backtest_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run backtest on QuantConnect cloud (FREE - no credits consumed).

        Args:
            project_name: Name of the project
            backtest_name: Optional name for the backtest

        Returns:
            Dictionary with backtest results
        """
        try:
            # Run cloud backtest
            cmd = ["lean", "cloud", "backtest", project_name]

            if backtest_name:
                cmd.extend(["--name", backtest_name])

            # Add --open to wait for completion
            cmd.append("--open")

            logger.info(f"Running cloud backtest for {project_name}...")

            result = subprocess.run(
                cmd,
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes max
            )

            if result.returncode != 0:
                # Check for runtime errors
                errors = self._parse_backtest_errors(result.stderr)
                return {
                    "success": False,
                    "errors": errors,
                    "backtest_id": None,
                    "results": None
                }

            # Parse backtest ID from output
            backtest_id = self._extract_backtest_id(result.stdout)

            # Get backtest results
            results = self._get_backtest_results(project_name, backtest_id)

            return {
                "success": True,
                "backtest_id": backtest_id,
                "errors": [],
                "results": results
            }

        except subprocess.TimeoutExpired:
            logger.error("Backtest timed out")
            return {
                "success": False,
                "errors": ["Backtest timeout after 10 minutes"],
                "backtest_id": None,
                "results": None
            }

    def compile_project(self, project_name: str) -> Dict[str, Any]:
        """
        Compile the project locally to check for errors.

        Args:
            project_name: Name of the project

        Returns:
            Dictionary with compilation results
        """
        try:
            # LEAN doesn't have a separate compile command
            # We can do a dry-run or just check syntax
            project_dir = self.workspace_dir / project_name
            main_file = project_dir / "main.py"

            # Simple Python syntax check
            with open(main_file, 'r') as f:
                code = f.read()

            try:
                compile(code, str(main_file), 'exec')
                return {
                    "success": True,
                    "errors": [],
                    "state": "CompileSuccess"
                }
            except SyntaxError as e:
                return {
                    "success": False,
                    "errors": [f"Line {e.lineno}: {e.msg}"],
                    "state": "CompileError"
                }

        except Exception as e:
            return {
                "success": False,
                "errors": [str(e)],
                "state": "CompileError"
            }

    def _extract_backtest_id(self, output: str) -> Optional[str]:
        """Extract backtest ID from LEAN output."""
        # LEAN output typically includes backtest URL
        # Example: https://www.quantconnect.com/terminal/#open/backtests/abc123
        import re

        match = re.search(r'backtests/([a-zA-Z0-9]+)', output)
        if match:
            return match.group(1)

        return None

    def _get_backtest_results(
        self,
        project_name: str,
        backtest_id: Optional[str]
    ) -> Dict[str, Any]:
        """Get backtest results from cloud."""
        try:
            # Pull results from cloud
            result = subprocess.run(
                ["lean", "cloud", "pull", "--project", project_name],
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=60
            )

            # Results are typically in backtests folder
            project_dir = self.workspace_dir / project_name / "backtests"

            if not project_dir.exists():
                logger.warning("No backtests folder found")
                return {}

            # Find latest backtest result
            result_files = list(project_dir.glob("**/results.json"))

            if not result_files:
                logger.warning("No results.json found")
                return {}

            # Read most recent results
            latest_result = max(result_files, key=lambda p: p.stat().st_mtime)

            with open(latest_result, 'r') as f:
                results = json.load(f)

            return self._parse_backtest_results(results)

        except Exception as e:
            logger.error(f"Failed to get backtest results: {e}")
            return {}

    def _parse_backtest_results(self, results: Dict) -> Dict[str, Any]:
        """Parse LEAN backtest results into standardized format."""
        statistics = results.get("Statistics", {})

        return {
            "total_return": float(statistics.get("Total Net Profit", "0").rstrip("%")) / 100,
            "sharpe_ratio": float(statistics.get("Sharpe Ratio", "0")),
            "max_drawdown": float(statistics.get("Drawdown", "0").rstrip("%")) / 100,
            "num_trades": int(statistics.get("Total Trades", "0")),
            "win_rate": float(statistics.get("Win Rate", "0").rstrip("%")) / 100,
            "annual_return": float(statistics.get("Compounding Annual Return", "0").rstrip("%")) / 100,
            "annual_std": float(statistics.get("Annual Standard Deviation", "0").rstrip("%")) / 100,
            "statistics": statistics,
            "charts": results.get("Charts", {})
        }

    def _parse_backtest_errors(self, stderr: str) -> List[str]:
        """Parse errors from LEAN output."""
        errors = []

        # Look for common error patterns
        if "Runtime Error" in stderr:
            errors.append(stderr)
        elif "Exception" in stderr:
            errors.append(stderr)
        else:
            errors.append(stderr)

        return errors

    def delete_project(self, project_name: str) -> bool:
        """Delete local project directory."""
        try:
            project_dir = self.workspace_dir / project_name

            if project_dir.exists():
                shutil.rmtree(project_dir)
                logger.info(f"Deleted project: {project_name}")

            return True

        except Exception as e:
            logger.error(f"Failed to delete project: {e}")
            return False

    def cleanup(self):
        """Clean up workspace directory."""
        try:
            if self.workspace_dir.exists():
                shutil.rmtree(self.workspace_dir)
                logger.info("Cleaned up workspace")
        except Exception as e:
            logger.error(f"Failed to cleanup workspace: {e}")

    def __del__(self):
        """Cleanup on destruction."""
        self.cleanup()
