"""QuantConnect API and MCP integration."""

import json
import logging
import time
from typing import Dict, Any, Optional, List
import hashlib

import requests
from tenacity import retry, stop_after_attempt, wait_exponential


logger = logging.getLogger(__name__)


class QuantConnectClient:
    """
    Client for interacting with QuantConnect API.

    Supports both direct API calls and MCP server integration.
    """

    def __init__(self, config: Any):
        self.config = config
        self.user_id = config.quantconnect.user_id
        self.api_token = config.quantconnect.api_token
        self.organization_id = config.quantconnect.organization_id
        self.use_mcp = config.quantconnect.use_mcp
        self.mcp_url = config.quantconnect.mcp_server_url

        self.api_base = "https://www.quantconnect.com/api/v2"

        # Try MCP first if enabled
        self.mcp_available = False
        if self.use_mcp:
            self.mcp_available = self._check_mcp_availability()

        logger.info(f"QC Client initialized (MCP: {self.mcp_available})")

    def _check_mcp_availability(self) -> bool:
        """Check if MCP server is available."""
        try:
            response = requests.get(f"{self.mcp_url}/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"MCP server not available: {e}")
            return False

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def create_project(self, name: str, language: str = "Py") -> Dict[str, Any]:
        """Create a new project."""
        if self.mcp_available:
            return self._create_project_mcp(name, language)
        else:
            return self._create_project_api(name, language)

    def _create_project_api(self, name: str, language: str) -> Dict[str, Any]:
        """Create project via API."""
        url = f"{self.api_base}/projects/create"

        params = {
            "name": name,
            "language": language
        }

        response = requests.post(
            url,
            params=params,
            auth=(self.user_id, self.api_token)
        )

        response.raise_for_status()
        result = response.json()

        if not result.get("success", False):
            raise Exception(f"Failed to create project: {result}")

        project_id = result["projects"][0]["projectId"]
        logger.info(f"Created project: {name} (ID: {project_id})")

        return {
            "project_id": project_id,
            "name": name
        }

    def _create_project_mcp(self, name: str, language: str) -> Dict[str, Any]:
        """Create project via MCP server."""
        response = requests.post(
            f"{self.mcp_url}/projects/create",
            json={"name": name, "language": language}
        )
        response.raise_for_status()
        return response.json()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def update_file(self, project_id: int, file_name: str, code: str) -> bool:
        """Update a file in the project."""
        if self.mcp_available:
            return self._update_file_mcp(project_id, file_name, code)
        else:
            return self._update_file_api(project_id, file_name, code)

    def _update_file_api(self, project_id: int, file_name: str, code: str) -> bool:
        """Update file via API."""
        url = f"{self.api_base}/files/update"

        params = {
            "projectId": project_id,
            "name": file_name,
            "content": code
        }

        response = requests.post(
            url,
            params=params,
            auth=(self.user_id, self.api_token)
        )

        response.raise_for_status()
        result = response.json()

        return result.get("success", False)

    def _update_file_mcp(self, project_id: int, file_name: str, code: str) -> bool:
        """Update file via MCP server."""
        response = requests.post(
            f"{self.mcp_url}/files/update",
            json={
                "project_id": project_id,
                "file_name": file_name,
                "content": code
            }
        )
        response.raise_for_status()
        return response.json().get("success", False)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def compile_project(self, project_id: int) -> Dict[str, Any]:
        """Compile the project and check for errors."""
        if self.mcp_available:
            return self._compile_project_mcp(project_id)
        else:
            return self._compile_project_api(project_id)

    def _compile_project_api(self, project_id: int) -> Dict[str, Any]:
        """Compile via API."""
        url = f"{self.api_base}/compile/create"

        params = {"projectId": project_id}

        response = requests.post(
            url,
            params=params,
            auth=(self.user_id, self.api_token)
        )

        response.raise_for_status()
        result = response.json()

        compile_id = result.get("compileId")

        if not compile_id:
            return {
                "success": False,
                "errors": ["Failed to start compilation"],
                "state": "BuildError"
            }

        # Poll for compilation status
        return self._poll_compile_status(project_id, compile_id)

    def _compile_project_mcp(self, project_id: int) -> Dict[str, Any]:
        """Compile via MCP server."""
        response = requests.post(
            f"{self.mcp_url}/compile",
            json={"project_id": project_id}
        )
        response.raise_for_status()
        return response.json()

    def _poll_compile_status(self, project_id: int, compile_id: str, max_wait: int = 60) -> Dict[str, Any]:
        """Poll compilation status until complete."""
        url = f"{self.api_base}/compile/read"

        start_time = time.time()

        while time.time() - start_time < max_wait:
            params = {
                "projectId": project_id,
                "compileId": compile_id
            }

            response = requests.get(
                url,
                params=params,
                auth=(self.user_id, self.api_token)
            )

            response.raise_for_status()
            result = response.json()

            state = result.get("state", "")

            if state == "BuildSuccess":
                return {
                    "success": True,
                    "errors": [],
                    "state": state
                }
            elif state == "BuildError":
                errors = result.get("logs", [])
                return {
                    "success": False,
                    "errors": errors,
                    "state": state
                }

            time.sleep(2)

        return {
            "success": False,
            "errors": ["Compilation timeout"],
            "state": "Timeout"
        }

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=2, max=20))
    def run_backtest(
        self,
        project_id: int,
        name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Run a backtest and wait for results."""
        if self.mcp_available:
            return self._run_backtest_mcp(project_id, name)
        else:
            return self._run_backtest_api(project_id, name)

    def _run_backtest_api(self, project_id: int, name: Optional[str]) -> Dict[str, Any]:
        """Run backtest via API."""
        url = f"{self.api_base}/backtests/create"

        params = {
            "projectId": project_id
        }

        if name:
            params["name"] = name

        response = requests.post(
            url,
            params=params,
            auth=(self.user_id, self.api_token)
        )

        response.raise_for_status()
        result = response.json()

        if not result.get("success", False):
            return {
                "success": False,
                "errors": [result.get("errors", ["Unknown error"])],
                "backtest_id": None
            }

        backtest_id = result.get("backtestId")

        if not backtest_id:
            return {
                "success": False,
                "errors": ["No backtest ID returned"],
                "backtest_id": None
            }

        # Poll for backtest completion
        return self._poll_backtest_status(project_id, backtest_id)

    def _run_backtest_mcp(self, project_id: int, name: Optional[str]) -> Dict[str, Any]:
        """Run backtest via MCP server."""
        response = requests.post(
            f"{self.mcp_url}/backtests/run",
            json={"project_id": project_id, "name": name}
        )
        response.raise_for_status()
        return response.json()

    def _poll_backtest_status(
        self,
        project_id: int,
        backtest_id: str,
        max_wait: int = 600
    ) -> Dict[str, Any]:
        """Poll backtest status until complete."""
        url = f"{self.api_base}/backtests/read"

        start_time = time.time()

        while time.time() - start_time < max_wait:
            params = {
                "projectId": project_id,
                "backtestId": backtest_id
            }

            response = requests.get(
                url,
                params=params,
                auth=(self.user_id, self.api_token)
            )

            response.raise_for_status()
            result = response.json()

            status = result.get("progress", 0)
            completed = result.get("completed", False)

            if completed:
                # Get full results
                backtest_result = result.get("backtest", {})

                return {
                    "success": True,
                    "backtest_id": backtest_id,
                    "results": self._parse_backtest_results(backtest_result),
                    "errors": []
                }

            # Check for errors
            if result.get("error"):
                return {
                    "success": False,
                    "backtest_id": backtest_id,
                    "errors": [result.get("error")],
                    "results": None
                }

            logger.info(f"Backtest progress: {status}%")
            time.sleep(5)

        return {
            "success": False,
            "backtest_id": backtest_id,
            "errors": ["Backtest timeout"],
            "results": None
        }

    def _parse_backtest_results(self, backtest_data: Dict) -> Dict[str, Any]:
        """Parse backtest results into standardized format."""
        statistics = backtest_data.get("statistics", {})
        charts = backtest_data.get("charts", {})

        return {
            "total_return": statistics.get("Total Net Profit", 0),
            "sharpe_ratio": statistics.get("Sharpe Ratio", 0),
            "max_drawdown": statistics.get("Drawdown", 0),
            "num_trades": statistics.get("Total Trades", 0),
            "win_rate": statistics.get("Win Rate", 0),
            "annual_return": statistics.get("Compounding Annual Return", 0),
            "annual_std": statistics.get("Annual Standard Deviation", 0),
            "statistics": statistics,
            "charts": charts
        }

    def delete_project(self, project_id: int) -> bool:
        """Delete a project."""
        try:
            url = f"{self.api_base}/projects/delete"

            params = {"projectId": project_id}

            response = requests.post(
                url,
                params=params,
                auth=(self.user_id, self.api_token)
            )

            response.raise_for_status()
            result = response.json()

            return result.get("success", False)

        except Exception as e:
            logger.error(f"Failed to delete project {project_id}: {e}")
            return False
