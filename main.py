"""Trend rider for cbBTC 1-minute bars (btc-race-24h-20261130-0200).

Strategy, written fresh for this competition:
  - Ride a confirmed medium-term uptrend, sit in cash otherwise. The 1-minute
    noise (~7 bps/bar sd) is far bigger than any 1-minute signal, and a
    full-size round trip costs ~26 bps, so the bot trades rarely and only
    when the trend is unambiguous.
  - Signal: integer EMA(20) vs EMA(120) of closes, seeded as the mean of the
    first span of closes, updated 2/(span+1) of the way to each new close
    with truncating integer division (exactly reproducible, no floats).
  - Enter (all cash, long only) when fast EMA is more than 40 bps above the
    slow EMA. Exit the whole position when the fast EMA falls more than
    40 bps below the slow EMA, or when the close falls 100 bps below the
    highest close since entry (trailing stop, locks in a rally top).
  - Guardrail fallback: if no order has ever filled and the window is nearly
    over (seq >= 1350) while the close sits above the slow EMA, buy with all
    cash, so the entry still meets the race's minimum-1-trade guardrail on a
    flat window. It never fires on the dev window (first fill lands ~bar 845).
  - Deterministic: integer math only, no clock, no randomness, no network,
    no files. Orders fill at the next bar's open; max_slippage_bps is wide
    open (10000) because a 1-minute move never approaches it.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
FAST_SPAN = 20
SLOW_SPAN = 120
ENTRY_BPS = 40          # fast must beat slow by this much to enter
TRAIL_BPS = 100         # exit if close falls this far below peak since entry
FALLBACK_BAR = 1350     # late-window fallback buy if nothing ever filled
MAX_SLIPPAGE_BPS = 10000
EMA_NUM = 2           # numerator of the EMA smoothing factor 2/(span+1)
BPS = 10000


def _tdiv(a, b):
    """Truncating integer division (Python // floors for negatives)."""
    q = abs(a) // b
    return q if (a >= 0) == (b >= 0) else -q


class IntEma:
    """EMA over integer closes, seeded as the mean of its first span."""

    def __init__(self, span):
        self.span = span
        self.warm = []
        self.value = None

    def step(self, close):
        if self.value is None:
            self.warm.append(close)
            if len(self.warm) == self.span:
                self.value = sum(self.warm) // self.span
            return self.value
        self.value += _tdiv(EMA_NUM * (close - self.value), self.span + 1)
        return self.value


_fast = IntEma(FAST_SPAN)
_slow = IntEma(SLOW_SPAN)
_peak = 0        # highest close since the current entry
_filled = 0      # orders of ours that have filled (flatten closes excluded)


def on_batch(state, batch):
    global _peak, _filled
    for fill in batch.get("fills", []):
        if fill.get("status") == "filled" and not str(fill.get("client_id", "")).startswith("_"):
            _filled += 1

    close = state.close(SYMBOL)
    if close is None:
        return []
    fast = _fast.step(close)
    slow = _slow.step(close)
    if fast is None or slow is None:
        return []
    if state.warming_up:
        return []

    holding = state.positions.get(SYMBOL)
    if holding is None:
        _peak = close
        min_notional = int(state.hello["fees"]["min_notional_quote_units"])
        if state.cash < min_notional:
            return []
        if fast * BPS > slow * (BPS + ENTRY_BPS):
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": state.cash,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        if _filled == 0 and state.seq >= FALLBACK_BAR and close > slow:
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": state.cash,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    if close > _peak:
        _peak = close
    if fast * BPS < slow * (BPS - ENTRY_BPS):
        return [{"side": "sell", "symbol": SYMBOL, "qty": holding.qty,
                 "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    if close * BPS < _peak * (BPS - TRAIL_BPS):
        return [{"side": "sell", "symbol": SYMBOL, "qty": holding.qty,
                 "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


makefun_bars.run(on_batch)
