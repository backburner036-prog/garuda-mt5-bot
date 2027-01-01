"""Interactive setup wizard: choose demo capital and strategy.

Pure logic plus a small prompt loop. No broker login, no credentials,
no orders: the wizard only explains the options, warns honestly about
capital versus risk, and saves the choice to a local JSON file
(default ``state/setup.json``, already git-ignored via ``state/``).

Demo only, dry-run by default. Nothing here enables live money.
"""
import json
import os

CAPITAL_OPTIONS = (100, 500, 1000)
DEFAULT_SETUP_PATH = os.path.join("state", "setup.json")

# Historical numbers from the README backtests. Past results do not
# predict future results; they are shown so users choose with eyes open.
SCALP_WIN_RATE = 38.1          # %, n=551, 14 Dec 2026 backtest
DONCHIAN_WIN_RATE = 36.0       # %, n=611 gold futures data
MARTINGALE_BANKRUPTCY_MC = 99.69   # %, Monte Carlo, uncapped x2
STREAK_12_CAPITAL = 34987      # approx. USD needed to survive 12 losses
DONCHIAN_MAX_RISK = 40.0       # USD per trade guard
DONCHIAN_DAILY_STOP = 40.0     # USD daily stop

STRATEGIES = {
    "scalp": {
        "label": "Scalp only (XAUUSD M15, MACD + RSI7, martingale x2)",
        "symbols": "XAUUSD, 15-minute candles",
        "lot": "0.01 base, doubles after every losing close, NO cap "
               "(0.01, 0.02, 0.04, 0.08, ...), resets after a win",
        "levels": "Stop loss 1x ATR(14), take profit 2x ATR(14)",
        "win_rate": f"about {SCALP_WIN_RATE}% in our backtest (n=551); "
                    "it lives on 1:2 risk:reward, not on winning often",
        "guards": "Max 1 open position, KILL file, fresh-signal and "
                  "live-price revalidation, fail-closed state reads. "
                  "No dollar risk cap on this lane.",
        "risk": "HIGHEST RISK. Uncapped martingale went bankrupt at "
                "trade 16 in our historical run; Monte Carlo put "
                f"bankruptcy at {MARTINGALE_BANKRUPTCY_MC}%. Surviving "
                f"a 12-loss streak needs roughly ${STREAK_12_CAPITAL:,} "
                "of capital, and even that is not 'safe'.",
    },
    "donchian": {
        "label": "Donchian only (XAUUSD + BTCUSD H1 breakout, flat lot)",
        "symbols": "XAUUSD and BTCUSD, 1-hour candles",
        "lot": "Flat 0.01 every trade, never doubles",
        "levels": "Stop loss 1x ATR, take profit 2x ATR (RR >= 1:2)",
        "win_rate": f"about {DONCHIAN_WIN_RATE}% in our backtest "
                    "(n=611); also RR-driven, drawdowns can exceed a "
                    "small account",
        "guards": f"Max risk ${DONCHIAN_MAX_RISK:.0f} per trade, daily "
                  f"stop -${DONCHIAN_DAILY_STOP:.0f}, max 1 open "
                  "position, KILL file, live-price revalidation.",
        "risk": "LOWEST RISK of the three, still not safe: one max-size "
                f"loss is ${DONCHIAN_MAX_RISK:.0f}, which is 40% of a "
                "$100 account and 4% of a $1,000 account.",
    },
    "both": {
        "label": "Both lanes (max 1 position total, scalp has priority)",
        "symbols": "Scalp XAUUSD M15 first; Donchian H1 only when flat",
        "lot": "Scalp martingale x2 uncapped; Donchian flat 0.01",
        "levels": "Both lanes SL 1x ATR / TP 2x ATR",
        "win_rate": f"Scalp about {SCALP_WIN_RATE}%, Donchian about "
                    f"{DONCHIAN_WIN_RATE}% in our backtests",
        "guards": "Max 1 open position total across both lanes, KILL "
                  "file, live-price revalidation, Donchian $40 risk "
                  "guard and daily stop. Scalp lane has no dollar cap.",
        "risk": "Risk is dominated by the scalp martingale: treat this "
                "exactly like 'scalp only' for capital purposes.",
    },
}


