# 📈 Portfolio Analyzer

[![Tests](https://github.com/Niraj151361/portfolio-analyzer/actions/workflows/tests.yml/badge.svg)](https://github.com/Niraj151361/portfolio-analyzer/actions/workflows/tests.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
![Built with Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

See how a mix of stocks would have performed, how risky it was, and how it
compares with the S&P 500. Use it as a web app or from the command line.

<!-- After deploying, put your app's address in the next line and move it below this comment:
**[▶ Open the live app](https://YOUR-APP-NAME.streamlit.app)** - nothing to install.
-->

![Performance metrics and growth chart](docs/results.png)

## Features

- **Performance:** total return, annualized return and the S&P 500 over the same dates
- **Risk:** annual volatility, Sharpe ratio and maximum drawdown
- **Charts:** growth of $1, drawdown, allocation and a correlation matrix
- **Easy input:** edit a table in the browser or upload a CSV
- **Export:** download the daily results as a CSV

## Using the web app

1. Enter your tickers and weights, or upload a CSV like
   [`sample_portfolio.csv`](sample_portfolio.csv).
2. Choose the start and end dates.
3. Click **Run analysis**.

Use Yahoo Finance symbols, such as `AAPL` or `BRK-B`. Weights that don't add up
to 100% are scaled for you.

![Holdings table and settings](docs/inputs.png)

## Run it on your computer

You need Python 3.12 or newer.

```bash
git clone https://github.com/Niraj151361/portfolio-analyzer.git
cd portfolio-analyzer
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

### Command-line version

```bash
python portfolio_analyzer.py
```

This prints a report and saves `portfolio_growth.png`, `drawdown.png` and
`allocation.png`. To change the portfolio, edit the settings at the top of
`portfolio_analyzer.py`.

It also runs on GitHub: open **Actions > Portfolio analysis > Run workflow**. The
report is in the run's log and the charts are in its `portfolio-charts` download.

## How the numbers are calculated

| Metric | Method |
| --- | --- |
| Total return | Final value divided by starting value, minus 1 |
| Annualized return | Total return compounded to a 252-day trading year |
| Annual volatility | Standard deviation of daily returns × √252 |
| Sharpe ratio | (Annualized return − risk-free rate) ÷ annual volatility |
| Maximum drawdown | Largest fall from a peak to a later low |
| Correlation | Correlation of daily returns between each pair of holdings |

Good to know:

- The portfolio is rebalanced to its target weights every day, with no fees or taxes.
- The period starts when every holding has price data, so a recently listed stock shortens it.
- Holdings include dividends but the S&P 500 index (`^GSPC`) does not, which favors
  the portfolio. Set `BENCHMARK = "^SP500TR"` in `portfolio_analyzer.py` to include them.
- The risk-free rate is 4% a year unless you change it.
- Returns are in each stock's own currency, with no conversion.

## Project structure

```text
portfolio_analyzer.py    Calculations and the command-line version
streamlit_app.py         Web app
requirements.txt         Python packages
sample_portfolio.csv     Example upload
tests/                   Automated tests (python -m pytest, after pip install pytest)
docs/                    Screenshots and the deployment guide
.streamlit/config.toml   App theme and upload limit
```

To publish your own copy, follow the [deployment guide](docs/DEPLOYMENT.md).

## Troubleshooting

**"No price data":** check the symbol on [Yahoo Finance](https://finance.yahoo.com).
If it is right, Yahoo may be limiting requests, so try again later.

## License

[MIT](LICENSE). For information only, not financial advice.
