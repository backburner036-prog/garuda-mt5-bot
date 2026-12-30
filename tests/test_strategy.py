import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from garuda import indicators, strategy


def test_macd_cross_up():
    closes = [100.0] * 60 + [100 + i * 0.5 for i in range(30)]
    assert indicators.macd_cross_signal(closes) in (0, 1)


def test_rsi_bounds():
    closes = [100 + i for i in range(30)]
    assert indicators.rsi_wilder(closes, 7) == 100.0
    assert indicators.rsi7_filter("BUY", 60) is True
    assert indicators.rsi7_filter("SELL", 60) is False
    assert indicators.rsi7_filter("BUY", None) is False


def test_atr_positive():
    closes = [100 + (i % 5) for i in range(40)]
    highs = [c + 1 for c in closes]
    lows = [c - 1 for c in closes]
    atr = indicators.wilder_atr(highs, lows, closes)
    assert atr is not None and atr > 0


def test_round_levels_rr():
    sl, tp = strategy.round_levels("BUY", 3700.0, 7.13)
    assert tp - 3700.0 >= 2 * (3700.0 - sl) - 1e-9
    sl, tp = strategy.round_levels("SELL", 3700.0, 7.13)
    assert 3700.0 - tp >= 2 * (sl - 3700.0) - 1e-9


def test_martingale_no_cap():
    assert strategy.lot_for_streak(0) == 0.01
    assert strategy.lot_for_streak(4) == 0.16
    assert strategy.lot_for_streak(10) == 10.24
    state = strategy.update_state(strategy.fresh_state(),
                                  [("a", -5.0), ("b", -5.0), ("a", -5.0)])
    assert state["streak"] == 2 and state["next_lot"] == 0.04
    state = strategy.update_state(state, [("c", 10.0)])
    assert state["streak"] == 0 and state["next_lot"] == 0.01


def test_validate_live_fail_closed():
    ok, _ = strategy.validate_live("BUY", "EURUSD", 0.01, 99, 100, 1, 100)
    assert ok is False
    ok, _ = strategy.validate_live("BUY", "XAUUSD", 0.01, 99, 100, 1, 98)
    assert ok is False
    ok, _ = strategy.validate_live("BUY", "XAUUSD", 0.01, 99, 100, 1, 100.1)
    assert ok is True


def test_donchian_guards():
    ok, _ = strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.01, 3690, 3720, 3700, 0, 0.0, False)
    assert ok is True
    ok, _ = strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.01, 3690, 3720, 3700, 1, 0.0, False)
    assert ok is False
    ok, _ = strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.01, 3600, 3900, 3700, 0, 0.0, False)
    assert ok is False  # risk $100 > $40 guard
    ok, _ = strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.01, 3690, 3720, 3700, 0, 0.0, True)
    assert ok is False  # KILL


def test_donchian_signal():
    closes = [100.0] * 25 + [110.0]
    highs = [c + 1 for c in closes]
    lows = [c - 1 for c in closes]
    direction, _, _ = indicators.donchian_signal(highs, lows, closes)
    assert direction == "BUY"
