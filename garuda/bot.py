"""CLI: setup | check | signal | scalp-signal | scalp-open | buy | sell | positions | close.

`setup` is the capital/strategy wizard: no login, no orders, it only
explains the options and saves the choice locally (state/setup.json).

Order commands are dry-run by default. Pass --execute-demo to send
an order to your DEMO account. There is no live-money mode.
"""
import argparse

from . import client as gw
from . import strategy
from . import wizard
from .config import load_config


def _scalp_open(cfg, client, execute):
    state = gw.load_scalp_state(cfg) or strategy.fresh_state()
    lot = strategy.lot_for_streak(state["streak"])
    data = gw.scalp_signal(client)
    if data is None:
        print("REJECTED: insufficient M15 data")
        return
    if data["direction"] == "WAIT":
        print(f"REJECTED: fresh M15 signal is WAIT ({data.get('rejected') or 'no cross'})")
        return
    direction, price, atr = data["direction"], data["close"], data["atr"]
    sl, tp = data["sl"], data["tp"]
    if strategy.kill_active(cfg.kill_file):
        print("REJECTED: KILL switch active")
        return
    if len(gw.positions(client)) >= strategy.MAX_POSITIONS:
        print("REJECTED: a position is already open (max 1 total)")
        return
    live, _tf = gw.live_price(client, strategy.SCALP_SYMBOL)
    if live is None:
        print("REJECTED: live price unreadable (fail closed)")
        return
    ok, why = strategy.validate_live(direction, strategy.SCALP_SYMBOL, lot,
                                     sl, price, atr, live, max_risk=None)
    gw.log(cfg, f"SCALP {direction} lot={lot} streak={state['streak']} "
                f"sl={sl} tp={tp} guard={ok} ({why}) execute={execute}")
    if not ok:
        print("REJECTED:", why)
        return
    if not execute:
        print(f"DRY-RUN: would {direction} {strategy.SCALP_SYMBOL} lot={lot} "
              f"sl={sl} tp={tp}. Re-run with --execute-demo on a DEMO account.")
        return
    fn = client.buy if direction == "BUY" else client.sell
    psl, ptp = strategy.placeholder_levels(direction, price)
    result = fn(strategy.SCALP_SYMBOL, lot, sl=psl, tp=ptp,
                comment=strategy.SCALP_COMMENT)
    gw.log(cfg, f"SCALP ORDER {direction} lot={lot} -> {result}")
    if getattr(result, "retcode", None) != 10009:
        print("BROKER REJECTED (lot NOT reduced):", result)
        return
    ticket = getattr(result, "order", None)
    fill = float(getattr(result, "price", 0) or 0) or price
    sl, tp = strategy.round_levels(direction, fill, atr)
    mod = None
    for _ in range(3):
        try:
            mod = client.modify_sl_tp(strategy.SCALP_SYMBOL, ticket, sl=sl, tp=tp)
        except Exception as exc:  # noqa: BLE001 - logged, position keeps placeholder
            mod = repr(exc)
        if getattr(mod, "retcode", None) == 10009:
            break
    gw.log(cfg, f"SCALP MODIFY ticket={ticket} fill={fill} sl={sl} tp={tp} -> {mod}")
    with open(cfg.scalp_log_file, "a") as fh:
        fh.write(f"{direction} | ticket={ticket} | lot={lot} "
                 f"streak={state['streak']} | sl={sl} tp={tp}\n")
    print("ORDER RESULT:", result)


