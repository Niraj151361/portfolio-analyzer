"""Portfolio Analyzer web app.

Run locally with: streamlit run streamlit_app.py

This file only handles the page: inputs, layout and interactive charts.
All downloads and calculations come from portfolio_analyzer.py.
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from portfolio_analyzer import (
    BENCHMARK,
    PORTFOLIO,
    RISK_FREE_RATE,
    PortfolioError,
    analyze,
    download_close,
    prepare_weights,
)

MAX_HOLDINGS = 30  # keeps downloads quick on free hosting
BLUE = "#257de0"
RED = "#d6453d"
GRAY = "#8a8a8a"  # readable on both light and dark backgrounds

st.set_page_config(page_title="Portfolio Analyzer", page_icon="📈", layout="wide")


# ==========================================
# DATA
# ==========================================

@st.cache_data(ttl="1h", max_entries=200, show_spinner=False)
def load_prices(tickers, start, end):
    """Download prices, reusing them for an hour so Yahoo gets fewer requests."""
    # Yahoo leaves out the end date itself, so ask for one day more
    return download_close(list(tickers), start=start, end=end + timedelta(days=1), attempts=2)


def read_portfolio_csv(file):
    """Read a CSV with ticker and weight columns into the holdings table's format."""
    try:
        table = pd.read_csv(file)
    except Exception:
        raise PortfolioError("That file could not be read as a CSV.") from None

    table.columns = table.columns.astype(str).str.strip().str.lower()
    if not {"ticker", "weight"} <= set(table.columns):
        raise PortfolioError("The CSV needs two columns named ticker and weight.")

    # Accept "25", "25%" and 0.25
    text = table["weight"].astype(str).str.strip()
    weights = pd.to_numeric(text.str.rstrip("%"), errors="coerce")
    if not text.str.endswith("%").any() and np.isclose(weights.sum(), 1.0, atol=0.02):
        weights = weights * 100
    return pd.DataFrame({"Ticker": table["ticker"].astype("string"), "Weight (%)": weights})


def table_to_portfolio(table):
    """Turn the edited holdings table into {ticker: weight}, skipping blank rows."""
    portfolio = {}
    for ticker, weight in table[["Ticker", "Weight (%)"]].itertuples(index=False):
        ticker = "" if pd.isna(ticker) else str(ticker).strip().upper()
        if not ticker and pd.isna(weight):
            continue
        if not ticker:
            raise PortfolioError("One row has a weight but no ticker.")
        if pd.isna(weight):
            raise PortfolioError(f"{ticker} has no weight.")
        if ticker in portfolio:
            raise PortfolioError(f"{ticker} is listed more than once.")
        portfolio[ticker] = weight / 100

    if len(portfolio) > MAX_HOLDINGS:
        raise PortfolioError(f"Please use {MAX_HOLDINGS} holdings or fewer.")
    return portfolio


def run_analysis(table, start, end, risk_free_rate):
    """Run the whole analysis and return everything the results section needs."""
    if start >= end:
        raise PortfolioError("The start date must be before the end date.")

    notes = []
    weights = prepare_weights(table_to_portfolio(table), notify=notes.append)
    prices = load_prices(tuple(weights.index), start, end)
    benchmark = load_prices((BENCHMARK,), start, end)[BENCHMARK]
    results = analyze(weights, prices, benchmark, risk_free_rate, notify=notes.append)
    return {"weights": weights, "results": results, "notes": notes}


# ==========================================
# CHARTS
# ==========================================

def style(fig, height=380, **layout):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), **layout)
    return fig


def growth_chart(results):
    fig = go.Figure()
    for name, series, color in [
        ("S&P 500", results["benchmark_growth"], GRAY),
        ("Portfolio", results["growth"], BLUE),
    ]:
        fig.add_scatter(x=series.index, y=series, name=name, line=dict(color=color, width=2),
                        hovertemplate="$%{y:.2f}")
    return style(fig, hovermode="x unified", yaxis_tickprefix="$", yaxis_tickformat=".2f",
                 legend=dict(orientation="h", y=1.1, x=0, traceorder="reversed"))


def drawdown_chart(results):
    series = results["drawdown"]
    fig = go.Figure()
    fig.add_scatter(x=series.index, y=series, name="Drawdown", fill="tozeroy",
                    line=dict(color=BLUE, width=2), fillcolor="rgba(37, 125, 224, 0.15)",
                    hovertemplate="%{y:.1%}")
    return style(fig, hovermode="x unified", yaxis_tickformat=".0%")


def allocation_chart(weights):
    ordered = weights.sort_values()
    fig = go.Figure()
    fig.add_bar(x=ordered, y=ordered.index, orientation="h", marker_color=BLUE,
                texttemplate="%{x:.1%}", textposition="outside", cliponaxis=False,
                hovertemplate="%{y}: %{x:.1%}<extra></extra>")
    fig.update_xaxes(visible=False, range=[0, ordered.max() * 1.15])
    fig.update_yaxes(type="category")
    return style(fig, height=max(300, 32 * len(ordered) + 40), bargap=0.35)


def correlation_chart(correlation):
    names = list(correlation.columns)
    fig = go.Figure()
    fig.add_heatmap(z=correlation, x=names, y=names, zmin=-1, zmax=1, xgap=2, ygap=2,
                    colorscale=[[0, RED], [0.5, "#f0efec"], [1, BLUE]],
                    texttemplate="%{z:.2f}" if len(names) <= 12 else None,
                    hovertemplate="%{y} and %{x}: %{z:.2f}<extra></extra>")
    fig.update_xaxes(type="category")
    fig.update_yaxes(type="category", autorange="reversed")
    return style(fig, height=max(300, 32 * len(names) + 80))


