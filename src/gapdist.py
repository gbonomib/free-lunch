"""Is the arbitrage tradeable? — the size of the cross-book gap vs the real spread.

The lead is real (leadlag.py) and the hedged pair trade profits in the mids (pairtrade.py). This
asks the only question that decides whether it is *money*: how big is the disagreement you would
harvest, versus how wide is the bid-ask spread you would cross to harvest it?

Over every pre-match moment, the best outcome's |Polymarket - Kalshi| gap is a MEDIAN of ~0.63
probability points and clears 1pp only ~13% of the time. Both books quote a one-cent (1pp) spread
(measured live on the World Cup final's book; see LIVE_SPREAD below) — so the typical mispricing is
narrower than a single tick. Real in the mid-prices, gone at the touch.

The one-cent figure is not in the bundled data (which are mids). It was pulled live from each
venue's public order-book API two days before the final and is recorded here for the record.
"""

from __future__ import annotations

import numpy as np

from common import ff, load_kickoffs, load_odds, load_results

# Live order-book snapshot, 2026-07-17 (two days before the final, Spain v Argentina):
#   bid-ask spread = 1 cent (1.0pp) on all three outcomes, on BOTH venues.
#   Depth within 5c of the touch: Polymarket $1.4-4.4M per outcome, Kalshi $1.9-3.4M.
#   Kalshi fee (published quadratic schedule, 0.07*p*(1-p)): ~1.4-1.7c/contract at these prices.
LIVE_SPREAD_PP = 1.0


def gaps(window_h: int = 24, step_min: int = 30) -> np.ndarray:
    odds, ko, res = load_odds(), load_kickoffs(), load_results()
    out = []
    H = step_min * 60
    for m in res:
        books = odds.get(m, {})
        P, K = books.get("polymarket"), books.get("kalshi")
        if m not in ko or not P or not K or len(P) < 5 or len(K) < 3:
            continue
        for i in range(int(window_h * 3600 / H) + 1):
            t = ko[m] - window_h * 3600 + i * H
            p, q = ff(P, t), ff(K, t)
            if p and q and K[0][0] <= t:
                out.append(max(abs(p[o] - q[o]) for o in range(3)) * 100)   # pp
    return np.array(out)


def main():
    g = gaps()
    print(f"cross-book gap (best outcome), n={len(g)} pre-match moments:")
    print(f"  median {np.median(g):.2f}pp   mean {g.mean():.2f}pp   "
          f"p90 {np.percentile(g,90):.2f}pp   p99 {np.percentile(g,99):.2f}pp   max {g.max():.2f}pp")
    print(f"\nmeasured live bid-ask spread (both books, the final): {LIVE_SPREAD_PP:.1f}pp")
    print("share of moments the gap exceeds the spread floor:")
    for thr in (0.5, 1, 2, 3):
        print(f"  > {thr:>3}pp : {(g > thr).mean():5.1%}")
    print(f"\n=> {(g <= LIVE_SPREAD_PP).mean():.0%} of the time the mispricing sits inside a single "
          f"one-cent tick. Real in the mids, gone at the touch.")


if __name__ == "__main__":
    main()