def capital_verdict(capital, strategy):
    """Honest capital-versus-risk verdict. Returns (level, message)."""
    if capital <= 0:
        raise ValueError("capital must be positive")
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy: {strategy}")
    if strategy in ("scalp", "both"):
        return (
            "very-high-risk",
            f"${capital:,.0f} is far below the roughly "
            f"${STREAK_12_CAPITAL:,} needed to survive a 12-loss "
            "martingale streak. Expect this demo account to blow up; "
            "use it only to learn how the lane behaves. No capital "
            "makes uncapped martingale safe "
            f"(Monte Carlo bankruptcy {MARTINGALE_BANKRUPTCY_MC}%). "
            "For a small demo balance, Donchian only is the saner "
            "choice.",
        )
    pct = DONCHIAN_MAX_RISK / capital * 100
    if capital < 500:
        return (
            "too-small",
            f"One max-size Donchian loss (${DONCHIAN_MAX_RISK:.0f}) is "
            f"{pct:.0f}% of ${capital:,.0f}. That is too small to "
            "learn anything except how fast it ends. Recommended "
            "demo capital for Donchian: at least $1,000, so one "
            "max loss is about 4%.",
        )
    if capital < 1000:
        return (
            "aggressive",
            f"One max-size Donchian loss (${DONCHIAN_MAX_RISK:.0f}) is "
            f"{pct:.0f}% of ${capital:,.0f}: aggressive. $1,000+ "
            "demo capital (about 4% max risk per trade) is the "
            "recommended minimum.",
        )
    return (
        "reasonable-for-demo",
        f"One max-size Donchian loss (${DONCHIAN_MAX_RISK:.0f}) is "
        f"about {pct:.0f}% of ${capital:,.0f}. That is a reasonable "
        "demo size for learning this lane. It can still lose; demo "
        "only.",
    )


def explain_options():
    """Full English explanation of every option, for CLI and README."""
    lines = [
        "Choose your DEMO capital and strategy.",
        "Demo only. Dry-run is the default; no order is sent unless "
        "you later add --execute-demo yourself.",
        "Demo is the recommendation; this is not an invitation to "
        "trade real money. But if you choose to use a real-money "
        "account anyway, that is entirely your choice: it is your "
        "money, your decision, and your responsibility. I cannot "
        "and will not force my will on you. The author is not "
        "responsible for any losses, damages, or consequences "
        "from real-money use.",
        "",
        "Capital options: $100 / $500 / $1,000 / custom amount.",
        "Bigger demo capital does not make a strategy good; it only "
        "changes how much one loss hurts.",
        "",
    ]
    for key in ("scalp", "donchian", "both"):
        s = STRATEGIES[key]
        lines += [
            f"[{key}] {s['label']}",
            f"  Symbols : {s['symbols']}",
            f"  Lot     : {s['lot']}",
            f"  Levels  : {s['levels']}",
            f"  Win rate: {s['win_rate']}",
            f"  Guards  : {s['guards']}",
            f"  Risk    : {s['risk']}",
            "",
        ]
    lines += [
        "Honest minimums:",
        "- Donchian only: $1,000 demo recommended "
        "($40 max risk = about 4% per trade).",
        f"- Scalp / both: no safe minimum. About "
        f"${STREAK_12_CAPITAL:,} only survives a 12-loss streak; "
        "bankruptcy is still the expected end. Small balances are "
        "for learning, expect blow-up.",
    ]
    return "\n".join(lines)


