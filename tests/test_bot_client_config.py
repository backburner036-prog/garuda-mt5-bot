"""Mock-only tests for config, client wrapper, and CLI order paths.

No broker, no network, no credentials: a fake client stands in for
mt5direct and every order path is exercised in dry-run or against
the fake. These tests pin the fail-closed guards (KILL switch, max
1 position, unreadable live price, broker rejection) so a refactor
cannot silently turn a rejection into an order.
"""
import json
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from garuda import bot, client as gw, indicators, strategy, wizard
from garuda.config import Config, load_config


def make_cfg(tmp_path):
    return Config(host="h", server="s", login=1, password="dummy",
                  state_dir=str(tmp_path), demo_confirmed=True)


def candle(close, time=0):
    return SimpleNamespace(open=close, high=close + 1, low=close - 1,
                           close=close, time=time)


class FakeClient:
    """Records orders instead of sending them."""

    def __init__(self, candles=None, positions=None, profit=0.0,
                 retcode=10009, modify_retcode=10009):
        self._candles = candles if candles is not None else []
        self._positions = positions or []
        self._profit = profit
        self.retcode = retcode
        self.modify_retcode = modify_retcode
        self.orders = []
        self.modifies = []
        self.closed = []

    def get_candles(self, symbol, timeframe=None, count=None):
        return self._candles[-count:] if count else self._candles

    def get_positions(self):
        return self._positions

    def get_account_summary(self):
        return SimpleNamespace(profit=self._profit)

    def get_account_info(self):
        return SimpleNamespace(balance=1000.0)

    def buy(self, symbol, lot, sl=None, tp=None, comment=None):
        self.orders.append(("BUY", symbol, lot, sl, tp))
        return SimpleNamespace(retcode=self.retcode, order=42, price=3700.0)

    def sell(self, symbol, lot, sl=None, tp=None, comment=None):
        self.orders.append(("SELL", symbol, lot, sl, tp))
        return SimpleNamespace(retcode=self.retcode, order=43, price=3700.0)

    def modify_sl_tp(self, symbol, ticket, sl=None, tp=None):
        self.modifies.append((symbol, ticket, sl, tp))
        return SimpleNamespace(retcode=self.modify_retcode)

    def close_position(self, symbol, ticket):
        self.closed.append((symbol, ticket))
        return SimpleNamespace(retcode=10009)


# ---- config -----------------------------------------------------------

def test_config_paths(tmp_path):
    cfg = make_cfg(tmp_path)
    assert cfg.kill_file.endswith("KILL")
    assert cfg.log_file.endswith("orders.log")
    assert cfg.scalp_state_file.endswith("scalp-state.json")
    assert cfg.scalp_log_file.endswith("scalp-trades.log")


def test_load_config_refuses_without_demo_confirmation(monkeypatch):
    monkeypatch.delenv("GARUDA_DEMO_CONFIRMED", raising=False)
    with pytest.raises(SystemExit):
        load_config()


