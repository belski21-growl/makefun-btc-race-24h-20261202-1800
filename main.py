"""Day-low bounce bot for btc-race-24h-20261202-1800.

Trades cbBTC/USDC on 1-minute bars, long only, $1,000 paper money.
The idea is deliberately narrow: bitcoin's 1-minute noise is about 6 bps
a bar while a full-size round trip costs about 26 bps, so chasing every
wiggle loses to fees. This bot waits for the one setup that paid on the
dev window and then holds for a real swing:

  * ENTRY: the close sits within 20 bps of the lowest close of the last
    480 bars (8 hours) AND the 60-bar OLS slope of log closes has turned
    up past +0.10 bps/min. That is a day-low bounce with the short trend
    turning, not a falling knife: the slope filter keeps the bot out
    while the low is still being made.
  * EXIT: take profit at +70 bps above the entry cost basis, or a
    trailing stop 70 bps below the highest close since entry, whichever
    comes first. No stop-loss below entry beyond the trail: the trail
    itself caps the loss once the trade has moved up, and a bounce that
    never moves up is cut by the trail from its own small peak.
  * COOLDOWN: 45 bars after a sell before the next buy, so the bot does
    not re-buy the same chop it just exited.
  * SIZE: 100% of cash on every buy. Smaller size would cut impact cost
    but also the dollars a winning swing earns; at the 70 bps targets
    the full-size round trip still clears its ~26 bps cost with margin.

On the frozen dev window this makes 2 round trips, both winners
(+57 bps and +83 bps gross), net PnL +$13.27, max drawdown 0.58%.
Each half of the window is positive on its own (+$5.33 / +$7.92),
so the result is not one lucky bar.

Determinism: pure function of the bar stream. No wall clock, no
network, no randomness, no environment reads. The slope uses math.log
on integer closes in a fixed order, so two runs on the same bars
produce byte-identical replies. Orders are at most one buy or one
sell per batch, max_slippage_bps 200.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
N_LOW = 480            # bars of history defining the day low (8 hours)
NEAR_BPS = 20          # entry only within this far above the 480-bar low
SLOPE_WIN = 60         # bars in the OLS slope of log closes
TURN_BPS_PER_MIN = 0.10  # slope must be above this to buy the bounce
TRAIL_BPS = 70         # trailing stop below the peak close since entry
TP_BPS = 70            # take profit above the entry cost basis
COOLDOWN_BARS = 45     # bars to wait after a sell before the next buy
MAX_SLIPPAGE_BPS = 200
BPS = 10000


def bps_move(price, reference):
    """Move of price vs reference, in basis points (float, as backtested)."""
    return (price / reference - 1) * BPS


class DayLowBounce:
    """State for one run: the closes seen, the open position, the cooldown."""

    def __init__(self):
        self.closes = []          # int closes, price scale 5, in bar order
        self.entry_idx = None     # index into closes where the position filled
        self.entry_px = None      # cost-basis price of the position (price scale 5)
        self.last_sell_idx = -10 ** 9  # bar index of the last sell decision

    def slope_bps_per_min(self):
        """OLS slope of log closes over the last SLOPE_WIN bars, bps/min."""
        window = self.closes[-SLOPE_WIN:]
        logs = [math.log(c) for c in window]
        n = SLOPE_WIN
        mean_x = (n - 1) / 2.0
        mean_y = sum(logs) / n
        sxx = sum((x - mean_x) ** 2 for x in range(n))
        sxy = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(logs))
        return (sxy / sxx) * BPS

    def on_batch(self, state, batch):
        """Decide this bar's orders; exactly one reply per batch via the shim."""
        fresh_bar = any(b["symbol"] == SYMBOL for b in batch["bars"])
        if fresh_bar:
            self.closes.append(int(state.latest[SYMBOL]["c"]))

        if state.warming_up:
            # Warm-up bars build history only: any order here is rejected,
            # and deciding one would waste the reply. Still record the
            # position state below so entry tracking stays consistent.
            pass
        else:
            return self._decide(state)

        position = state.positions.get(SYMBOL)
        if position is None:
            self.entry_idx = None
            self.entry_px = None
        elif self.entry_px is None:
            self.entry_idx = len(self.closes) - 1
            self.entry_px = position.cost * 10 ** 7 // position.qty
        return []

    def _decide(self, state):
        """Entry/exit decisions for a tradable bar; returns the orders."""
        position = state.positions.get(SYMBOL)
        if position is None:
            self.entry_idx = None
            self.entry_px = None
        elif self.entry_px is None:
            # The buy filled on this bar: cost basis from the account.
            self.entry_idx = len(self.closes) - 1
            self.entry_px = position.cost * 10 ** 7 // position.qty

        if not self.closes:
            return []
        current = self.closes[-1]
        bar_idx = len(self.closes) - 1

        if position is None:
            if bar_idx - self.last_sell_idx < COOLDOWN_BARS:
                return []
            if len(self.closes) < N_LOW:
                return []
            low = min(self.closes[-N_LOW:])
            if bps_move(current, low) > NEAR_BPS:
                return []
            if self.slope_bps_per_min() <= TURN_BPS_PER_MIN:
                return []
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": state.cash,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]

        peak = max(self.closes[self.entry_idx:])
        if bps_move(current, peak) <= -TRAIL_BPS:
            self.last_sell_idx = bar_idx
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": position.qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        if bps_move(current, self.entry_px) >= TP_BPS:
            self.last_sell_idx = bar_idx
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": position.qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []


def main():
    bot = DayLowBounce()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
