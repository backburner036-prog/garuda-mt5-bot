# Garuda MT5 Bot

![Garuda](docs/garuda-banner.webp)


Built by **AKAS — Aksara Labs** (https://aksaralabs.xyz).

[![PyPI](https://img.shields.io/badge/pypi-mt5direct%20v0.3.4-orange)](https://pypi.org/project/mt5direct/) [![CI](https://github.com/backburner036-prog/garuda-mt5-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/backburner036-prog/garuda-mt5-bot/actions/workflows/ci.yml) [![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

![Garuda tick flow](docs/tick-flow.svg)


A demo-only MetaTrader 5 trading bot in Python. It talks to a broker MT5
**Web Terminal** through the free
[mt5direct](https://github.com/rhamaxv/mt5direct) client (MIT, installed
from PyPI, not vendored here), so no desktop terminal is needed.

> **DEMO ONLY. Not financial advice.**
> The scalp lane uses uncapped x2 martingale. In our own historical
> backtest that configuration went bankrupt at trade 16, and Monte Carlo
> simulation put the bankruptcy probability at **99.69%**. Martingale
> does not create an edge; it trades many small wins for a near-certain
> eventual blow-up. Run this on a demo account to learn how it behaves.
> Never run it on live money. **Demo use only: if you run this with real money, that is entirely your own decision and responsibility. The author (AKAS / Aksara Labs) is not responsible for any losses, damages, or consequences from real-money use.**
>
> This project is not affiliated with MetaQuotes. MetaTrader and MT5 are
> trademarks of MetaQuotes Ltd.

## Strategies

Two independent lanes, never mixed, **max 1 open position total**:

1. **Scalp (XAUUSD M15)** — MACD signal cross (EMA 12/26, signal EMA 9)
   plus an RSI(7) direction filter (BUY only if RSI7 > 50, SELL only if
   RSI7 < 50). Stop loss 1x ATR(14), take profit 2x ATR(14). Base lot
   0.01; after a losing scalp close the next lot doubles with **no cap**
   (0.01, 0.02, 0.04, ...), after a win it resets to 0.01. See the
   bankruptcy warning above before touching this lane.
2. **Donchian (XAUUSD + BTCUSD H1)** — Donchian-20 breakout of the
   prior 20-bar band, flat lot 0.01, SL 1x ATR / TP 2x ATR, max risk
   guard $40 per trade, daily stop -$40.

Shared integrity guards: mandatory SL/TP with RR >= 1:2, fresh-signal
revalidation, live-price revalidation (reject if live price is already
beyond SL or the signal is stale by more than 0.5x ATR), a `KILL` file
switch, fail-closed state reads (unreadable positions/PnL reject the
order instead of guessing), and unknown symbols fail closed.


## Backtest numbers (honest, not a promise)

- **Scalp XAUUSD M15** (MACD cross + RSI7 filter, SL 1xATR / TP 2xATR):
  backtest 14 Dec 2026, n=551 trades, **win rate 38.1%**, EV +0.106R
  before martingale sizing. The win rate is low because TP is 2x SL;
  the lane lives or dies on risk:reward, not on winning often.
- **Donchian H1**: backtest win rate about **36%** (n=611 on gold
  futures data), also RR-driven, with drawdowns larger than a small
  account. No configuration passed our own 70%/77% win-rate bar.
- With uncapped x2 martingale on the scalp lane, our historical run
  went bankrupt at trade 16 and Monte Carlo put bankruptcy at 99.69%.

Past backtests do not predict future results. Demo only.


> **Before you install: be careful with your money.** This bot can lose
> money fast, especially the martingale lane. Install it only on a demo
> account, watch it run, and never connect it to funds you cannot afford
> to lose. Your money, your decision, your responsibility.

## Tutorial: from zero to a demo signal

### 1. Get a free MT5 demo account

Pick any broker that offers MetaTrader 5 and open a **demo** account
(no deposit). Note three things from the broker:

- the **server name** (shown on the MT5 Web Terminal login screen),
- the **web terminal host** (the domain of that login page),
- your demo **login id** and **password**.

### 2. Install

```bash
git clone https://github.com/backburner036-prog/garuda-mt5-bot.git
cd garuda-mt5-bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure (environment only, never commit secrets)

```bash
cp .env.example .env   # then fill in your DEMO values
set -a; source .env; set +a
```

`GARUDA_DEMO_CONFIRMED=yes` is mandatory: the bot refuses to start
without it. That is a deliberate speed bump, not a guarantee — only
ever point it at a demo account.

### 4. Check the connection and read signals (no orders)

```bash
python -m garuda check          # login + balance + open positions
python -m garuda scalp-signal   # XAUUSD M15 MACD/RSI7 signal
python -m garuda signal XAUUSD  # Donchian H1 signal
python -m garuda positions
```

### 5. Dry-run an order (default, sends nothing)

```bash
python -m garuda scalp-open
python -m garuda buy XAUUSD --lot 0.01 --sl 3690 --tp 3720
```

Order commands are dry-run unless you add `--execute-demo`. Guards are
evaluated and logged either way (`state/orders.log`).

### 6. Execute on demo (only when you understand the warning above)

```bash
python -m garuda scalp-open --execute-demo
```

### 7. Kill switch

```bash
touch state/KILL   # blocks every new order until removed
```

## Tests

Pure-logic unit tests, no broker login needed:

```bash
python -m pytest tests/ -q
# or without pytest:
python -c "import tests.test_strategy as t; [getattr(t,n)() for n in dir(t) if n.startswith('test_')]; print('ok')"
```

## Layout

- `garuda/indicators.py` — EMA, MACD cross, Wilder RSI/ATR, Donchian.
- `garuda/strategy.py` — rules, martingale state, guards (pure, tested).
- `garuda/config.py` — environment-only config, demo confirmation gate.
- `garuda/client.py` — mt5direct wrapper, fail-closed state reads.
- `garuda/bot.py` — CLI, dry-run by default.

## Attribution

- [mt5direct](https://github.com/rhamaxv/mt5direct) by rhamaxv, MIT
  License — used as a pip dependency; no mt5direct code is included in
  this repository.

## License

MIT, Copyright (c) 2026 AKAS. See [LICENSE](LICENSE).

## Run it 24/7 on Sandcovery (sponsored compute)

This bot is a small Python tick: wake up, check signal, maybe place one
demo order, exit. That shape fits a scheduled sandbox perfectly, and it
is how the author runs agents like this: heavy or always-on work lives
in [Sandcovery](https://sandcovery.com) boxes, not on a laptop.

Why Sandcovery for this bot:

- **Scheduled boxes**: run the tick every 5-15 minutes on a schedule,
  no VPS to babysit, no laptop left on overnight.
- **Isolated**: your demo credentials live in the box environment,
  separate from your main machine.
- **Open-source friendly**: Sandcovery sponsors open-source projects
  with compute credits (this author's featured project is sponsored by
  Sandcovery for compute). If you maintain a public MIT/Apache repo,
  check their OSS program.

How to run Garuda on Sandcovery:

1. Create a Sandcovery account and a box (Python template).
2. In the box, clone this repo and `pip install -r requirements.txt`.
3. Set the same `.env` values from the tutorial above as box
   environment variables (`MT5_HOST`, `MT5_SERVER`, `MT5_LOGIN`,
   `MT5_PASSWORD`, `GARUDA_DEMO_CONFIRMED=yes`). Never commit them.
4. Run one tick manually first: check connection, then dry-run.
5. Schedule the tick command every 5-15 minutes in the box scheduler,
   with `--execute-demo` only after dry-run looks right.
6. Keep the `KILL` file switch in mind: create `KILL` in the repo
   folder to stop new orders instantly.

Demo account only, same warning as above. Sandcovery is a compute
provider, not a broker; you still need your own MT5 demo account.
