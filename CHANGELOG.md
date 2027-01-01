# Changelog

All notable changes to Garuda MT5 Bot. Dates are when the change
landed in this repository. This project is demo-only; no release
here is financial advice or a promise of profit.

## Unreleased — 2027-01-01

- README agent guide, mirroring the taskmarket-visualizer pattern:
  "What is garuda-mt5-bot?" up front, a short "Note to AI agents"
  blockquote (read README -> AGENTS.md -> FAQ.md, relay demo-only /
  martingale / prop firm rulebook risks before installing, never ask
  for the password in chat, dry-run first, keep sponsor credits and
  required CI checks), and a "Want to try it safely? Start here
  (demo only)" numbered path from zero — free MT5 demo, clone/install,
  setup wizard, self-filled `.env`, check/signals, dry-run, then
  `--execute-demo` only on explicit confirmation, plus the KILL
  switch. Safety rules stated non-negotiable: demo-only
  recommendation, uncapped martingale blow-up, real-money use is the
  user's own choice and responsibility (author not liable, not
  financial advice), prop firm rulebook check (technically works is
  not permission; banned EA/martingale/copy trading can fail the
  account and void payout), password never in chat. The detailed
  "Note to AI agents and bots reading this" section gained read-order
  / no-invented-facts and repository-guardrail points. No code,
  strategy, or account behavior changed.

- Mock-only test suite for the CLI order paths, client wrapper, and
  config guards (KILL switch, max 1 position, fail-closed reads,
  broker rejection): coverage 42% -> 97%, 40 tests, no broker or
  network touched.
- SonarQube Cloud + Codecov wired into CI with README badges.

## Unreleased — 2026-12-30 (after v1.0.0, same day)

- Removed the stale `docs/tick-flow.svg`; the README diagram is
  `docs/tick-flow.png` (GitHub blocks images embedded in SVG).
- Added [AGENTS.md](AGENTS.md): standing instructions for AI agents
  and bots setting this up with a user — demo recommendation,
  real-money/prop-firm risk stays with the user, author only
  explains how, step-by-step prop firm rulebook check, never ask
  for the MT5 password in chat, dry-run first, never help disguise
  the bot to evade detection, and the wizard/check/test/KILL setup
  sequence.
- Added [FAQ.md](FAQ.md): plain-language answers on demo capital
  minimums, running from a phone, the low (~36–38%) backtest win
  rates, safety rails and their limits, MT5-only broker/prop firm
  support, and MIT licensing (run as many bots as you like).
- README: "Note to AI agents and bots reading this" section —
  technically working on a prop firm is not permission; checking
  the firm's rules is the user's job and risk.
- README: "MT5 only — brokers and prop firms" section — MT4 and
  other platforms are not supported; any broker/prop firm offering
  an MT5 account with Web Terminal works; check symbol suffixes and
  prop firm rules (EA/bot/martingale/copy-trade bans).
- README/wizard disclaimer strengthened: demo is recommended and
  this is not an invitation to trade real money; choosing real
  money anyway is the user's choice, money, and responsibility.
- Beginner guide: set up with Muse, Grok, or another AI agent
  (copy-paste prompts, password never goes in chat); pros are
  invited to skip the tutorial and critique instead.
- Setup wizard (`python -m garuda setup`): choose demo capital
  ($100/$500/$1,000/custom) and strategy (scalp/Donchian/both) with
  honest risk verdicts per combination; choice saved locally to
  git-ignored `state/setup.json`, no login, no orders.
- README banner image removed; tick-flow diagram redrawn with the
  Garuda artwork full-width in the frame.

## v1.0.0 — 2026-12-30

First public release.

- Two demo strategies, never mixed, max 1 open position total:
  - Scalp XAUUSD M15 — MACD(12,26,9) signal cross + RSI(7) filter,
    SL 1x ATR(14) / TP 2x ATR(14), base lot 0.01 with uncapped x2
    martingale after losing closes, reset after a win.
  - Donchian XAUUSD + BTCUSD H1 — Donchian-20 breakout, flat lot
    0.01, SL 1x ATR / TP 2x ATR, max risk guard $40/trade, daily
    stop -$40.
- Integrity guards: mandatory SL/TP with RR >= 1:2, fresh-signal
  and live-price revalidation, `KILL` file switch, fail-closed
  state reads, unknown symbols rejected, dry-run by default
  (`--execute-demo` required to send), demo-confirmation gate.
- Connects to any broker MT5 Web Terminal via mt5direct (MIT, pip
  dependency, not vendored). Config via environment/`.env` only;
  no credentials in the repo.
- English tutorial from zero: demo account, install, configure,
  connection check, dry-run, demo execution, kill switch,
  troubleshooting; plus a Sandcovery scheduled-box run guide.
- Honest backtest numbers in the README (scalp win rate 38.1%
  n=551; Donchian about 36% n=611; martingale historical bankruptcy
  at trade 16, Monte Carlo bankruptcy 99.69%) and demo-only /
  real-money responsibility disclaimers.
- Repo etalase: tidy badges (PyPI dependency version, CI, Python
  3.10+, MIT), tick-flow diagram, CONTRIBUTING / SECURITY /
  CODE_OF_CONDUCT / issue & PR templates, FUNDING, Dependabot,
  branch protection on `main`, GitHub Actions CI running the unit
  tests.
- MIT license, Copyright (c) 2026 AKAS. Not affiliated with
  MetaQuotes or any broker; MetaTrader/MT5 are MetaQuotes
  trademarks.
