"""Which book leads? — a confound-proof lead-lag test.

A market is not "fast" because it is polled more often; it leads only if it *anticipates the
other's trend*. So both books are put on the SAME time grid (removing any sampling advantage),
and we ask, in Granger form, whether each book's move over one interval predicts the OTHER
book's move over the NEXT interval — controlling for that other book's own momentum, strictly
past-to-future. The interpreted cross-coefficient shares no price observation with its target.

Result (matches the note): Polymarket leads Kalshi ~0.38 vs ~0.14 at a 30-min grid, widening to
~0.46 vs ~0.05 at 60 min — the lead survives equal sampling and sharpens as the interval grows.
"""

from __future__ import annotations

import numpy as np

from common import ff, load_kickoffs, load_odds, load_results


def _ols(y: np.ndarray, cols: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """OLS with intercept; returns (slopes, t-stats) for the non-intercept columns."""
    X = np.column_stack([np.ones(len(y))] + cols)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ b
    n, k = X.shape
    cov = (resid @ resid) / (n - k) * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    return b[1:], (b / se)[1:]


def run(step_min: int, window_h: int = 24) -> None:
    H = step_min * 60
    odds, ko, res = load_odds(), load_kickoffs(), load_results()
    dPp, dKp, dKf, dPf, contemp = [], [], [], [], []
    for m in res:
        books = odds.get(m, {})
        P, K = books.get("polymarket"), books.get("kalshi")
        if m not in ko or not P or not K or len(P) < 5 or len(K) < 4:
            continue
        grid = [ko[m] - window_h * 3600 + i * H for i in range(int(window_h * 3600 / H) + 1)]
        Pv = [ff(P, t) for t in grid]
        Kv = [ff(K, t) for t in grid]
        for i in range(2, len(grid)):
            if not all((Pv[i], Pv[i - 1], Pv[i - 2], Kv[i], Kv[i - 1], Kv[i - 2])):
                continue
            if K[0][0] > grid[i - 2]:            # both books must have started
                continue
            for o in range(3):
                dPp.append(Pv[i - 1][o] - Pv[i - 2][o])   # Poly move, interval i-1
                dKp.append(Kv[i - 1][o] - Kv[i - 2][o])   # Kalshi move, interval i-1
                dKf.append(Kv[i][o] - Kv[i - 1][o])       # Kalshi move, interval i   (target)
                dPf.append(Pv[i][o] - Pv[i - 1][o])       # Poly move, interval i     (target)
                contemp.append((Pv[i][o] - Pv[i - 1][o], Kv[i][o] - Kv[i - 1][o]))
    dPp, dKp, dKf, dPf = map(np.array, (dPp, dKp, dKf, dPf))
    bK, tK = _ols(dKf, [dPp, dKp])                         # bK[0] = coef on dPp = Poly -> Kalshi
    bP, tP = _ols(dPf, [dKp, dPp])                         # bP[0] = coef on dKp = Kalshi -> Poly
    cc = np.corrcoef([c[0] for c in contemp], [c[1] for c in contemp])[0, 1]
    print(f"\n--- {step_min}-min grid (both forward-filled to the same grid), n={len(dKf)} ---")
    print(f"  contemporaneous corr(dPoly, dKalshi):                 {cc:+.3f}")
    print(f"  Poly_past  -> Kalshi_future | ctrl Kalshi momentum:   beta={bK[0]:+.3f}  (t={tK[0]:+.1f})")
    print(f"  Kalshi_past -> Poly_future  | ctrl Poly momentum:     beta={bP[0]:+.3f}  (t={tP[0]:+.1f})")
    print(f"  net lead (Poly - Kalshi):                             {bK[0] - bP[0]:+.3f}")


if __name__ == "__main__":
    print("Lead-lag between Polymarket and Kalshi (Granger, equal sampling).")
    for step in (30, 60, 90):
        run(step)
