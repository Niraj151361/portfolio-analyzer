"""Analyze a stock portfolio: performance, risk, correlation, and charts.

Command line:  python portfolio_analyzer.py
Web app:       streamlit run streamlit_app.py

The web app imports prepare_weights, download_close and analyze from this file,
so both versions always calculate the numbers the same way.
"""

import sys
import time

import matplotlib

matplotlib.use("Agg")  # save charts to files; no display needed

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf
from matplotlib.ticker import PercentFormatter

# ==========================================
# SETTINGS - EDIT THESE (the web app asks for its own)
# ==========================================

# Your portfolio, as "TICKER": weight. Use Yahoo Finance symbols (e.g. "BRK-B").
# Weights are fractions: 0.25 means 25%. If they don't add up to 1, they are
# scaled so that they do. To change a holding, edit, add or delete a line.
PORTFOLIO = {
    "AAPL": 0.25,
    "MSFT": 0.25,
    "GOOGL": 0.20,
    "JNJ": 0.15,
    "JPM": 0.15,
}

START_DATE = "2021-01-01"
END_DATE = None  # None = up to today, or a date such as "2025-12-31" (that day is not included)

RISK_FREE_RATE = 0.04
BENCHMARK = "^GSPC"  # S&P 500 price index, excludes dividends ("^SP500TR" includes them)
TRADING_DAYS = 252

COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600",
          "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]


class PortfolioError(Exception):
    """A problem the user can fix, shown without a traceback."""


# ==========================================
# DATA
# ==========================================


def prepare_weights(portfolio, notify=print):
    """Validate the portfolio and return weights that sum to 1.

    notify is called with each warning. The web app uses it to show them on the page.
    """
    if not portfolio:
        raise PortfolioError("The portfolio is empty.")

    weights = pd.Series(portfolio, dtype=float)
    weights.index = weights.index.str.strip().str.upper()

    if weights.index.has_duplicates:
        raise PortfolioError("The portfolio lists the same ticker more than once.")
    if not (np.isfinite(weights) & (weights > 0)).all():
        raise PortfolioError("Every weight must be a number greater than 0.")

    total_weight = weights.sum()
    if not np.isclose(total_weight, 1.0):
        notify(f"WARNING: weights add up to {total_weight:.2%}, not 100%. Normalizing them.")
        weights = weights / total_weight
    return weights


def download_close(tickers, start=START_DATE, end=END_DATE, attempts=3):
    """Return adjusted closes: one column per ticker, in the order given."""
    for attempt in range(1, attempts + 1):
        try:
            data = yf.download(tickers, start=start, end=end,
                               auto_adjust=True, progress=False)
        except Exception as error:
            print(f"Download error: {error}")
            data = None

        if data is not None and not data.empty:
            close = data["Close"]
            # MultiIndex columns give a DataFrame here; flat columns give a Series
            if isinstance(close, pd.Series):
                close = close.to_frame(tickers[0])
            # yfinance sorts tickers alphabetically, so restore our order
            close = close.reindex(columns=tickers)
            missing = [t for t in tickers if close[t].isna().all()]
        else:
            missing = list(tickers)

        if not missing:
            return close
        if attempt < attempts:
            print(f"No data for {', '.join(missing)}. Retrying...")
            time.sleep(5 * attempt)

    raise PortfolioError(
        f"No price data for: {', '.join(missing)}. Check the symbols and dates. "
        "If they are right, Yahoo Finance may be unavailable or limiting requests."
    )


# ==========================================
# CALCULATIONS
# ==========================================


def growth_of_one(returns, start):
    """Growth of $1, starting at 1.0 so a first-day loss counts as drawdown."""
    return pd.concat([pd.Series([1.0], index=[start]), (1 + returns).cumprod()])


