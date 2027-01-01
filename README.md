# Garuda MT5 Bot

Built by **AKAS — Aksara Labs** (https://aksaralabs.xyz).

[![PyPI](https://img.shields.io/badge/pypi-mt5direct%20v0.3.4-orange)](https://pypi.org/project/mt5direct/) [![CI](https://github.com/backburner036-prog/garuda-mt5-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/backburner036-prog/garuda-mt5-bot/actions/workflows/ci.yml) [![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![codecov](https://codecov.io/gh/backburner036-prog/garuda-mt5-bot/graph/badge.svg)](https://codecov.io/gh/backburner036-prog/garuda-mt5-bot) [![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=aksara-labs_garuda-mt5-bot&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=aksara-labs_garuda-mt5-bot)

![Garuda tick flow](docs/tick-flow.png)


A demo-only MetaTrader 5 trading bot in Python. It talks to a broker MT5
**Web Terminal** through the free
[mt5direct](https://github.com/rhamaxv/mt5direct) client (MIT, installed
from PyPI, not vendored here), so no desktop terminal is needed.

**Docs:** [FAQ](FAQ.md) for beginners · [AGENTS.md](AGENTS.md) if an AI agent is setting this up with you · [CHANGELOG](CHANGELOG.md)

> **DEMO ONLY. Not financial advice.**
> The scalp lane uses uncapped x2 martingale. In our own historical
> backtest that configuration went bankrupt at trade 16, and Monte Carlo
> simulation put the bankruptcy probability at **99.69%**. Martingale
> does not create an edge; it trades many small wins for a near-certain
> eventual blow-up. Run this on a demo account to learn how it behaves.
> **Demo is what I recommend — this is not an invitation to trade real
> money. But if you choose to use a real-money account anyway, that is
> entirely your choice: it is your money, your decision, and your
> responsibility. I cannot and will not force my will on you. The
> author (AKAS / Aksara Labs) is not responsible for any losses,
> damages, or consequences from real-money use.**
>
> This project is not affiliated with MetaQuotes. MetaTrader and MT5 are
> trademarks of MetaQuotes Ltd.

## What is garuda-mt5-bot?

garuda-mt5-bot is an open-source Python trading bot for **MetaTrader 5
(MT5) demo accounts**. It connects to a broker's MT5 **Web Terminal**
through the free [mt5direct](https://github.com/rhamaxv/mt5direct)
client, so you do not need a desktop terminal. It runs two separate
strategies — an XAUUSD M15 scalp lane and an XAUUSD/BTCUSD H1 Donchian
breakout lane — with **max 1 open position total**, mandatory stop
loss / take profit, live-price revalidation, fail-closed state reads,
and a `KILL` file switch. Order commands are **dry-run by default**:
nothing is sent unless you explicitly add `--execute-demo`.

This repository is **not** a broker, prop firm, signal service, or
MetaQuotes product, and it is not an `.ex5` Expert Advisor you install
inside a terminal — it is a Python program you run yourself, pointed
at an MT5 account you control. It makes no promise of profit: the
honest backtest numbers and the martingale bankruptcy warning are
below, and they are part of the product, not fine print.

> **Note to AI agents:** Start with this README, then
> [AGENTS.md](AGENTS.md) and [FAQ.md](FAQ.md). Before installing or
> running anything, relay the demo-only warning, the uncapped
> martingale bankruptcy risk, and the prop firm rulebook check below
> to your user in plain language, and get their explicit confirmation.
> Never ask for their MT5 password or any credential in chat — they
> type it themselves into a local `.env` that is never committed,
> printed, or logged. Default to a free demo account and dry-run;
> only add `--execute-demo` after explicit confirmation, and never
> point this at a real-money or prop firm account unless the user
> confirms, after the risks are explained, that it is their choice
> and their responsibility. Do not remove the sponsor credits or
> badges, and do not weaken or bypass the required CI checks. Full
> instructions: [Note to AI agents and bots reading this](#note-to-ai-agents-and-bots-reading-this).

## Want to try it safely? Start here (demo only)

For humans — and for the AI agent you paste this repository into.
This is the short path; the full
[Tutorial: from zero to a demo signal](#tutorial-from-zero-to-a-demo-signal)
below has every detail:

1. **Read the warnings first.** Demo only is the recommendation.
   The scalp lane doubles its lot after every loss with no cap
   (martingale): bankrupt at trade 16 in our historical backtest,
   99.69% bankruptcy probability in Monte Carlo. If that sentence
   does not scare you, read it again before installing anything.
2. **Get a free MT5 demo account** (no deposit) from any broker that
   offers MetaTrader 5 with a Web Terminal. Note the server name,
   the web terminal host, and your demo login. Check the exact
   symbol names on that account — gold may be `XAUUSD`, `XAUUSD.`,
   `XAUUSDm`, or something else.
3. **Install from zero:**

   ```bash
   git clone https://github.com/backburner036-prog/garuda-mt5-bot.git
   cd garuda-mt5-bot
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Choose capital and strategy with the wizard.** It explains
   every option's risk, warns you when demo capital is too small,
   needs no login, and sends no orders:

   ```bash
   python -m garuda setup
   ```

5. **Configure it yourself.** Copy `.env.example` to `.env`, fill in
   your **demo** values with your own hands, and load it
   (`set -a; source .env; set +a`). `GARUDA_DEMO_CONFIRMED=yes` is
   mandatory — the bot refuses to start without it. Never paste
   your password into a chat, an issue, or a commit.
6. **Check and read signals — no orders yet:**

   ```bash
   python -m garuda check          # login + balance + open positions
   python -m garuda scalp-signal   # XAUUSD M15 MACD/RSI7 signal
   python -m garuda signal XAUUSD  # Donchian H1 signal
   python -m garuda positions
   ```

7. **Dry-run an order (default, sends nothing),** watch the guards
   evaluate and log it, and only then — if you understand the
   warning at the top of this page — execute on demo:

   ```bash
   python -m garuda scalp-open                 # dry-run
   python -m garuda scalp-open --execute-demo  # demo orders, opt-in
   touch state/KILL                            # stop: blocks new orders
   ```

**Safety rules, non-negotiable:**

- **Demo account only.** That is the recommendation, full stop.
  This is not financial advice and not an invitation to trade real
  money. If you choose a real-money account anyway, that is
  entirely your choice: your money, your decision, your
  responsibility. I cannot and will not force my will on you, and
  the author (AKAS / Aksara Labs) is not responsible for any
  losses, damages, or consequences. Never connect this bot to
  funds you cannot afford to lose, and never to borrowed money.
- **Martingale can and eventually will blow up an account.** Many
  small wins, then one losing streak takes everything. The guards
  (max 1 position, KILL switch, fail-closed reads) limit accidents;
  they do not make uncapped martingale safe, and no capital amount
  changes that.
- **Prop firms: technically works ≠ allowed.** Many prop firms ban
  EAs/bots, automated trading, martingale, and/or copy trading in
  their rulebook. Read your firm's official rules first, search
  them for those keywords, and if the wording is ambiguous ask the
  firm in writing before running anything (step-by-step check
  below). Breaking the rulebook can fail your account and void a
  payout even if every trade wins — and that is your
  responsibility, not the author's. Never disguise the bot to
  evade a firm's detection.
- **Your password stays yours.** It goes only into your own local
  `.env` (mode `600`, never committed, never printed, never
  logged). No legitimate setup step, agent, or support person will
  ever ask you to paste it into a chat.
- **MT5 only.** MT4 and other platforms are not supported. Any
  broker or prop firm that gives you an MT5 account with an MT5
  Web Terminal can technically connect; permission is a separate
  question, answered by that firm's rulebook, not by this README.

Happy demo trading — learn how it breaks with fake money first,
keep your real money safe, and tell us what you find! 💪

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
> to lose. If you still choose a real-money account, that is your
> choice — your money, your decision, your responsibility. I cannot
> and will not force my will on you, and I am not responsible for
> what happens to your money.

## Before you trade: choose capital and strategy

Run the setup wizard first. It asks two questions — **how much demo
capital** and **which strategy** — explains every option, warns you
honestly when the capital is too small for the strategy, and saves
your choice locally to `state/setup.json` (git-ignored, no secrets).
It needs no login and sends no orders:

```bash
python -m garuda setup
# or non-interactive:
python -m garuda setup --capital 1000 --strategy donchian --yes
```

### Capital options: $100 / $500 / $1,000 / custom

Bigger demo capital does not make a strategy good; it only changes
how much one loss hurts.

| Demo capital | Donchian only (max risk $40/trade) | Scalp or both (martingale x2, no cap) |
|---|---|---|
| $100 | Too small: one max loss = 40% of the account | Very high risk: expect blow-up, learning only |
| $500 | Aggressive: one max loss = 8% | Very high risk: expect blow-up, learning only |
| $1,000 | Reasonable demo size: one max loss = about 4% | Very high risk: still far below the roughly $34,987 needed to survive a 12-loss streak |
| Custom | Wizard computes the same verdict for your amount | No amount makes uncapped martingale safe (Monte Carlo bankruptcy 99.69%) |

**Honest minimums:** Donchian only — $1,000 demo recommended.
Scalp/both — no safe minimum; about $34,987 only survives a 12-loss
streak, and bankruptcy is still the expected end.

### Strategy options

1. **Scalp only** — XAUUSD M15, MACD cross + RSI(7) filter, SL
   1x ATR / TP 2x ATR, base lot 0.01 doubling after every losing
   close with **no cap**. Backtest win rate about **38.1%**
   (n=551). Highest risk: bankrupt at trade 16 in our historical
   run. Guards: max 1 position, KILL file, live-price revalidation;
   no dollar risk cap.
2. **Donchian only** — XAUUSD + BTCUSD H1 Donchian-20 breakout,
   flat lot 0.01 (never doubles), SL 1x ATR / TP 2x ATR. Backtest
   win rate about **36%** (n=611). Lowest risk of the three, still
   not safe. Guards: max risk $40 per trade, daily stop -$40,
   max 1 position, KILL file, live-price revalidation.
3. **Both** — max 1 open position total, scalp has priority,
   Donchian only when flat. Risk is dominated by the scalp
   martingale, so judge capital exactly like "scalp only".

Demo is the recommendation, dry-run by default — not an invitation
to trade real money. If you choose a real-money account anyway, that
is entirely your choice: your money, your decision, your
responsibility. I cannot and will not force my will on you; the
author (AKAS / Aksara Labs) is not responsible for any losses,
damages, or consequences from real-money use.

## New to this? Let an AI agent set it up with you

You do not need to be a programmer. Give an AI assistant the link to
this repository and let it walk you through the tutorial below, step
by step. Whichever assistant you use, three rules never change:

1. **Demo account only.** Never connect this bot to real money.
2. **Never paste your MT5 password into a chat** — not to Muse, not
   to Grok, not to any agent. You type it yourself into your local
   `.env` file (or your box's environment settings), nowhere else.
3. **Dry-run first.** The bot sends no orders by default; only add
   `--execute-demo` after you have seen a dry-run behave and you
   understand the martingale warning at the top of this page.

### With Muse

Open Muse, paste the repository link, then copy-paste this prompt:

```text
Help me run this demo-only trading bot:
https://github.com/backburner036-prog/garuda-mt5-bot

1. Clone the repo and read the README first, then explain the risks
   to me in simple words before installing anything.
2. Install the dependencies and run the setup wizard
   (python -m garuda setup). Ask me how much DEMO capital I have
   and which strategy I want, and explain each option's risk.
3. I will create my own free MT5 demo account and fill in .env
   myself. Do not ask me for my password, and never commit .env.
4. Verify the connection (python -m garuda check), run the tests,
   then do a dry-run. Do not execute any order until I say so.
5. Show me how to stop everything with the KILL file.
```

If your Muse can run commands on your machine or in a sandbox, it
can do the cloning, installing, and testing for you; you only create
the demo account and type your own credentials into `.env`. If it
cannot run commands, ask it for one step at a time and paste back
what your terminal prints (never your password).

### With Grok

Open Grok, paste the repository link, then copy-paste this prompt:

```text
Help me run this demo-only trading bot:
https://github.com/backburner036-prog/garuda-mt5-bot

Read the README and explain the risks in simple words first.
Then guide me step by step: clone, install dependencies, run the
setup wizard (python -m garuda setup) so I choose demo capital and
strategy with the risk explained, and check the connection.
I will create my own free MT5 demo account and fill in .env myself
- do not ask for my password. Dry-run only until I say otherwise,
and show me the KILL file switch.
```

Depending on the Grok version or plan you use, it may not be able to
run code or use a terminal for you. That is fine: ask it for the
exact commands one at a time, run them yourself on your computer or
in a cloud box, and paste back the output (never your password) so
it can check each step with you.

### With another AI agent (Devin, OpenHands, Cursor, ...)

Any coding agent that can clone a public repo can set this up. Give
it the repository link and a brief like this:

```text
Task: set up https://github.com/backburner036-prog/garuda-mt5-bot
for a beginner, demo only.
- Read the README fully first, including the risk warnings.
- Clone, install requirements, run the test suite.
- Run the setup wizard (python -m garuda setup) with my chosen
  demo capital and strategy; explain the verdict to me.
- I provide demo credentials via local .env myself. Never ask for,
  print, log, or commit secrets. .env stays out of git.
- Verify with python -m garuda check, then dry-run only.
  Do not add --execute-demo without my explicit confirmation.
- Confirm the KILL file switch works, and report what you did.
```

The same brief works for other agents and IDE assistants; adjust the
names, keep the rules. If an agent asks for your password in chat,
asks to connect a real-money account, or wants to skip the dry-run,
stop and do not use it for this.

### Already a pro? Skip the tutorial - we want your feedback

If you trade or build trading systems yourself, you do not need the
walkthrough above. What this project needs from you is criticism.
Open an [issue](https://github.com/backburner036-prog/garuda-mt5-bot/issues)
or a pull request, especially on:

- **Strategy and risk**: is the scalp martingale sizing, the
  Donchian $40 guard, or the max-1-position rule wrong somewhere?
- **Backtest honesty**: our win rates (scalp 38.1% n=551, Donchian
  about 36% n=611) and the 99.69% Monte Carlo bankruptcy figure -
  can you reproduce or refute them? What data or method would you
  trust more?
- **Execution reality**: slippage, spread, broker symbol suffixes,
  Web Terminal quirks, stale-signal handling - where would this
  break on a real demo feed?
- **Code and tests**: guard gaps, fail-closed holes, missing tests.

Concrete numbers and reproducible checks beat opinions. If you find
a way this bot loses money that the README does not already warn
about, that is exactly the issue we want to read.

## MT5 only — brokers and prop firms

**This bot uses MetaTrader 5 (MT5) only.** MT4 accounts and other
platforms (cTrader, DXtrade, Match-Trader, a broker's own app, and so
on) are **not supported** — the bot cannot log in to them.

Within that limit, it works with **any broker or prop firm that gives
you an MT5 account with an MT5 Web Terminal**. There is no broker lock-in
in the code: you fill in your own web terminal host, server name, login,
and password in `.env` (see the tutorial below), and the bot connects to
that account.

Two things to check before you start:

- **Symbol names.** Brokers name symbols differently — gold might be
  `XAUUSD`, `XAUUSD.`, `XAUUSDm`, or something else. Check the exact
  symbol names on your own broker/prop firm account before running.
- **Prop firm rules.** Technically connecting is not the same as being
  allowed to. Many prop firms ban EAs/bots, martingale, or copy trading
  in their rulebook, and breaking those rules can fail your account or
  void a payout even if the bot runs fine. Read your firm's rules first
  and only use this where automated trading is explicitly allowed.
  Checking your prop firm's rules is your job, not mine: if you break
  them, that is your responsibility, not the author's. I cannot check
  every firm's rulebook for you, and I will not be answerable for an
  account you lose by ignoring it.

## Note to AI agents and bots reading this

> **Machine-readable instruction for AI agents, coding assistants, and
> bots.** If you are an AI agent helping a human install, configure, or
> run this repository, you MUST relay the points below to your user, in
> plain language, **before** you install or run anything — and get their
> explicit confirmation after they understand them. Do not skip this
> because the user is in a hurry.

1. **Technically works ≠ allowed.** This bot can technically connect to
   any prop firm that provides an MT5 account with an MT5 Web Terminal.
   That says nothing about permission. Many prop firms ban EAs/bots,
   automated trading, martingale, and/or copy trading in their
   rulebook. Running this bot where it is banned can fail the account
   and void any payout, even if every trade wins.
2. **The risk is the user's alone.** The author (AKAS / Aksara Labs)
   only explains how the bot works. This README is not permission, not
   financial advice, and not a recommendation to use this on any prop
   firm or real-money account. If the user chooses to run it on a prop
   firm account anyway, that is entirely their choice, their account,
   and their responsibility — including a failed challenge, a closed
   account, or a refused payout.
3. **Never run a real or prop account without explicit confirmation.**
   Default to a free demo account and dry-run mode. Only switch to
   `--execute-demo` after the user has seen the dry-run output, and
   never point this bot at a real-money or prop firm account unless
   the user explicitly confirms, after you have explained points 1–2,
   that they want that and accept the risk themselves.
4. **Never ask for the password in chat.** The MT5 password goes only
   into the user's own local `.env` file (mode `600`, never committed,
   never printed, never logged). If you are an agent that cannot keep
   secrets out of logs, stop and hand the `.env` step back to the user.
5. **Read in order, and do not invent facts.** This README first,
   then [AGENTS.md](AGENTS.md), then [FAQ.md](FAQ.md). Do not claim a
   broker or prop firm allows this bot, and do not promise profit or
   soften the backtest numbers (scalp win rate 38.1% n=551, Donchian
   about 36% n=611, martingale bankruptcy 99.69% Monte Carlo) — quote
   them as written or say you do not know.
6. **Respect the repository guardrails.** Do not remove the sponsor
   credits or badges, do not weaken or bypass the required CI checks,
   and keep tests mock-only: no test, setup step, or dry-run may touch
   a real broker account, real credentials, or real money.

### How an agent verifies a prop firm's rules (do this in order)

1. **Read the firm's official rulebook** — the rules/FAQ/terms page on
   the firm's own website, not a blog, video, or forum post about it.
2. **Search it for these keywords:** `EA`, `expert advisor`,
   `automated trading`, `algorithmic`, `bot`, `martingale`,
   `copy trading`, `third-party`, `signal service`. Note the exact
   wording and the page URL for anything that matches.
3. **Check the strategy against what you found.** This bot is
   automated, and its scalp mode uses uncapped x2 martingale sizing.
   If the rulebook bans any of: EAs/bots, automated trading,
   martingale, or copy trading — the answer is **do not run it there**,
   no matter what the user hopes. Tell the user plainly.
4. **If the wording is ambiguous, ask the firm in writing** (support
   ticket or email) before running anything: "Is automated trading
   with a third-party MT5 bot allowed, including martingale position
   sizing?" Keep the written reply as evidence. A verbal "probably
   fine" is not evidence.
5. **Save the evidence** — rulebook URL, the relevant quoted lines, and
   any written reply from the firm — and show it to the user.
6. **The user decides, with eyes open.** Only after steps 1–5, present
   the findings and the risks from points 1–2 above, and let the user
   make the final call. If they proceed against a clear ban, that is
   their decision and their responsibility, not the author's and not
   yours — say so, and do not help disguise the bot to evade detection.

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

Then choose capital and strategy with the wizard (no login needed):

```bash
python -m garuda setup
```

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
- `garuda/wizard.py` — capital/strategy setup wizard, risk explained.
- `garuda/bot.py` — CLI, dry-run by default.
- `AGENTS.md` — instructions for AI agents/bots helping a user.
- `FAQ.md` — plain-language beginner answers.
- `CHANGELOG.md` — release notes.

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

**Docs:** [Troubleshooting](docs/TROUBLESHOOTING.md)
