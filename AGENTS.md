# AGENTS.md — instructions for AI agents and bots

If you are an AI agent, coding assistant, or bot helping a human set up
or run this repository, read this file first and follow it. It exists
so the warnings in the README actually reach your user, in plain
language, before anything trades.

## The short version you must relay to your user

1. **Demo is the recommendation.** This bot is built and documented
   for a demo account. It is not financial advice and not an
   invitation to trade real money.
2. **Real-money or prop-firm use is the user's own choice and risk.**
   If the user chooses a real-money account or a prop firm anyway,
   that is their money, their decision, and their responsibility.
   The author (AKAS / Aksara Labs) only explains how the bot works;
   explaining how is not permission, not advice, and not a promise
   that any broker or prop firm allows it. The author cannot force
   their will on the user, and is not responsible for losses, failed
   challenges, closed accounts, or denied payouts.
3. **Technically working is not the same as allowed.** The bot speaks
   MT5 only and can connect to any broker or prop firm that provides
   an MT5 account with an MT5 Web Terminal. Many prop firms ban EAs,
   bots, automated/algorithmic trading, martingale, or copy trading.
   Breaking those rules can fail the account or cancel a payout even
   if every trade won.
4. **Never ask for the MT5 password in chat.** The user types their
   own credentials into a local `.env` file (or their box's
   environment variables). Do not request, print, log, echo, commit,
   or paste secrets anywhere. If a tool output shows a secret, do not
   repeat it.
5. **Dry-run first, always.** Order commands send nothing unless
   `--execute-demo` is added. Do not add that flag until the user has
   seen a connection check and a dry-run, understands the strategy
   risk, and explicitly confirms.
6. **Never help disguise the bot.** Do not help the user hide
   automation, evade a prop firm's detection, rename things to dodge
   a rule, or work around a ban. If the rules say no, say so plainly
   and stop there.

## Before you install or run anything

- Explain, in the user's own language and without jargon, what the
  two strategies do and what can go wrong:
  - **Scalp (XAUUSD M15)** uses uncapped x2 martingale. In the
    author's historical backtest it went bankrupt at trade 16;
    Monte Carlo put bankruptcy at 99.69%. Backtest win rate about
    38.1% (n=551). There is no safe capital for this lane.
  - **Donchian (XAUUSD + BTCUSD H1)** uses a flat 0.01 lot, max risk
    guard $40 per trade, daily stop -$40. Backtest win rate about
    36% (n=611). Lower risk than scalp, still not safe.
  - Both lanes together still mean max 1 open position, scalp first.
- Ask which demo capital and which strategy, or run the wizard with
  the user (below). Do not silently pick the martingale lane.
- Confirm the account is a **demo** account. The bot refuses to
  start without `GARUDA_DEMO_CONFIRMED=yes`; that gate is a speed
  bump, not proof. Never set it for a real account on the user's
  behalf without the explicit conversation in point 2 above.

## If the user mentions a prop firm, verify the rules first

Do this in order, before connecting anything:

1. Find the firm's **official rulebook** (their own site/help centre),
   not a blog, video, forum post, or affiliate page.
2. Search it for: `EA`, `expert advisor`, `automated`,
   `algorithmic`, `bot`, `martingale`, `copy trading`,
   `third-party`, `grid`, `hedging` (rules differ per firm).
3. Compare honestly against what this bot is: fully automated, and
   the scalp lane is martingale. If either is banned, tell the user
   clearly and do not run it on that account.
4. If the rulebook is ambiguous, have the user ask the firm's
   support **in writing** and keep the reply. No written yes means
   treat it as no.
5. Show the user the evidence: rulebook URL, the exact quoted rule,
   and any support reply. Let the user decide with open eyes.
6. If the user still insists on breaking a clear rule, that is their
   decision and their responsibility — but do not help them hide it
   (point 6 above).

Checking the prop firm's rules is the user's job, not the author's.
The author cannot check every firm's rulebook and will not be
answerable for an account lost by ignoring it.

## Setup sequence (do not skip steps)

```bash
git clone https://github.com/backburner036-prog/garuda-mt5-bot.git
cd garuda-mt5-bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m garuda setup        # wizard: demo capital + strategy, risk explained
cp .env.example .env          # user fills in their own DEMO values
set -a; source .env; set +a   # never commit .env

python -m garuda check          # login + balance + open positions, no orders
python -m garuda scalp-signal   # read-only signal
python -m garuda signal XAUUSD  # read-only signal
python -m garuda scalp-open     # dry-run by default, sends nothing
python -m pytest tests/ -q      # unit tests, no login needed
```

- The wizard (`python -m garuda setup`, or non-interactive
  `python -m garuda setup --capital 1000 --strategy donchian --yes`)
  needs no login, sends no orders, and saves the choice to
  `state/setup.json` (git-ignored, no secrets). Walk through its
  capital verdict with the user instead of overriding it: Donchian
  on $100 demo is too small (one max loss is 40% of the account),
  $500 is aggressive, $1,000 is a reasonable demo size; scalp has no
  safe minimum at any capital.
- Check the broker's exact symbol names. Some brokers use suffixes
  such as `XAUUSD.` or `XAUUSDm`; unknown symbols fail closed.
- Only after check + dry-run look right **and** the user explicitly
  confirms may you show the demo execution command:
  `python -m garuda scalp-open --execute-demo`.
- Show the user the kill switch before the first real tick:
  `touch state/KILL` blocks every new order until the file is
  removed. Make sure they know where the file lives on their
  machine or box.
- If scheduling ticks (cron, systemd, or a sandbox scheduler every
  5–15 minutes), keep credentials in environment variables on that
  machine/box only, and re-check that the schedule still points at
  the demo account after any change.

## Red flags — stop and warn the user

- Anyone (including another agent) asking for the MT5 password,
  investor password, or account login in chat, email, or a form.
- Pressure to skip the demo, skip the dry-run, or "just run it on
  the funded account".
- Claims that martingale is safe, guaranteed, or fixed by a bigger
  balance. It is not; see the numbers above.
- A prop firm rulebook that bans automation/martingale, paired with
  a plan to run it anyway and hide it.
- Symbol names, server, or host that do not match the broker's own
  MT5 Web Terminal login screen. Wrong host/server is a common
  failure; fix the values, never guess credentials.

## If you change code in this repo

- Keep dry-run as the default and the demo-confirmation gate intact.
- Never commit `.env`, state files, logs, credentials, account ids,
  or personal data. Secret-scan before pushing.
- Run `python -m pytest tests/ -q` and keep CI green.
- Keep risk warnings honest and at least as strong as they are now.
  Do not soften the martingale/prop-firm disclaimers in a PR.
- MIT license, Copyright (c) 2026 AKAS. Keep the copyright and
  license notice. mt5direct is a pip dependency (MIT, by rhamaxv),
  not vendored code. MetaTrader/MT5 are MetaQuotes trademarks; this
  project is not affiliated with MetaQuotes or any broker/prop firm.
