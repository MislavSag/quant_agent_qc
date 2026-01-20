"""Prompt templates for the agent workflow."""

PDF_ANALYSIS_PROMPT = """You are analyzing a quantitative finance research paper to extract strategy information.

Paper text:
{paper_text}

Please analyze this paper and provide:

1. Paper title and authors
2. Brief summary (2-3 sentences)
3. Strategy type (e.g., momentum, value, mean-reversion, statistical arbitrage, etc.)
4. Key strategy components:
   - Trading signals/alpha factors
   - Universe/asset class
   - Rebalancing frequency
   - Portfolio construction method
   - Risk management rules

Return your analysis in JSON format:
{{
    "title": "...",
    "authors": ["..."],
    "summary": "...",
    "strategy_type": "...",
    "components": {{
        "signals": ["..."],
        "universe": "...",
        "rebalancing": "...",
        "portfolio_construction": "...",
        "risk_management": "..."
    }}
}}
"""

TESTABILITY_CHECK_PROMPT = """You are evaluating whether a quantitative strategy from a research paper can be implemented and backtested.

Paper Summary:
{summary}

Strategy Type: {strategy_type}

Strategy Components:
{components}

Evaluate whether this strategy can be implemented for backtesting by checking:

1. Are the trading rules concrete and implementable? (not just theoretical concepts)
2. Are the required data points available on QuantConnect? (prices, fundamentals, etc.)
3. Is the strategy logic clear enough to code?
4. Can we reasonably replicate the paper's methodology?

Examples of TESTABLE strategies:
- "Buy stocks in the top decile by 12-month momentum, rebalance monthly"
- "Long-short portfolio based on earnings surprises"
- "Pairs trading on cointegrated stock pairs"

Examples of NOT TESTABLE strategies:
- "Theoretical asset pricing model derivation"
- "Requires proprietary/unavailable data"
- "Purely conceptual framework without concrete rules"

Return your evaluation in JSON format:
{{
    "is_testable": true/false,
    "confidence": 0.0-1.0,
    "reasoning": "Detailed explanation of your decision",
    "implementation_challenges": ["..."],
    "data_requirements": ["..."],
    "recommended": true/false
}}
"""

CODE_GENERATION_PROMPT = """You are a QuantConnect algorithm developer. Generate a complete QuantConnect algorithm based on this strategy.

Strategy Information:
Title: {title}
Type: {strategy_type}
Components: {components}

Backtest Configuration:
- Start Date: {start_date}
- End Date: {end_date}
- Resolution: {resolution}
- Initial Capital: ${initial_capital}

CRITICAL REQUIREMENTS:
1. Use minute resolution data
2. For equity strategies, use DYNAMIC universe selection (CoarseFundamental + FineFundamental OR ETF constituents)
3. Universe size around {universe_size} stocks
4. Implement the strategy's alpha/signal logic exactly as described
5. Include proper portfolio construction (equal weight, ranking-based, or as specified)
6. Add basic risk management (position sizing, etc.)
7. Follow QuantConnect best practices

Generate a complete, working QC algorithm. Return ONLY the Python code, no explanations.

The algorithm should:
- Inherit from QCAlgorithm
- Implement Initialize() method with universe selection
- Implement OnData() or scheduled rebalancing logic
- Implement the alpha signal calculation
- Implement portfolio construction and trading logic

Example structure:
```python
class MyStrategy(QCAlgorithm):
    def Initialize(self):
        self.SetStartDate({start_date})
        self.SetEndDate({end_date})
        self.SetCash({initial_capital})

        # Universe selection
        self.UniverseSettings.Resolution = Resolution.Minute
        self.AddUniverse(self.CoarseSelectionFilter, self.FineSelectionFilter)

        # Schedule rebalancing
        self.Schedule.On(...)

    def CoarseSelectionFilter(self, coarse):
        # Select liquid stocks
        ...

    def FineSelectionFilter(self, fine):
        # Further filtering
        ...

    def OnData(self, data):
        # Trading logic
        ...
```
"""

COMPILATION_ERROR_FIX_PROMPT = """You are debugging a QuantConnect algorithm that failed to compile.

Algorithm Code:
```python
{code}
```

Compilation Errors:
{errors}

Fix the compilation errors and return the corrected code. Return ONLY the Python code, no explanations.

Common issues to check:
- Missing imports
- Incorrect method signatures
- Wrong enum values (Resolution.Minute, OrderDirection.Buy, etc.)
- Type mismatches
- Undefined variables
"""

BACKTEST_ERROR_FIX_PROMPT = """You are debugging a QuantConnect algorithm that failed during backtesting.

Algorithm Code:
```python
{code}
```

Runtime Errors:
{errors}

Fix the runtime errors and return the corrected code. Return ONLY the Python code, no explanations.

Common runtime issues:
- Accessing data before it's available
- Division by zero
- Empty dataframes/lists
- Missing null checks
- Incorrect data access patterns
"""

NO_TRADES_FIX_PROMPT = """Your QuantConnect algorithm ran successfully but generated ZERO trades.

Algorithm Code:
```python
{code}
```

Current Parameters:
{parameters}

This means the strategy conditions are too restrictive or the universe is too small.

Modify the algorithm to be MORE LIKELY to generate trades by:
1. Relaxing signal thresholds (e.g., if top 10%, try top 20%)
2. Increasing universe size
3. Reducing filtering criteria
4. Adjusting rebalancing frequency
5. Checking if data is actually available for the universe

Return the modified code. Return ONLY the Python code, no explanations.
"""

VARIANT_GENERATION_PROMPT = """Generate a variant of this trading strategy by modifying one key parameter.

Original Strategy Code:
```python
{base_code}
```

Original Parameters:
{base_parameters}

Variant Type: {variant_type}

Variant types:
- "universe": Change the universe selection (e.g., different ETF, different market cap)
- "parameter": Modify a key alpha parameter (lookback period, threshold, ranking percentile)
- "portfolio": Change portfolio construction (equal weight vs. signal-weighted, concentration)

Generate a meaningful variant that:
1. Is different enough to provide new insights
2. Maintains the core strategy logic
3. Is still realistic and implementable

Return JSON with:
{{
    "variant_name": "descriptive_name",
    "description": "What changed and why",
    "changes": {{"parameter_name": "new_value", ...}},
    "code": "full modified Python code"
}}
"""

RESULTS_SUMMARY_PROMPT = """Summarize the backtest results for this strategy.

Strategy: {strategy_name}
Paper: {paper_title}

Base Backtest Results:
{base_results}

Variants Results:
{variants_results}

Provide a concise summary including:
1. Overall performance assessment
2. Best performing variant
3. Key insights
4. Recommendations for further refinement

Return a JSON summary.
"""