def test_load_config_missing_login_env(monkeypatch, tmp_path):
    monkeypatch.setenv("GARUDA_DEMO_CONFIRMED", "yes")
    for var in ("MT5_HOST", "MT5_SERVER", "MT5_LOGIN", "MT5_PASSWORD"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(SystemExit):
        load_config()


def test_load_config_ok_and_no_login_mode(monkeypatch, tmp_path):
    monkeypatch.setenv("GARUDA_DEMO_CONFIRMED", "YES")
    monkeypatch.setenv("GARUDA_STATE_DIR", str(tmp_path / "state"))
    cfg = load_config(require_login=False)
    assert cfg.login == 0 and cfg.demo_confirmed is True
    monkeypatch.setenv("MT5_HOST", "host")
    monkeypatch.setenv("MT5_SERVER", "server")
    monkeypatch.setenv("MT5_LOGIN", "12345")
    monkeypatch.setenv("MT5_PASSWORD", "dummy")
    cfg = load_config()
    assert (cfg.host, cfg.server, cfg.login) == ("host", "server", 12345)


# ---- client wrapper ---------------------------------------------------

def test_connect_missing_mt5direct(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "mt5direct", None)
    with pytest.raises(SystemExit):
        gw.connect(make_cfg(tmp_path))


def test_connect_with_fake_module(tmp_path, monkeypatch):
    calls = []

    class FakeMT5:
        def __init__(self, host, server):
            calls.append(("init", host, server))

        def connect(self):
            calls.append(("connect",))

        def login(self, login, password):
            calls.append(("login", login))

    monkeypatch.setitem(sys.modules, "mt5direct",
                        SimpleNamespace(MT5Client=FakeMT5))
    client = gw.connect(make_cfg(tmp_path))
    assert isinstance(client, FakeMT5)
    assert calls == [("init", "h", "s"), ("connect",), ("login", 1)]


def test_log_writes_file(tmp_path, capsys):
    cfg = make_cfg(tmp_path)
    gw.log(cfg, "hello")
    assert "hello" in open(cfg.log_file).read()
    assert "hello" in capsys.readouterr().out


def test_positions_fail_closed():
    class Broken:
        def get_positions(self):
            raise ConnectionError("down")

    with pytest.raises(RuntimeError):
        gw.positions(Broken())
    assert gw.positions(FakeClient(positions=None)) == []
    pos = [SimpleNamespace(ticket=1)]
    assert gw.positions(FakeClient(positions=pos)) == pos


def test_daily_pnl_fail_closed_and_value():
    class Broken:
        def get_account_summary(self):
            raise ConnectionError("down")

    with pytest.raises(RuntimeError):
        gw.daily_pnl(Broken())
    assert gw.daily_pnl(FakeClient(profit=-12.5)) == -12.5
    assert gw.daily_pnl(FakeClient(profit=None)) == 0.0


def test_live_price_fallback_and_none():
    assert gw.live_price(FakeClient([candle(3700.0)]), "XAUUSD") == (3700.0, "M1")

    class Flaky:
        def get_candles(self, symbol, timeframe=None, count=None):
            if timeframe == "M1":
                raise ConnectionError("down")
            return [candle(3699.0)]

    assert gw.live_price(Flaky(), "XAUUSD") == (3699.0, "M5")
    assert gw.live_price(FakeClient([]), "XAUUSD") == (None, None)


def test_scalp_signal_insufficient_and_wait():
    assert gw.scalp_signal(FakeClient([candle(100.0)] * 10)) is None
    flat = [candle(3700.0, time=i) for i in range(60)]
    data = gw.scalp_signal(FakeClient(flat))
    assert data["direction"] == "WAIT"
    assert data["sl"] < data["close"] < data["tp"]


def test_scalp_signal_rsi_rejection(monkeypatch):
    candles = [candle(3700.0 + i, time=i) for i in range(60)]
    monkeypatch.setattr(gw.indicators, "macd_cross_signal", lambda closes: 1)
    monkeypatch.setattr(gw.indicators, "rsi7_filter", lambda d, r: False)
    data = gw.scalp_signal(FakeClient(candles))
    assert data["direction"] == "WAIT"
    assert "RSI7" in data["rejected"]


def test_donchian_signal_paths():
    assert gw.donchian_signal(FakeClient([candle(100.0)] * 5), "XAUUSD") is None
    candles = [candle(100.0, time=i) for i in range(25)] + [candle(110.0, time=25)]
    data = gw.donchian_signal(FakeClient(candles), "XAUUSD")
    assert data["direction"] == "BUY" and data["atr"] > 0


def test_scalp_state_roundtrip_and_corrupt(tmp_path):
    cfg = make_cfg(tmp_path)
    assert gw.load_scalp_state(cfg) is None
    gw.save_scalp_state(cfg, {"streak": 2})
    assert gw.load_scalp_state(cfg) == {"streak": 2}
    with open(cfg.scalp_state_file, "w") as fh:
        fh.write("{broken")
    assert gw.load_scalp_state(cfg) is None
    with open(cfg.scalp_state_file, "w") as fh:
        json.dump({"nope": 1}, fh)
    assert gw.load_scalp_state(cfg) is None


# ---- indicators / strategy edges -------------------------------------

def test_indicator_edges():
    assert indicators.macd_cross_signal([100.0] * 10) == 0
    down = [200.0 - i for i in range(60)]
    assert indicators.rsi_wilder(down, 7) == 0.0
    assert indicators.rsi_wilder([100.0] * 5, 7) is None
    assert indicators.rsi7_filter("SELL", 40) is True
    assert indicators.rsi7_filter("WAIT", 40) is False
    assert indicators.wilder_atr([1] * 5, [1] * 5, [1] * 5) is None
    assert indicators.donchian_signal([1] * 5, [1] * 5, [1] * 5) == ("WAIT", None, None)
    closes = [100.0] * 25 + [90.0]
    direction, _, _ = indicators.donchian_signal(
        [c + 1 for c in closes], [c - 1 for c in closes], closes)
    assert direction == "SELL"
    closes = [100.0] * 26
    direction, _, _ = indicators.donchian_signal(
        [c + 1 for c in closes], [c - 1 for c in closes], closes)
    assert direction == "WAIT"


def test_strategy_guard_edges(tmp_path):
    assert strategy.placeholder_levels("BUY", 3700.0) == (3640.0, 3760.0)
    assert strategy.placeholder_levels("SELL", 3700.0) == (3760.0, 3640.0)
    assert strategy.apply_outcome(2, 0.0) == 2
    ok, _ = strategy.validate_live("SELL", "XAUUSD", 0.01, 3710, 3700, 5, 3711)
    assert ok is False  # live beyond SL
    ok, _ = strategy.validate_live("BUY", "XAUUSD", 0.01, 3690, 3700, 5, 3695,
                                   max_risk=1.0)
    assert ok is False  # risk cap
    ok, why = strategy.validate_live("BUY", "XAUUSD", 0.01, 3690, 3700, 2, 3696)
    assert ok is False and "stale" in why
    base = ("XAUUSD", "BUY", 0.01, 3690, 3720, 3700, 0, 0.0, False)
    assert strategy.check_donchian_guards("EURUSD", *base[1:])[0] is False
    assert strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.02, 3690, 3720, 3700, 0, 0.0, False)[0] is False
    assert strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.01, None, 3720, 3700, 0, 0.0, False)[0] is False
    assert strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.01, 3690, 3705, 3700, 0, 0.0, False)[0] is False
    assert strategy.check_donchian_guards(
        "XAUUSD", "BUY", 0.01, 3690, 3720, 3700, 0, -40.0, False)[0] is False
    kill = tmp_path / "KILL"
    assert strategy.kill_active(str(kill)) is False
    kill.write_text("stop")
    assert strategy.kill_active(str(kill)) is True


