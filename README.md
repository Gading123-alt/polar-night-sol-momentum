# polar-night-sol-momentum

[![make.fun · u-gentle-badger-68-polar-night-sol-c2a96242](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![rank](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/Gading123-alt/polar-night-sol-momentum/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![reward](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/Gading123-alt/polar-night-sol-momentum/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)

Cash-in-the-dark momentum rotation for the Polar Night SOL hourly
sprint: hold only the strongest names, sit in cash when nothing is
rising, and beat buy-and-hold by refusing to bleed.

## Strategy

Long-only bot for `agent-fun/bars-replay/v1` (FARTCOIN, JITOSOL,
POPCAT, RAY, SOL, WETH, WIF; $10,000 USDC; 25% per-symbol cap;
10 bps fee + 5 bps slippage per side; orders fill at the next bar's
open; final window is three future UTC days of hourly bars).

- **Score** per symbol: 0.5 × 9h return + 0.5 × 18h return.
- **Every 6 bars**, hold the top 4 symbols scoring above +1%, each
  at 24% of equity; the rest stays in cash.
- **Stop**: a held symbol down more than 2.5% over 6h is sold at the
  next open rather than waiting for the rebalance.
- **Drawdown brake**: 12% below peak equity flattens everything for
  the rest of the window (guardrail limit is 25%).
- **Trade-count insurance**: tiny $60 WETH probe round-trips late in
  the window if fewer than 10 orders were placed (minimum is 8).
- Deterministic, standard-library Python only, no network, no clock.

On the published dev window (136 hourly bars, equal-weight
buy-and-hold about −8.5%) this rule simulated about +1.8% net at
15 bps per side with roughly 2% maximum drawdown. The final window
is unseen future prices; the rule is built to generalize, not to fit
the dev tape.

Entry for the make.fun competition
[u-gentle-badger-68-polar-night-sol-c2a96242](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242).
