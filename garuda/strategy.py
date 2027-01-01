"""Strategy rules and guards. DEMO ONLY.

Scalp lane: XAUUSD M15 MACD cross + RSI(7) direction filter,
SL 1x ATR(14), TP 2x ATR(14), base lot 0.01, martingale x2 with
NO step cap after a losing scalp close, reset after a win.

Donchian lane: XAUUSD/BTCUSD H1 Donchian-20 breakout, flat lot
0.01, SL 1x ATR / TP 2x ATR, max risk guard $40.

Shared integrity guards: max 1 open position total, KILL file,
fail-closed state reads, live-price revalidation (reject beyond
SL or stale > 0.5x ATR). Unknown symbols fail closed.
"""
import math
import os

CONTRACT = {"XAUUSD": 100.0, "BTCUSD": 1.0}
BASE_LOT = 0.01
MAX_POSITIONS = 1
DONCHIAN_MAX_LOT = 0.01
DONCHIAN_MAX_RISK = 40.0
STALE_ATR = 0.5
SCALP_SYMBOL = "XAUUSD"
SCALP_COMMENT = "garuda-scalp-m15"


def round_levels(direction, price, atr, tick=0.01):
    """SL 1xATR / TP 2xATR rounded to tick, RR >= 1:2 preserved."""
    digits = 2 if math.isclose(tick, 0.01) else 5
    if direction == "BUY":
        sl = round(price - atr, digits)
        tp = round(price + 2 * atr, digits)
        while tp - price < 2 * (price - sl) - 1e-9:
            tp = round(tp + tick, digits)
    else:
        sl = round(price + atr, digits)
        tp = round(price - 2 * atr, digits)
        while price - tp < 2 * (sl - price) - 1e-9:
            tp = round(tp - tick, digits)
    return sl, tp


def placeholder_levels(direction, price, distance=60.0):
    """Wide placeholder SL/TP sent first, then modified to fill levels.

    Some brokers fill far from the candle close; a TP computed from
    the candle close can sit on the wrong side of the real fill and
    be rejected (INVALID_SLTP). Send wide, modify immediately.
    """
    if direction == "BUY":
        return round(price - distance, 2), round(price + distance, 2)
    return round(price + distance, 2), round(price - distance, 2)


def lot_for_streak(streak):
    """Martingale x2, no cap: 0->0.01, 1->0.02, 2->0.04, ..."""
    return round(BASE_LOT * (2 ** streak), 2)


def apply_outcome(streak, profit):
    if profit < 0:
        return streak + 1
    if profit > 0:
        return 0
    return streak


def fresh_state():
    return {"streak": 0, "next_lot": BASE_LOT, "counted": [], "last_ticket": None}


def update_state(state, closed_deals):
    """Idempotent martingale state update from (key, profit) deals."""
    st = {"streak": int(state.get("streak", 0)),
          "counted": list(state.get("counted", [])),
          "last_ticket": state.get("last_ticket")}
    seen = set(st["counted"])
    for key, profit in closed_deals:
        if key in seen:
            continue
        st["streak"] = apply_outcome(st["streak"], profit)
        st["counted"].append(key)
        seen.add(key)
        st["last_ticket"] = key
    st["next_lot"] = lot_for_streak(st["streak"])
    return st


def validate_live(direction, symbol, lot, sl, price, atr, live, max_risk=None):
    """Live-price guard. max_risk=None means no dollar cap (scalp lane)."""
    if symbol not in CONTRACT:
        return False, f"{symbol} out of scope (fail closed)"
    if direction == "SELL" and live >= sl:
        return False, f"live price {live} already beyond SL {sl}"
    if direction == "BUY" and live <= sl:
        return False, f"live price {live} already beyond SL {sl}"
    risk_live = abs(live - sl) * lot * CONTRACT[symbol]
    if max_risk is not None and risk_live > max_risk:
        return False, f"live risk ${risk_live:.2f} > max ${max_risk}"
    adverse = (live - price) if direction == "SELL" else (price - live)
    if adverse > STALE_ATR * atr + 1e-9:
        return False, (f"stale signal: live moved ${adverse:.2f} against "
                       f"(> {STALE_ATR}xATR) from signal close {price}")
    return True, f"OK live={live} risk_live=${risk_live:.2f}"


def check_donchian_guards(symbol, direction, lot, sl, tp, price,
                          open_positions, daily_pnl, kill_active):
    if kill_active:
        return False, "KILL switch active"
    if symbol not in CONTRACT:
        return False, f"{symbol} out of scope (XAUUSD/BTCUSD only)"
    if lot > DONCHIAN_MAX_LOT:
        return False, f"lot {lot} > max {DONCHIAN_MAX_LOT}"
    if open_positions >= MAX_POSITIONS:
        return False, f"already {open_positions} open position(s)"
    if sl is None:
        return False, "SL is mandatory"
    risk = abs(price - sl) * lot * CONTRACT[symbol]
    if risk > DONCHIAN_MAX_RISK:
        return False, f"risk ${risk:.2f} > max ${DONCHIAN_MAX_RISK}"
    if tp is None or abs(tp - price) < 2 * abs(price - sl):
        return False, "TP must satisfy RR >= 1:2"
    if daily_pnl <= -40.0:
        return False, "daily stop reached"
    return True, f"OK risk=${risk:.2f}"


def kill_active(path):
    return os.path.exists(path)