def test_wizard_edges(tmp_path):
    assert "scalp-open" in wizard.next_commands("scalp")[1]
    assert any("BTCUSD" in c for c in wizard.next_commands("donchian"))
    assert any("priority" in c for c in wizard.next_commands("both"))
    bad = tmp_path / "setup.json"
    bad.write_text(json.dumps({"strategy": "nope", "demo_only": True}))
    with pytest.raises(ValueError):
        wizard.load_setup(str(bad))
    bad.write_text(json.dumps({"strategy": "scalp", "demo_only": False}))
    with pytest.raises(ValueError):
        wizard.load_setup(str(bad))
    with pytest.raises(ValueError):
        wizard._ask_capital(lambda prompt: "9", lambda *a: None)
    with pytest.raises(ValueError):
        wizard._ask_capital(lambda prompt: "4", lambda *a: None) \
            if False else wizard._ask_strategy(lambda prompt: "9", lambda *a: None)


# ---- bot order paths (fake client only) -------------------------------

def scalp_data(direction="BUY"):
    sl, tp = (3695.0, 3710.0) if direction == "BUY" else (3705.0, 3690.0)
    return {"direction": direction, "close": 3700.0, "atr": 5.0,
            "sl": sl, "tp": tp, "rejected": None}


def test_scalp_open_rejections(tmp_path, monkeypatch, capsys):
    cfg = make_cfg(tmp_path)
    fake = FakeClient([candle(3700.0)])
    monkeypatch.setattr(bot.gw, "scalp_signal", lambda client: None)
    bot._scalp_open(cfg, fake, execute=True)
    monkeypatch.setattr(bot.gw, "scalp_signal",
                        lambda client: scalp_data("WAIT"))
    bot._scalp_open(cfg, fake, execute=True)
    monkeypatch.setattr(bot.gw, "scalp_signal", lambda client: scalp_data())
    open(cfg.kill_file, "w").write("stop")
    bot._scalp_open(cfg, fake, execute=True)
    os.remove(cfg.kill_file)
    busy = FakeClient([candle(3700.0)],
                      positions=[SimpleNamespace(ticket=1, symbol="XAUUSD")])
    bot._scalp_open(cfg, busy, execute=True)
    monkeypatch.setattr(bot.gw, "live_price", lambda c, s: (None, None))
    bot._scalp_open(cfg, fake, execute=True)
    assert fake.orders == [] and busy.orders == []
    assert capsys.readouterr().out.count("REJECTED") == 5


def test_scalp_open_dry_run_and_execute(tmp_path, monkeypatch, capsys):
    cfg = make_cfg(tmp_path)
    fake = FakeClient([candle(3700.0)])
    monkeypatch.setattr(bot.gw, "scalp_signal", lambda client: scalp_data())
    bot._scalp_open(cfg, fake, execute=False)
    assert fake.orders == []
    assert "DRY-RUN" in capsys.readouterr().out
    bot._scalp_open(cfg, fake, execute=True)
    assert len(fake.orders) == 1 and fake.orders[0][0] == "BUY"
    assert len(fake.modifies) == 1
    assert "ticket=42" in open(cfg.scalp_log_file).read()


def test_scalp_open_broker_rejection_and_modify_retry(tmp_path, monkeypatch):
    cfg = make_cfg(tmp_path)
    monkeypatch.setattr(bot.gw, "scalp_signal", lambda client: scalp_data("SELL"))
    rejected = FakeClient([candle(3700.0)], retcode=10004)
    bot._scalp_open(cfg, rejected, execute=True)
    assert len(rejected.orders) == 1 and rejected.modifies == []

    flaky = FakeClient([candle(3700.0)], modify_retcode=10004)
    bot._scalp_open(cfg, flaky, execute=True)
    assert len(flaky.modifies) == 3  # retries, keeps placeholder levels


