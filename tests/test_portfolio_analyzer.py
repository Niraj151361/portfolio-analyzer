"""Tests with made-up prices, so they need no internet. Run with: python -m pytest"""

import numpy as np
import pandas as pd
import pytest

from portfolio_analyzer import PortfolioError, analyze, prepare_weights

DATES = pd.bdate_range("2024-01-01", periods=4)


def test_weights_are_scaled_with_a_warning():
    notes = []
    weights = prepare_weights({" aapl ": 1, "MSFT": 3}, notify=notes.append)
    assert weights.to_dict() == {"AAPL": 0.25, "MSFT": 0.75}
    assert len(notes) == 1


@pytest.mark.parametrize("bad", [{}, {"AAPL": 0}, {"AAPL": -1}, {"AAPL": 1, "aapl": 1}])
def test_bad_portfolios_are_rejected(bad):
    with pytest.raises(PortfolioError):
        prepare_weights(bad)


def test_metrics_match_a_hand_calculation():
    prices = pd.DataFrame({"A": [100, 110, 99, 99], "B": [50, 50, 50, 55]}, index=DATES)
    benchmark = pd.Series([10.0, 11, 12, 12], index=DATES)
    results = analyze(pd.Series({"A": 0.5, "B": 0.5}), prices, benchmark, risk_free_rate=0.02)

    # Daily portfolio returns: +5%, -5%, +5%
    total = 1.05 * 0.95 * 1.05 - 1
    annual = (1 + total) ** (252 / 3) - 1
    volatility = np.std([0.05, -0.05, 0.05], ddof=1) * np.sqrt(252)
    assert results["total_return"] == pytest.approx(total)
    assert results["annual_return"] == pytest.approx(annual)
    assert results["annual_volatility"] == pytest.approx(volatility)
    assert results["sharpe_ratio"] == pytest.approx((annual - 0.02) / volatility)
    assert results["max_drawdown"] == pytest.approx(-0.05)
    assert results["benchmark_return"] == pytest.approx(0.2)