def _donchian_order(cfg, client, symbol, direction, lot, sl, tp, execute):
    data = gw.donchian_signal(client, symbol)
    if data is None:
        print("REJECTED: insufficient H1 data")
        return
    if data["direction"] != direction:
        print(f"REJECTED: fresh H1 signal is {data['direction']}, not {direction}")
        return
    price, atr = data["close"], data["atr"]
    ok, why = strategy.check_donchian_guards(
        symbol, direction, lot, sl, tp, price,
        len(gw.positions(client)), gw.daily_pnl(client),
        strategy.kill_active(cfg.kill_file))
    gw.log(cfg, f"DONCHIAN {direction} {symbol} lot={lot} sl={sl} tp={tp} "
                f"guard={ok} ({why}) execute={execute}")
    if not ok:
        print("REJECTED:", why)
        return
    live, _tf = gw.live_price(client, symbol)
    if live is None:
        print("REJECTED: live price unreadable (fail closed)")
        return
    ok, why = strategy.validate_live(direction, symbol, lot, sl, price, atr,
                                     live, max_risk=strategy.DONCHIAN_MAX_RISK)
    if not ok:
        print("REJECTED:", why)
        return
    if not execute:
        print(f"DRY-RUN: would {direction} {symbol} lot={lot} sl={sl} tp={tp}. "
              "Re-run with --execute-demo on a DEMO account.")
        return
    fn = client.buy if direction == "BUY" else client.sell
    result = fn(symbol, lot, sl=sl, tp=tp)
    gw.log(cfg, f"DONCHIAN ORDER {direction} {symbol} -> {result}")
    print("ORDER RESULT:", result)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="garuda-mt5-bot")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_setup = sub.add_parser(
        "setup", help="wizard: choose demo capital + strategy, "
                      "with risk explained (no login, no orders)")
    p_setup.add_argument("--capital", type=float, default=None,
                         help="demo capital in USD (skip the prompt)")
    p_setup.add_argument("--strategy", choices=sorted(wizard.STRATEGIES),
                         default=None, help="skip the prompt")
    p_setup.add_argument("--config", default=wizard.DEFAULT_SETUP_PATH,
                         help="where to save the local setup JSON "
                         "(inside the current directory)")
    p_setup.add_argument("--yes", action="store_true",
                         help="save without the confirmation prompt")
    sub.add_parser("check")
    sub.add_parser("positions")
    p_sig = sub.add_parser("signal")
    p_sig.add_argument("symbol")
    sub.add_parser("scalp-signal")
    p_open = sub.add_parser("scalp-open")
    p_open.add_argument("--execute-demo", action="store_true")
    for name in ("buy", "sell"):
        p = sub.add_parser(name)
        p.add_argument("symbol")
        p.add_argument("--lot", type=float, default=0.01)
        p.add_argument("--sl", type=float, required=True)
        p.add_argument("--tp", type=float, required=True)
        p.add_argument("--execute-demo", action="store_true")
    p_close = sub.add_parser("close")
    p_close.add_argument("ticket", type=int)
    p_close.add_argument("--execute-demo", action="store_true")
    args = parser.parse_args(argv)

    if args.cmd == "setup":
        # Wizard runs before any config/login: it needs no credentials
        # and cannot place orders.
        wizard.run_wizard(path=args.config, capital=args.capital,
                          strategy=args.strategy, assume_yes=args.yes)
        return
    cfg = load_config()
    client = gw.connect(cfg)
    if args.cmd == "check":
        info = client.get_account_info()
        print(f"LOGIN OK balance={info.balance} positions={len(gw.positions(client))}")
    elif args.cmd == "positions":
        print(gw.positions(client))
    elif args.cmd == "signal":
        print(gw.donchian_signal(client, args.symbol))
    elif args.cmd == "scalp-signal":
        print(gw.scalp_signal(client))
    elif args.cmd == "scalp-open":
        _scalp_open(cfg, client, args.execute_demo)
    elif args.cmd in ("buy", "sell"):
        _donchian_order(cfg, client, args.symbol, args.cmd.upper(),
                        args.lot, args.sl, args.tp, args.execute_demo)
    elif args.cmd == "close":
        symbol = None
        for pos in gw.positions(client):
            if str(getattr(pos, "ticket", None)) == str(args.ticket):
                symbol = getattr(pos, "symbol", None)
        if symbol is None:
            print("CLOSE FAILED: ticket not among open positions")
            return
        if not args.execute_demo:
            print(f"DRY-RUN: would close {symbol} ticket={args.ticket}")
            return
        result = client.close_position(symbol, args.ticket)
        gw.log(cfg, f"CLOSE {symbol} ticket={args.ticket} -> {result}")


if __name__ == "__main__":
    main()
