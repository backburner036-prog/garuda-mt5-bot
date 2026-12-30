# FAQ — plain answers for beginners

New here? Start with the [README](README.md). Short version: this is
a **demo-only** MT5 trading bot by AKAS — Aksara Labs, open source
(MIT), built to learn from. It is not financial advice.

## How much money do I need?

For learning: **$0 of real money.** Open a free MT5 **demo** account
at any broker that offers MetaTrader 5; no deposit needed.

How much *demo* capital makes sense depends on the strategy (the
setup wizard, `python -m garuda setup`, walks you through this):

- **Donchian only** (flat 0.01 lot, max risk $40/trade): $100 demo is
  too small — one max loss is 40% of the account. $500 is
  aggressive. **$1,000 demo is the recommended minimum.**
- **Scalp, or both strategies** (uncapped x2 martingale): there is
  **no safe minimum at any amount.** Surviving a 12-loss streak
  alone takes roughly $34,987, and in the author's backtest this
  lane went bankrupt at trade 16; Monte Carlo put bankruptcy at
  99.69%. Small demo capital here is for watching how it blows up,
  not for expecting it to survive.

Bigger capital does not make a strategy good. It only changes how
much one loss hurts.

## Can I run it from my phone?

Not really, and that is deliberate. The bot is a small Python
program: it needs a computer, a VPS, or a scheduled sandbox/box
that wakes up every 5–15 minutes, checks the signal, and exits.
A phone alone cannot reliably do that.

What your phone *is* good for: installing the MT5 app to watch your
demo account, and chatting with an AI agent (Muse, Grok, or
another) that sets the bot up with you on a computer or box. The
README has copy-paste prompts for that. One hard rule: **never
paste your MT5 password into any chat.** You type it yourself into
the local `.env` file on the machine that runs the bot.

## The win rate is only about 36–38%. Is it broken?

No — that is how these strategies are shaped. Take profit is
2x the stop loss (TP 2x ATR, SL 1x ATR), so the bot is designed to
win less often but win bigger when it does. Backtests: scalp about
38.1% wins (n=551), Donchian about 36% (n=611). Neither passed the
author's own 70%/77% win-rate bar, and past backtests do not
predict future results.

The dangerous part is not the win rate, it is the scalp lane's
martingale sizing: doubling the lot after every loss with no cap
turns a normal losing streak into a blown account. That is why the
warnings are everywhere. Demo first, watch it, learn.

## Is it safe?

Honest answer: the code is open source, so you (or your AI agent)
can read every line before running it. Safety rails built in:

- **Dry-run by default** — order commands send nothing unless you
  add `--execute-demo`.
- **Demo gate** — it refuses to start without
  `GARUDA_DEMO_CONFIRMED=yes` in your own config.
- **Kill switch** — `touch state/KILL` blocks every new order.
- **Guards** — mandatory stop loss/take profit (RR at least 1:2),
  stale-signal and live-price revalidation, max 1 open position,
  fail-closed if positions/PnL cannot be read, unknown symbols
  rejected.
- **Your password stays yours** — credentials live only in your
  local `.env`/environment, never in the repo.

But "safe" has limits: no bot can promise profit, the martingale
lane is expected to blow up eventually, and if you point any bot at
real money you can lose that money fast. Demo is what the author
recommends. If you choose real money anyway, it is your money,
your decision, and your responsibility — the author cannot force
their will on you and is not responsible for the outcome.

## Which brokers and prop firms does it work with?

**MT5 only.** It connects through a broker's MT5 **Web Terminal**,
so it works with any broker or prop firm that gives you an MT5
account with a Web Terminal — you fill in your own host, server,
login, and password. It does **not** work with MT4-only brokers or
other platforms (cTrader, DXtrade, Match-Trader, broker apps).

Two things to check yourself:

- **Symbol names.** Some brokers add suffixes (`XAUUSD.`, `XAUUSDm`).
  Check the exact name in your account; unknown symbols are
  rejected on purpose.
- **Prop firm rules.** Technically connecting is not the same as
  being allowed. Many prop firms ban EAs/bots, automated trading,
  martingale, or copy trading. Read your firm's official rulebook
  first; if it is ambiguous, ask their support in writing and keep
  the reply. Breaking the rules can fail your account or cancel a
  payout even if you win. Checking the rules is your job, not the
  author's — the author only explains how the bot works, and if you
  run it against your firm's rules, that risk is yours alone.

## Can I run many bots with this license?

Yes. The license is **MIT**: you may use, copy, modify, run as many
copies/bots/accounts as you like, and even sell your own version.
The only condition is keeping the copyright notice (Copyright (c)
2026 AKAS) and the license text. There is no warranty — if it loses
money or breaks, that is on the person running it.

One dependency note: the MT5 connection uses
[mt5direct](https://github.com/rhamaxv/mt5direct) (MIT, by rhamaxv),
installed from PyPI. Its code is not copied into this repo.

## Do I need to be a programmer?

No. The README tutorial goes from zero: free demo account, install,
configure, connection check, dry-run, then demo execution. If you
use an AI agent, the README also has beginner prompts for Muse,
Grok, and other agents — and [AGENTS.md](AGENTS.md) tells those
agents the safety rules they must follow with you.

Already a pro? Skip the tutorial — the README invites your
critique in Issues/PRs instead, especially any way this bot can
lose money that the warnings do not cover yet.

**Where do I ask questions or critique the strategy?**
GitHub Discussions on this repo are open — pros especially: strategy and
risk critique, backtest reproduction or refutation, and execution notes
(slippage, spread, symbol suffixes) are all welcome there or as Issues.
Demo only; never paste your MT5 password into a discussion, issue, or chat.
