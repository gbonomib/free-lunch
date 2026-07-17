"""Does trading the leading book against the trailing one actually pay?

Two strategies, settled on the real match results:

  1. DIRECTIONAL — back the outcome Polymarket rates above Kalshi's price, stake 1u at Kalshi's
     (fair, de-vigged) odds, win or lose on the result. Positive in-sample (+~17%) but the
     match variance makes it statistically unprovable (wide bootstrap CI).

  2. MARKET-NEUTRAL PAIR — long the outcome on the leading book, short it on the trailing book.
     The result cancels; only the two prices converging remains. Because the trailing book
     converges toward the leading one, this is positive in essentially every match. The hedge
     is what turns an unprovable bet into a provable one.

Everything is frictionless (de-vigged mid prices, no bid/ask, no fees) — see gapdist.py for why
that matters: the real one-cent spread is wider than the gap this harvests.
"""

from __future__ import annotations

import numpy as np

from common import ff, load_kickoffs, load_odds, load_results


def directional(threshold: float = 0.0):
    """Bet the best-value outcome (max Polymarket/Kalshi ratio) at Kalshi's odds; settle on result."""
    odds, ko, res = load_odds(), load_kickoffs(), load_results()
    pnl = []
    for m, o_true in res.items():
        books = odds.get(m, {})
        p = ff(books.get("polymarket", []), ko.get(m, 0))
        q = ff(books.get("kalshi", []), ko.get(m, 0))
        if not p or not q:
            continue
        ratio, o = max((p[o] / q[o], o) for o in range(3) if q[o] > 1e-9)
        if ratio <= 1 + threshold:
            continue
        pnl.append(1.0 / q[o] - 1 if o == o_true else -1.0)
    pnl = np.array(pnl)
    rng = np.random.default_rng(0)
    boot = np.array([rng.choice(pnl, len(pnl), replace=True).mean() for _ in range(20000)])
    return dict(n=len(pnl), roi=pnl.mean(), ci=(np.percentile(boot, 5), np.percentile(boot, 95)),
                p_pos=(boot > 0).mean())


def pair_trade(window_h: int = 24, step_min: int = 30):
    """Market-neutral convergence trade: position in outcome o = (Poly - Kalshi) gap; mark to
    market each interval as the trailing book converges. Match result never enters."""
    odds, ko, res = load_odds(), load_kickoffs(), load_results()
    per_match = []
    H = step_min * 60
    for m in res:
        books = odds.get(m, {})
        P, K = books.get("polymarket"), books.get("kalshi")
        if m not in ko or not P or not K or len(P) < 5 or len(K) < 3:
            continue
        grid = [t for t in (ko[m] - window_h * 3600 + i * H
                            for i in range(int(window_h * 3600 / H) + 1))]
        pnl = 0.0
        for a, b in zip(grid, grid[1:]):
            pa, pb, ka, kb = ff(P, a), ff(P, b), ff(K, a), ff(K, b)
            if not all((pa, pb, ka, kb)):
                continue
            for o in range(3):
                g, gnext = pa[o] - ka[o], pb[o] - kb[o]
                pnl += g * (g - gnext)          # profit as the gap closes toward the leader
        per_match.append(pnl)
    pm = np.array(per_match)
    se = pm.std(ddof=1) / np.sqrt(len(pm))
    return dict(n=len(pm), total=pm.sum(), per_match=pm.mean(), t=pm.mean() / se,
                frac_positive=(pm > 0).mean())


if __name__ == "__main__":
    print("DIRECTIONAL bet (fast signal, slow odds, settled on results):")
    for th in (0.0, 0.05):
        d = directional(th)
        print(f"  edge>{th:.0%}: n={d['n']:3d}  ROI={d['roi']:+.1%}  "
              f"90% CI [{d['ci'][0]:+.1%}, {d['ci'][1]:+.1%}]  P(profit)={d['p_pos']:.0%}")

    print("\nMARKET-NEUTRAL PAIR TRADE (hedged, convergence, frictionless):")
    r = pair_trade()
    print(f"  n={r['n']}  total P&L={r['total']*100:+.2f}pp  per-match={r['per_match']*100:+.3f}pp  "
          f"t={r['t']:+.1f}  matches profitable={r['frac_positive']:.0%}")
    print("\nDirectional: big edge, unprovable (variance). Pair: tiny edge, bulletproof (hedged).")
