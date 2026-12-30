"""Pure indicator logic: EMA, MACD cross, Wilder RSI/ATR, Donchian."""


def ema_series(values, period):
    k = 2 / (period + 1)
    out = [None] * len(values)
    v = None
    for i, val in enumerate(values):
        v = val if v is None else val * k + v * (1 - k)
        if i >= period - 1:
            out[i] = v
    return out


def macd_cross_signal(closes):
    """Return 1 (bullish cross), -1 (bearish cross), or 0 (no cross)."""
    n = len(closes)
    if n < 40:
        return 0
    e12 = ema_series(closes, 12)
    e26 = ema_series(closes, 26)
    macd = [None if e26[i] is None else e12[i] - e26[i] for i in range(n)]
    filled = [v if v is not None else 0 for v in macd]
    signal = ema_series(filled, 9)
    a0, a1, b0, b1 = macd[-2], macd[-1], signal[-2], signal[-1]
    if None in (a0, a1, b0, b1):
        return 0
    if a0 <= b0 and a1 > b1:
        return 1
    if a0 >= b0 and a1 < b1:
        return -1
    return 0


def rsi_wilder(closes, period=7):
    n = len(closes)
    if n <= period:
        return None
    gain = sum(max(closes[i] - closes[i - 1], 0) for i in range(1, period + 1)) / period
    loss = sum(max(closes[i - 1] - closes[i], 0) for i in range(1, period + 1)) / period
    val = 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)
    for i in range(period + 1, n):
        d = closes[i] - closes[i - 1]
        gain = (gain * (period - 1) + max(d, 0)) / period
        loss = (loss * (period - 1) + max(-d, 0)) / period
        val = 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)
    return val


def rsi7_filter(direction, rsi7):
    if rsi7 is None:
        return False
    if direction == "BUY":
        return rsi7 > 50
    if direction == "SELL":
        return rsi7 < 50
    return False


def wilder_atr(highs, lows, closes, period=14):
    n = len(closes)
    if n <= period:
        return None
    tr = [0.0] * n
    for i in range(1, n):
        tr[i] = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]),
                    abs(lows[i] - closes[i - 1]))
    atr = sum(tr[1:period + 1]) / period
    for i in range(period + 1, n):
        atr = (atr * (period - 1) + tr[i]) / period
    return atr


def donchian_signal(highs, lows, closes, period=20):
    """Breakout of the prior `period`-bar band by the last close."""
    if len(closes) < period + 2:
        return "WAIT", None, None
    don_hi = max(highs[-period - 1:-1])
    don_lo = min(lows[-period - 1:-1])
    last = closes[-1]
    if last > don_hi:
        return "BUY", don_hi, don_lo
    if last < don_lo:
        return "SELL", don_hi, don_lo
    return "WAIT", don_hi, don_lo
