# Portfolio Analyzer

Analyzes a stock portfolio using Yahoo Finance prices. It prints a performance
report (total and annualized return, volatility, Sharpe ratio, maximum drawdown,
S&P 500 return, correlation matrix) and saves three charts:

- `portfolio_growth.png`
- `drawdown.png`
- `allocation.png`

## Run it locally or in Codespaces

```bash
pip install -r requirements.txt
```

```bash
python portfolio_analyzer.py
```

## Change the portfolio

Edit `PORTFOLIO` at the top of `portfolio_analyzer.py`:

```python
PORTFOLIO = {
    "AAPL": 0.60,  # 60%
    "BND": 0.40,   # 40%
}
```

Weights that don't add up to 1 are scaled, with a warning. The date range,
risk-free rate and benchmark are set just below the portfolio.

## Run it on GitHub Actions

The workflow runs on every push to `main`, or from **Actions > Portfolio
analysis > Run workflow**. The report is in the run's log, and the charts are
in the `portfolio-charts` download on the run's page.

Yahoo Finance sometimes limits requests from cloud servers. If a run fails with
"No price data" for valid tickers, run it again later.

## How the numbers are calculated

- The portfolio is assumed to be rebalanced to its target weights every day.
- The period starts when every holding has price data, so a recently listed
  stock shortens it. The S&P 500 return covers the same dates.
- Holdings include dividends, but `^GSPC` does not, which favors the portfolio.
  Set `BENCHMARK = "^SP500TR"` to include them.
- The Sharpe ratio uses a fixed 4% annual risk-free rate.

For information only, not financial advice.