def analyze(weights, prices, benchmark, risk_free_rate=RISK_FREE_RATE, notify=print):
    """Return the performance metrics and the series behind the charts, as a dict."""
    # Use only days on which every holding has a price
    common = prices.dropna()
    if len(common) < 3:
        raise PortfolioError("The holdings have too little overlapping price history.")

    # A recently listed stock shortens the period for the whole portfolio
    latest = prices.apply(pd.Series.first_valid_index)
    if (common.index[0] - prices.index[0]).days > 7:
        notify(f"WARNING: analysis starts {common.index[0]:%Y-%m-%d} because "
               f"{latest.idxmax()} has no earlier data.")

    returns = common.pct_change().dropna()
    # Matches weights to columns by name; assumes daily rebalancing
    portfolio_returns = returns.dot(weights)

    growth = growth_of_one(portfolio_returns, common.index[0])
    drawdown = growth / growth.cummax() - 1

    total_return = growth.iloc[-1] - 1
    annual_return = (1 + total_return) ** (TRADING_DAYS / len(returns)) - 1
    annual_volatility = portfolio_returns.std() * np.sqrt(TRADING_DAYS)

    # Measure the benchmark over the same dates as the portfolio
    benchmark = benchmark.reindex(common.index, method="ffill").dropna()
    if benchmark.empty:
        raise PortfolioError("The benchmark has no data for the portfolio's dates.")
    benchmark_growth = benchmark / benchmark.iloc[0]

    return {
        "growth": growth,
        "drawdown": drawdown,
        "benchmark_growth": benchmark_growth,
        "correlation": returns.corr(),
        "total_return": total_return,
        "annual_return": annual_return,
        "annual_volatility": annual_volatility,
        "sharpe_ratio": (annual_return - risk_free_rate) / annual_volatility,
        "max_drawdown": drawdown.min(),
        "benchmark_return": benchmark_growth.iloc[-1] - 1,
    }


# ==========================================
# REPORT AND CHARTS
# ==========================================


def heading(text):
    """Print a section title between two rules."""
    print(f"\n{'=' * 42}\n{text:^42}\n{'=' * 42}")


def print_report(weights, results):
    """Print the metrics, allocation and correlation matrix."""
    dates = results["growth"].index

    heading("PORTFOLIO PERFORMANCE REPORT")
    print(f"Period:             {dates[0]:%Y-%m-%d} to {dates[-1]:%Y-%m-%d}")
    print(f"Total Return:       {results['total_return']:.2%}")
    print(f"Annualized Return:  {results['annual_return']:.2%}")
    print(f"Annual Volatility:  {results['annual_volatility']:.2%}")
    print(f"Sharpe Ratio:       {results['sharpe_ratio']:.2f}")
    print(f"Maximum Drawdown:   {results['max_drawdown']:.2%}")
    print(f"\nS&P 500 Return:     {results['benchmark_return']:.2%}")

    heading("PORTFOLIO ALLOCATION")
    print(weights.map("{:.1%}".format).to_string())

    heading("CORRELATION MATRIX")
    print(results["correlation"].round(2).to_string())


def new_line_chart(title, ylabel):
    """Create a figure with the shared line-chart styling."""
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color="#e7e7e7")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def save(fig, filename):
    """Write a figure to disk and free its memory."""
    fig.tight_layout()
    fig.savefig(filename, dpi=150)
    plt.close(fig)
    print(f"Saved {filename}")


def save_charts(weights, results):
    """Save the growth, drawdown and allocation charts as PNG files."""
    print()

    fig, ax = new_line_chart("Portfolio Growth", "Growth of $1")
    ax.plot(results["growth"], label="Portfolio", color=COLORS[0], linewidth=2)
    ax.plot(results["benchmark_growth"], label="S&P 500", color="#666666", linewidth=1.5)
    ax.yaxis.set_major_formatter("${x:.2f}")
    ax.legend(frameon=False)
    save(fig, "portfolio_growth.png")

    fig, ax = new_line_chart("Portfolio Drawdown", "Decline from previous peak")
    drawdown = results["drawdown"]
    ax.plot(drawdown, color=COLORS[0], linewidth=1.5)
    ax.fill_between(drawdown.index, drawdown, 0, color=COLORS[0], alpha=0.15)
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    save(fig, "drawdown.png")

    fig, ax = plt.subplots(figsize=(8, 8))
    ax.pie(
        weights,
        labels=[f"{ticker}\n{weight:.1%}" for ticker, weight in weights.items()],
        colors=COLORS,
        startangle=90,
        counterclock=False,
        wedgeprops={"edgecolor": "white", "linewidth": 2},
    )
    ax.set_title("Portfolio Allocation", fontweight="bold")
    save(fig, "allocation.png")


def main():
    """Run the full analysis with the settings at the top of this file."""
    weights = prepare_weights(PORTFOLIO)
    print("Downloading price data...")
    prices = download_close(list(weights.index))
    benchmark = download_close([BENCHMARK])[BENCHMARK]
    results = analyze(weights, prices, benchmark)
    print_report(weights, results)
    save_charts(weights, results)


if __name__ == "__main__":
    try:
        main()
    except PortfolioError as error:
        sys.exit(f"ERROR: {error}")
