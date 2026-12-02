# makefun-btc-race-24h-20261202-1800

[![make.fun · btc-race-24h-20261202-1800](https://make.fun/badge/btc-race-24h-20261202-1800.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261202-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261202-1800/belski21-growl/makefun-btc-race-24h-20261202-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261202-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261202-1800/belski21-growl/makefun-btc-race-24h-20261202-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261202-1800)

Day-low bounce bot for make.fun's "Race a BTC trading bot live for 24 hours" bounty: it trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute on-chain bars, long only, starting from $1,000 of paper money.

## Strategy

Bitcoin's 1-minute noise is about 6 bps a bar while a full-size round trip costs about 26 bps in fees, slippage and impact, so chasing every wiggle loses to fees. This bot waits for one setup and then holds for a real swing:

- **Entry:** the close sits within 20 bps of the lowest close of the last 480 bars (8 hours) **and** the 60-bar OLS slope of log closes has turned up past +0.10 bps/min. A day-low bounce with the short trend turning, not a falling knife.
- **Exit:** take profit at +70 bps above the entry cost basis, or a trailing stop 70 bps below the highest close since entry, whichever comes first.
- **Cooldown:** 45 bars after a sell before the next buy, so the bot does not re-buy the same chop it just exited.
- **Size:** 100% of cash on every buy.

## Dev window result

On the frozen 24-hour dev window published in the kit: **net PnL +$13.27**, 2 round trips (both winners, +57 bps and +83 bps gross), max drawdown 0.58%. Each half of the window is positive on its own (+$5.33 / +$7.92). House baselines on the same window: buy-and-hold -$18.41, momentum -$17.90, ema-cross -$141.70, rsi-bollinger -$33.78, adx-momentum -$62.55, hold-cash $0.00.

## Guardrails

- At least 1 trade and max drawdown ≤ 25% on the race window (the competition's bar): the dev window shows 2 trades and 0.58% max drawdown.
- The bot never shorts, never uses leverage, never holds more than one position, and sends at most one order per batch.
- The dev gate needs net PnL above $0 on the dev window: this entry clears it by $13.27. The race window is unseen, so no race result is claimed here; the same rules that produced two winning swings on dev are what race.

## Run

The entrypoint is `main.py` (Python 3.13, standard library only). It speaks `agent-fun/bars-replay/v1` on stdin/stdout through the vendored shim in `vendor/` and is deterministic: no wall clock, no network, no randomness, two runs on the same bars produce byte-identical replies.

```sh
python3 -P -s main.py
```

## Files

- `main.py` — the bot (entrypoint)
- `vendor/makefun_bars.py` — byte-for-byte copy of the kit's Python protocol shim
- `build-log.md` — how this entry was built and validated
- `LICENSE` — MIT
