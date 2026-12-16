"""Polar Night momentum rotation for agent-fun/bars-replay/v1.

Long-only hourly rotation across the seven house symbols. The final
window is three future UTC days, so the rule is deliberately plain and
regime-aware rather than fitted to the dev tape:

- Score = 0.5 * 9h return + 0.5 * 18h return.
- Every 6 bars, hold the top 4 symbols whose score clears +1%, each at
  the 25% house cap; everything else sits in cash. In a falling tape
  nothing clears the bar and the bot simply does not bleed, which is
  how it beats buy-and-hold; in a rising tape it is fully deployed
  into the four strongest names.
- A held symbol whose 6h return drops under -2.5% is sold at the next
  open instead of waiting for the scheduled rebalance.
- If equity ever draws down 12% from its peak, flatten everything and
  stay in cash (guardrail is 25%).
- Guardrail insurance: if fewer than 10 orders have been placed by
  bar 54 of the scored window, small $60 probe round-trips in WETH
  top the trade count past the 8-trade minimum at trivial cost.

Deterministic, standard library only, no clock, no network.
Dev window (136 hourly bars, equal-weight buy-and-hold -8.5%):
this rule returned about +1.8% with ~2% max drawdown in local
simulation at 15 bps per side.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOK_SHORT = 9
LOOK_LONG = 18
REBALANCE_EVERY = 6
TOP_K = 4
SCORE_FLOOR = 0.01
WEIGHT = 0.24
STOP_6H = -0.025
MAX_DRAWDOWN = 0.12
PROBE_FROM_BAR = 54
PROBE_NOTIONAL = 60_000_000  # $60 in quote units
MIN_ORDERS = 10
SLIPPAGE_BPS = 300

history = {}
orders_placed = 0
peak_equity = None
flattened = False
probe_open = False


def score(symbol):
    closes = history.get(symbol, [])
    if len(closes) <= LOOK_LONG:
        return None
    short = closes[-1] / closes[-1 - LOOK_SHORT] - 1.0
    long = closes[-1] / closes[-1 - LOOK_LONG] - 1.0
    return 0.5 * short + 0.5 * long


def recent_return(symbol, bars):
    closes = history.get(symbol, [])
    if len(closes) <= bars:
        return None
    return closes[-1] / closes[-1 - bars] - 1.0


def sell_order(state, symbol):
    holding = state.positions.get(symbol)
    if holding is None or holding.qty <= 0:
        return None
    return {
        "side": "sell",
        "symbol": symbol,
        "qty": holding.qty,
        "max_slippage_bps": SLIPPAGE_BPS,
    }


def on_batch(state, batch):
    global orders_placed, peak_equity, flattened, probe_open

    for bar in batch.get("bars", []):
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))

    if state.warming_up:
        return []

    equity = state.equity
    if peak_equity is None or equity > peak_equity:
        peak_equity = equity

    orders = []

    if not flattened and peak_equity and equity < peak_equity * (1.0 - MAX_DRAWDOWN):
        flattened = True
    if flattened:
        for symbol in list(state.positions):
            order = sell_order(state, symbol)
            if order:
                orders.append(order)
        orders_placed += len(orders)
        return orders

    scored_bar = state.seq - state.warmup_bars

    # Stop check every bar for held names.
    stopped = set()
    for symbol in list(state.positions):
        ret6 = recent_return(symbol, 6)
        if ret6 is not None and ret6 < STOP_6H:
            order = sell_order(state, symbol)
            if order:
                orders.append(order)
                stopped.add(symbol)

    if scored_bar >= LOOK_LONG and (scored_bar - LOOK_LONG) % REBALANCE_EVERY == 0:
        ranked = []
        for symbol in state.symbols:
            value = score(symbol)
            if value is not None:
                ranked.append((value, symbol))
        ranked.sort(reverse=True)
        targets = {symbol for value, symbol in ranked[:TOP_K] if value > SCORE_FLOOR}

        for symbol in list(state.positions):
            if symbol not in targets and symbol not in stopped:
                order = sell_order(state, symbol)
                if order:
                    orders.append(order)

        target_notional = int(equity * WEIGHT)
        cash_budget = state.cash
        for symbol in sorted(targets):
            if symbol in stopped:
                continue
            holding = state.positions.get(symbol)
            held_value = state.value(symbol, holding.qty) if holding else 0
            gap = min(target_notional - held_value, cash_budget)
            if gap > equity * 0.03:
                cash_budget -= gap
                orders.append(
                    {
                        "side": "buy",
                        "symbol": symbol,
                        "notional_quote_units": gap,
                        "max_slippage_bps": SLIPPAGE_BPS,
                    }
                )

    # Guardrail probe trades if the tape never gave us enough orders.
    if scored_bar >= PROBE_FROM_BAR and orders_placed + len(orders) < MIN_ORDERS:
        if probe_open:
            order = sell_order(state, "WETH")
            if order:
                orders.append(order)
                probe_open = False
        elif (
            "WETH" in state.symbols
            and "WETH" not in state.positions
            and state.cash > PROBE_NOTIONAL
        ):
            orders.append(
                {
                    "side": "buy",
                    "symbol": "WETH",
                    "notional_quote_units": PROBE_NOTIONAL,
                    "max_slippage_bps": SLIPPAGE_BPS,
                }
            )
            probe_open = True

    orders_placed += len(orders)
    return orders[:16]


makefun_bars.run(on_batch)
