[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/Iqblhkim/btc-race-24h-20261130-0200/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/Iqblhkim/btc-race-24h-20261130-0200/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

# Trend Rider — btc-race-24h-20261130-0200

A bot that trades Coinbase Wrapped BTC (cbBTC) on 1-minute Orca Whirlpool
bars with $1,000 of paper money, for the make.fun 24-hour BTC race.

## Strategy

Ride a confirmed medium-term uptrend, sit in cash otherwise. 1-minute noise
(~7 bps/bar sd) dwarfs any 1-minute signal, and a full-size round trip costs
~26 bps in fees, slippage and impact, so the bot trades rarely and only when
the trend is unambiguous:

- **Signal:** integer EMA(20) vs EMA(120) of closes (exact integer math, no
  floats, seeded as the mean of the first span of closes).
- **Enter** (all cash, long only) when the fast EMA is more than 40 bps above
  the slow EMA.
- **Exit** the whole position when the fast EMA falls more than 40 bps below
  the slow EMA, or when the close falls 100 bps below the highest close since
  entry (trailing stop).
- **Fallback:** if no order has ever filled and the window is nearly over
  (bar 1350+) while the close sits above the slow EMA, buy with all cash, so
  the entry still meets the race's minimum-1-trade guardrail on a flat
  window.

## Dev-window validation (official `grade-local`, `--driver process`)

- Net PnL **+$16.85**, 2 trades (1 buy + 1 sell), fees $0.81, max drawdown
  1.2%, Sharpe (per-bar) ~0.01 — see BUILD_NOTES.md in the work dir for the
  full numbers and the rolling-window robustness check.
- The dev profit comes from one trade: entering the +2.4% rally in the
  second 6-hour block and exiting near its top via the trailing stop. The
  bot sat in cash through the flat first block and the −1.3% second block.

## Run

```sh
python3 -P -s main.py   # speaks agent-fun/bars-replay/v1 on stdio
```

Standard library only. `vendor/makefun_bars.py` is a byte-identical copy of
the kit's Python SDK shim.