def next_commands(strategy):
    if strategy == "scalp":
        return ["python -m garuda scalp-signal",
                "python -m garuda scalp-open   # dry-run, sends nothing"]
    if strategy == "donchian":
        return ["python -m garuda signal XAUUSD",
                "python -m garuda signal BTCUSD",
                "# orders stay manual + dry-run by default, e.g.:",
                "python -m garuda buy XAUUSD --lot 0.01 --sl <SL> --tp <TP>"]
    return ["python -m garuda scalp-signal   # scalp has priority",
            "python -m garuda signal XAUUSD   # Donchian only when flat",
            "python -m garuda scalp-open      # dry-run, sends nothing"]


def _safe_setup_path(path):
    """Resolve ``path`` and require it to stay inside the cwd.

    The setup path can come from CLI arguments (possibly suggested by
    an LLM agent), so it must never overwrite files elsewhere on disk.
    """
    base = os.path.realpath(os.getcwd())
    target = os.path.realpath(os.path.join(base, path))
    if target != base and not target.startswith(base + os.sep):
        raise ValueError(
            "setup path must stay inside the current directory")
    return target


def save_setup(capital, strategy, path=DEFAULT_SETUP_PATH):
    """Save the choice locally. Contains no secrets, ever."""
    path = _safe_setup_path(path)
    level, message = capital_verdict(capital, strategy)
    data = {
        "demo_only": True,
        "dry_run_default": True,
        "capital_usd": capital,
        "strategy": strategy,
        "capital_verdict": level,
        "warning": message,
    }
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    return data


def load_setup(path=DEFAULT_SETUP_PATH):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if data.get("strategy") not in STRATEGIES:
        raise ValueError("setup file has unknown strategy; re-run setup")
    if not data.get("demo_only"):
        raise ValueError("setup file is not demo-only; re-run setup")
    return data


def _ask_capital(input_fn, print_fn):
    print_fn("Demo capital:")
    for i, amount in enumerate(CAPITAL_OPTIONS, 1):
        print_fn(f"  {i}. ${amount:,}")
    print_fn(f"  {len(CAPITAL_OPTIONS) + 1}. Custom amount")
    choice = input_fn("Choose 1-4: ").strip()
    if choice in ("1", "2", "3"):
        return float(CAPITAL_OPTIONS[int(choice) - 1])
    if choice == "4":
        raw = input_fn("Custom demo capital in USD: ").strip()
        capital = float(raw.replace(",", "").replace("$", ""))
        if capital <= 0:
            raise ValueError("capital must be positive")
        return capital
    raise ValueError("invalid capital choice")


def _ask_strategy(input_fn, print_fn):
    keys = ("scalp", "donchian", "both")
    print_fn("Strategy:")
    for i, key in enumerate(keys, 1):
        print_fn(f"  {i}. {STRATEGIES[key]['label']}")
    choice = input_fn("Choose 1-3: ").strip()
    if choice not in ("1", "2", "3"):
        raise ValueError("invalid strategy choice")
    return keys[int(choice) - 1]


def run_wizard(input_fn=input, print_fn=print, path=DEFAULT_SETUP_PATH,
               capital=None, strategy=None, assume_yes=False):
    """Interactive (or flag-driven) setup. Returns saved dict or None."""
    print_fn(explain_options())
    print_fn("")
    if capital is None:
        capital = _ask_capital(input_fn, print_fn)
    if strategy is None:
        strategy = _ask_strategy(input_fn, print_fn)
    level, message = capital_verdict(capital, strategy)
    print_fn("")
    print_fn(f"You chose: ${capital:,.0f} demo capital, "
             f"strategy = {strategy}.")
    print_fn(f"Capital verdict [{level}]: {message}")
    if not assume_yes:
        answer = input_fn(
            "Demo account only, dry-run by default. "
            "Save this setup? [y/N]: ").strip().lower()
        if answer not in ("y", "yes"):
            print_fn("Not saved. Nothing was changed.")
            return None
    data = save_setup(capital, strategy, path)
    print_fn(f"Saved to {path} (local only, no secrets, do not commit).")
    print_fn("Next steps (dry-run first):")
    for cmd in next_commands(strategy):
        print_fn(f"  {cmd}")
    return data
