"""Configuration management for the quant agent."""

import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import BaseModel, Field


class AnthropicConfig(BaseModel):
    """Anthropic API configuration."""
    api_key: str
    model: str = "claude-sonnet-4-5-20250929"
    max_tokens: int = 8000
    temperature: float = 0.0


class QuantConnectConfig(BaseModel):
    """QuantConnect configuration."""
    user_id: str
    api_token: str
    organization_id: Optional[str] = None
    use_mcp: bool = True
    mcp_server_url: str = "http://localhost:3000"


class BacktestConfig(BaseModel):
    """Backtest parameters."""
    start_date: str = "2020-01-01"
    end_date: str = "2026-01-01"
    resolution: str = "minute"
    initial_capital: int = 100000


class AgentConfig(BaseModel):
    """Agent behavior configuration."""
    max_retries: int = 3
    checkpoint_frequency: int = 60
    max_compilation_attempts: int = 5
    max_backtest_attempts: int = 3
    max_no_trade_retries: int = 2
    num_variants: int = 3
    operation_timeout: int = 1800


class PathsConfig(BaseModel):
    """File paths configuration."""
    papers: str = "data/papers"
    state: str = "data/state"
    results: str = "data/results"
    logs: str = "logs"


class StrategyPreferences(BaseModel):
    """Strategy generation preferences."""
    equity: Dict[str, Any] = Field(default_factory=lambda: {
        "default_universe": "QC500",
        "use_dynamic_universe": True,
        "universe_size": 500
    })
    general: Dict[str, Any] = Field(default_factory=lambda: {
        "prefer_etf_constituents": True,
        "min_trades_required": 10
    })


class PaperAnalysisConfig(BaseModel):
    """Paper analysis configuration."""
    testability_threshold: float = 0.7
    supported_strategy_types: list = Field(default_factory=lambda: [
        "momentum",
        "value",
        "quality",
        "low_volatility",
        "mean_reversion",
        "statistical_arbitrage",
        "pairs_trading",
        "trend_following",
        "seasonality",
        "factor_investing"
    ])


class Config(BaseModel):
    """Main configuration class."""
    anthropic: AnthropicConfig
    quantconnect: QuantConnectConfig
    backtest: BacktestConfig
    agent: AgentConfig
    paths: PathsConfig
    strategy_preferences: StrategyPreferences = Field(default_factory=StrategyPreferences)
    paper_analysis: PaperAnalysisConfig = Field(default_factory=PaperAnalysisConfig)
    logging: Dict[str, Any] = Field(default_factory=lambda: {
        "level": "INFO",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "file": "logs/agent.log"
    })

    @classmethod
    def from_yaml(cls, path: str) -> "Config":
        """Load configuration from YAML file."""
        with open(path, "r") as f:
            data = yaml.safe_load(f)
        return cls(**data)

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        return cls(
            anthropic=AnthropicConfig(
                api_key=os.getenv("ANTHROPIC_API_KEY", ""),
                model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")
            ),
            quantconnect=QuantConnectConfig(
                user_id=os.getenv("QC_USER_ID", ""),
                api_token=os.getenv("QC_API_TOKEN", ""),
                organization_id=os.getenv("QC_ORG_ID")
            ),
            backtest=BacktestConfig(),
            agent=AgentConfig(),
            paths=PathsConfig()
        )

    def ensure_directories(self):
        """Create all necessary directories."""
        for path_name in ["papers", "state", "results", "logs"]:
            path = Path(getattr(self.paths, path_name))
            path.mkdir(parents=True, exist_ok=True)


def load_config(config_path: Optional[str] = None) -> Config:
    """Load configuration from file or environment."""
    if config_path and os.path.exists(config_path):
        config = Config.from_yaml(config_path)
    elif os.path.exists("config.yaml"):
        config = Config.from_yaml("config.yaml")
    else:
        config = Config.from_env()

    config.ensure_directories()
    return config