# ==========================================
# PAGE
# ==========================================

def show_inputs():
    """Draw the input controls and return the current values."""
    holdings_column, settings_column = st.columns([3, 2], gap="large")

    # Settings come first in code because an uploaded file fills the holdings table
    with settings_column:
        st.subheader("Settings")
        today = date.today()
        start_column, end_column = st.columns(2)
        start = start_column.date_input("Start date", today - timedelta(days=5 * 365),
                                        min_value=date(1970, 1, 1), max_value=today)
        end = end_column.date_input("End date", today,
                                    min_value=date(1970, 1, 1), max_value=today)
        risk_free = st.number_input(
            "Risk-free rate (% per year)", 0.0, 20.0, RISK_FREE_RATE * 100, step=0.25,
            help="What a very safe investment would earn. Used for the Sharpe ratio.")
        upload = st.file_uploader("Or upload a portfolio (CSV)", type="csv",
                                  help="Two columns: ticker and weight.")

    table = pd.DataFrame({"Ticker": list(PORTFOLIO),
                          "Weight (%)": [weight * 100 for weight in PORTFOLIO.values()]})
    if upload is not None:
        try:
            table = read_portfolio_csv(upload)
        except PortfolioError as error:
            settings_column.error(f"{error} Showing the example portfolio instead.")

    with holdings_column:
        st.subheader("Holdings")
        table = st.data_editor(
            table,
            # A new key for each file makes the table reload with its contents
            key=f"holdings-{upload.file_id if upload else 'example'}",
            num_rows="dynamic", hide_index=True, width="stretch",
            column_config={
                "Ticker": st.column_config.TextColumn(
                    help="Yahoo Finance symbol, such as AAPL or BRK-B"),
                "Weight (%)": st.column_config.NumberColumn(min_value=0, format="%.2f"),
            })
        st.caption(f"Weights add up to {table['Weight (%)'].sum():.2f}%. "
                   "Anything other than 100% is scaled for you. "
                   "Click a cell to edit it, or the empty last row to add a stock.")
    return table, start, end, risk_free / 100


def show_results(weights, results, notes):
    """Draw the metrics, charts and correlation matrix."""
    for note in notes:
        note = note.removeprefix("WARNING: ")
        st.warning(note[0].upper() + note[1:])

    dates = results["growth"].index
    st.subheader("Performance")
    st.caption(f"{dates[0]:%b %d, %Y} to {dates[-1]:%b %d, %Y}")

    row = st.columns(3)
    row[0].metric("Total return", f"{results['total_return']:.2%}")
    row[1].metric("S&P 500 return", f"{results['benchmark_return']:.2%}",
                  help="Same dates, without dividends.")
    row[2].metric("Annualized return", f"{results['annual_return']:.2%}",
                  help="The steady yearly return that gives the same total.")
    row = st.columns(3)
    row[0].metric("Annual volatility", f"{results['annual_volatility']:.2%}",
                  help="How much returns swing. Higher means a bumpier ride.")
    row[1].metric("Sharpe ratio", f"{results['sharpe_ratio']:.2f}",
                  help="Return above the risk-free rate, per unit of volatility.")
    row[2].metric("Maximum drawdown", f"{results['max_drawdown']:.2%}",
                  help="The largest fall from a peak to a later low.")

    st.subheader("Growth of $1")
    st.plotly_chart(growth_chart(results), width="stretch")

    st.subheader("Drawdown")
    st.caption("How far the portfolio was below its previous peak.")
    st.plotly_chart(drawdown_chart(results), width="stretch")

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Allocation")
        st.plotly_chart(allocation_chart(weights), width="stretch")
    with right:
        st.subheader("Correlation")
        st.plotly_chart(correlation_chart(results["correlation"]), width="stretch")
        st.caption("1 means two stocks move together, 0 means no link, "
                   "and -1 means they move in opposite directions.")

    with st.expander("Daily data"):
        daily = pd.DataFrame({"Portfolio": results["growth"],
                              "S&P 500": results["benchmark_growth"],
                              "Drawdown": results["drawdown"]}).rename_axis("Date")
        st.dataframe(daily, width="stretch")
        st.download_button("Download as CSV", daily.to_csv(), "portfolio_daily.csv", "text/csv")


def main():
    st.title("📈 Portfolio Analyzer")
    st.write("See how a mix of stocks would have performed, how risky it was, "
             "and how it compares with the S&P 500.")

    inputs = show_inputs()
    signature = (inputs[0].to_csv(), *inputs[1:])

    if st.button("Run analysis", type="primary"):
        st.session_state.pop("analysis", None)
        try:
            with st.spinner("Downloading prices..."):
                st.session_state.analysis = run_analysis(*inputs)
                st.session_state.signature = signature
        except PortfolioError as error:
            st.error(str(error))

    # Kept in session_state so the results survive when another control is used
    if "analysis" in st.session_state:
        st.divider()
        if st.session_state.signature != signature:
            st.info("You changed the inputs. Click Run analysis to update the results.")
        show_results(**st.session_state.analysis)

    st.divider()
    st.caption("Prices come from Yahoo Finance. Assumes daily rebalancing and no fees or taxes. "
               "For information only, not financial advice.")


main()
