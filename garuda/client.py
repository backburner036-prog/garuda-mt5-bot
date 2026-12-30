"""Thin wrapper over the mt5direct client (pip dependency, MIT).

mt5direct speaks the MT5 Web Terminal WebSocket protocol, so no
desktop terminal is needed. It is NOT vendored here; install it
from PyPI. Attribution: see README.
"""
import datetime
import json
import os

from . import indicators, strategy


def connect(cfg):
    try:
        from mt5direct import MT5Client
    except ImportError as exc:
        raise SystemExit("mt5direct is not installed: pip install mt5direct") from exc
    client = MT5Client(host=cfg.host, server=cfg.server)
    client.connect()
    client.login(cfg.login, cfg.password)
    return client


def log(cfg, msg):
    line = f"{datetime.datetime.now(datetime.timezone.utc).isoformat()} {msg}"
    with open(cfg.log_file, "a") as fh:
        fh.write(line + "\n")
    print(line)


def positions(client):
    """Fail closed: unreadable state raises instead of guessing flat."""
    try:
        return client.get_positions() or []
    except Exception as exc:
        raise RuntimeError(f"FAIL-CLOSED: cannot read positions: {exc!r}") from exc


def daily_pnl(client):
    try:
        summary = client.get_account_summary()
        return float(getattr(summary, "profit", 0) or 0)
    except Exception as exc:
        raise RuntimeError(f"FAIL-CLOSED: cannot read daily PnL: {exc!r}") from exc


def live_price(client, symbol):
    for tf in ("M1", "M5"):
        try:
            candles = client.get_candles(symbol, timeframe=tf, count=2)
            if candles:
                return float(candles[-1].close), tf
        except Exception:
            continue
    return None, None


def scalp_signal(client):
    candles = client.get_candles(strategy.SCALP_SYMBOL, timeframe="M15", count=500)
    if not candles or len(candles) < 40:
        return None
    closes = [float(c.close) for c in candles]
    highs = [float(c.high) for c in candles]
    lows = [float(c.low) for c in candles]
    atr = indicators.wilder_atr(highs, lows, closes)
    if atr is None:
        return None
    cross = indicators.macd_cross_signal(closes)
    direction = "BUY" if cross == 1 else ("SELL" if cross == -1 else "WAIT")
    rsi7 = indicators.rsi_wilder(closes, 7)
    rejected = None
    if direction != "WAIT" and not indicators.rsi7_filter(direction, rsi7):
        rejected = f"MACD cross {direction} rejected by RSI7 filter (rsi7={rsi7})"
        direction = "WAIT"
    last = closes[-1]
    sl, tp = strategy.round_levels(direction if direction != "WAIT" else "BUY", last, atr)
    return {"direction": direction, "close": last, "atr": atr, "sl": sl, "tp": tp,
            "bar_time": int(candles[-1].time), "rsi7": rsi7, "rejected": rejected}


def donchian_signal(client, symbol):
    candles = client.get_candles(symbol, timeframe="H1", count=30)
    if not candles or len(candles) < 22:
        return None
    closes = [float(c.close) for c in candles]
    highs = [float(c.high) for c in candles]
    lows = [float(c.low) for c in candles]
    atr = indicators.wilder_atr(highs, lows, closes)
    if atr is None:
        return None
    direction, don_hi, don_lo = indicators.donchian_signal(highs, lows, closes)
    return {"direction": direction, "close": closes[-1], "atr": atr,
            "don_hi": don_hi, "don_lo": don_lo}


def load_scalp_state(cfg):
    try:
        with open(cfg.scalp_state_file) as fh:
            state = json.load(fh)
        if isinstance(state, dict) and "streak" in state:
            return state
    except Exception:
        pass
    return None


def save_scalp_state(cfg, state):
    tmp = cfg.scalp_state_file + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(json.dumps(state))
    os.replace(tmp, cfg.scalp_state_file)