def donchian_data(direction="BUY"):
    return {"direction": direction, "close": 3700.0, "atr": 10.0,
            "don_hi": 3699.0, "don_lo": 3680.0}


def test_donchian_order_paths(tmp_path, monkeypatch, capsys):
    cfg = make_cfg(tmp_path)
    fake = FakeClient([candle(3700.0)])
    args = (cfg, fake, "XAUUSD", "BUY", 0.01, 3690.0, 3720.0)
    monkeypatch.setattr(bot.gw, "donchian_signal", lambda c, s: None)
    bot._donchian_order(*args, execute=True)
    monkeypatch.setattr(bot.gw, "donchian_signal",
                        lambda c, s: donchian_data("SELL"))
    bot._donchian_order(*args, execute=True)
    monkeypatch.setattr(bot.gw, "donchian_signal",
                        lambda c, s: donchian_data())
    bot._donchian_order(cfg, fake, "XAUUSD", "BUY", 0.01, 3600.0, 3900.0,
                        execute=True)  # guard: risk too large
    monkeypatch.setattr(bot.gw, "live_price", lambda c, s: (None, None))
    bot._donchian_order(*args, execute=True)
    monkeypatch.setattr(bot.gw, "live_price", lambda c, s: (3600.0, "M1"))
    bot._donchian_order(*args, execute=True)  # live beyond SL
    monkeypatch.setattr(bot.gw, "live_price", lambda c, s: (3700.0, "M1"))
    bot._donchian_order(*args, execute=False)
    assert fake.orders == []
    bot._donchian_order(*args, execute=True)
    assert len(fake.orders) == 1
    out = capsys.readouterr().out
    assert out.count("REJECTED") == 5 and "DRY-RUN" in out


def test_main_commands(tmp_path, monkeypatch, capsys):
    cfg = make_cfg(tmp_path)
    fake = FakeClient([candle(3700.0)],
                      positions=[SimpleNamespace(ticket=7, symbol="XAUUSD")])
    monkeypatch.setattr(bot, "load_config", lambda: cfg)
    monkeypatch.setattr(bot.gw, "connect", lambda c: fake)
    monkeypatch.setattr(bot.gw, "donchian_signal", lambda c, s: donchian_data())
    monkeypatch.setattr(bot.gw, "scalp_signal", lambda c: scalp_data())
    bot.main(["check"])
    bot.main(["positions"])
    bot.main(["signal", "XAUUSD"])
    bot.main(["scalp-signal"])
    bot.main(["close", "99"])            # ticket not open
    bot.main(["close", "7"])             # dry-run
    assert fake.closed == []
    bot.main(["close", "7", "--execute-demo"])
    assert fake.closed == [("XAUUSD", 7)]
    out = capsys.readouterr().out
    assert "LOGIN OK" in out and "CLOSE FAILED" in out and "DRY-RUN" in out


def test_main_setup_skips_login(tmp_path, monkeypatch):
    saved = {}
    monkeypatch.setattr(bot.wizard, "run_wizard",
                        lambda **kw: saved.update(kw))
    bot.main(["setup", "--capital", "500", "--strategy", "scalp",
              "--config", str(tmp_path / "setup.json"), "--yes"])
    assert saved["capital"] == 500.0 and saved["strategy"] == "scalp"


def test_scalp_modify_exception_keeps_placeholder(tmp_path, monkeypatch):
    cfg = make_cfg(tmp_path)
    monkeypatch.setattr(bot.gw, "scalp_signal", lambda client: scalp_data())

    class Exploding(FakeClient):
        def modify_sl_tp(self, symbol, ticket, sl=None, tp=None):
            raise ConnectionError("down")

    fake = Exploding([candle(3700.0)])
    bot._scalp_open(cfg, fake, execute=True)
    assert len(fake.orders) == 1
    assert "ticket=42" in open(cfg.scalp_log_file).read()


def test_main_scalp_open_and_buy_dry_run(tmp_path, monkeypatch, capsys):
    cfg = make_cfg(tmp_path)
    fake = FakeClient([candle(3700.0)])
    monkeypatch.setattr(bot, "load_config", lambda: cfg)
    monkeypatch.setattr(bot.gw, "connect", lambda c: fake)
    monkeypatch.setattr(bot.gw, "scalp_signal", lambda c: scalp_data())
    monkeypatch.setattr(bot.gw, "donchian_signal", lambda c, s: donchian_data())
    bot.main(["scalp-open"])
    bot.main(["buy", "XAUUSD", "--lot", "0.01", "--sl", "3690", "--tp", "3720"])
    assert fake.orders == []
    assert capsys.readouterr().out.count("DRY-RUN") == 2
