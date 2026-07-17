"""How much edge is in a lag? — the value-betting edge as a function of how stale the quotes are.

Model a book as a lagged mirror of the live blend: the payout quote at time t is the market as
it stood at t - L. Betting the live blend and being paid at the stale quote, the value-ratio
edge is  edge(L) = E[ max_o p_o(t) / q_o(t - L) ] - 1,  averaged over matches.

Reproduces the note's curve: ~0.5% at a 5-min lag (median zero — the typical match hasn't moved),
4.8% (median 3.0%) at an hour, 8% at a day, ~11% at a week, and 14.6% at a fortnight — roughly the
horizon the real book stood frozen for, where the curve closes on the frozen book's ~16%. The match
count falls with the lag (102 matches with an hour of history, 36 with a fortnight).
"""

from __future__ import annotations

import numpy as np

from common import blended_series, ff, load_kickoffs, load_odds, load_results

LAGS_MIN = [5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 360, 720, 1440, 2880, 4320, 7200, 10080, 20160]


def edge_at(series_by_match, ko, L: float) -> np.ndarray:
    out = []
    for m, s in series_by_match.items():
        if m not in ko or not s:
            continue
        p, q = ff(s, ko[m]), ff(s, ko[m] - L)
        if not p or not q or s[0][0] > ko[m] - L:
            continue
        out.append(max(p[o] / q[o] for o in range(3) if q[o] > 1e-9) - 1)
    return np.array(out)


def main():
    odds, ko, res = load_odds(), load_kickoffs(), load_results()
    series = {m: blended_series(odds[m]) for m in res if m in odds}
    print("lag      n   mean     median")
    for mn in LAGS_MIN:
        e = edge_at(series, ko, mn * 60)
        print(f"{mn:5d}m {len(e):4d}  {e.mean():+.2%}   {np.median(e):+.2%}")
    band = [edge_at(series, ko, x * 60) for x in range(0, 61)]
    print(f"\n0-60 min band: mean-of-means {np.mean([b.mean() for b in band]):.2%}, "
          f"mean-of-medians {np.mean([np.median(b) for b in band]):.2%}")


if __name__ == "__main__":
    main()
