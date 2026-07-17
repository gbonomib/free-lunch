# prediction-market-arbitrage

Can you arbitrage one prediction market against another that trails it?

During the 2026 World Cup, two independent books priced every match: **Polymarket** and
**Kalshi**. This repo is the data and the code behind a short investigation into whether one
of them leads the other, and whether the resulting mispricing is worth trading. It's the
companion to the essay *The edge in a lagged book* (link on publication).

Short answer: **the lead is real and provable, but the edge lives inside the bid-ask spread.**

## What it finds

Each script reproduces one claim from the essay, straight from the bundled data.

- **One book genuinely leads — and it isn't a sampling artifact.** `leadlag.py`. A market is not
  "fast" because it's polled more often; it leads only if it *anticipates the other's trend*. Put
  both books on the same time grid and run a Granger test (each book's past move predicting the
  other's *future* move, controlling for the other's own momentum, strictly past-to-future).
  Polymarket leads Kalshi **0.38 vs 0.14** (t = 42 vs 12) at a 30-minute grid, widening to
  **0.46 vs 0.05** at 60 minutes — Kalshi with almost no power to anticipate Polymarket. The lead
  survives equal sampling.

- **Betting the match is unprovable; the hedged pair trade is provable.** `pairtrade.py`.
  Backing the value outcome at the trailing book's odds and settling on the result returns +17%
  in-sample (96 bets) — but the match variance leaves a 90% CI of roughly **[−24%, +63%]**:
  unconfirmable. Go market-neutral instead (long the outcome on the leading book, short it on the
  trailing one) and the result cancels; only convergence remains. That trade is **positive in 100%
  of the 102 matches** (t ≈ 13). The hedge is what turns an unprovable bet into a provable one.

- **The frozen book's edge is mostly accumulated lag.** `lagcurve.py`. Treating a book as a lagged
  mirror of the live blend, the value-ratio edge is ~0.5% at a 5-minute lag (median zero),
  **4.8% (median 3.0%) at an hour**, 8% by a day. Pushed to a fortnight — roughly the horizon the
  real book stood frozen for — it reaches **14.6%** on the 36 matches with that much history,
  closing on the frozen book's ~16%.

- **The gap is narrower than a single tick.** `gapdist.py`. The moment-to-moment disagreement
  between the two books is a **median of 0.63pp** and clears 1pp only **13%** of the time. Both
  books quote a **one-cent (1pp) spread** (pulled live from each venue's order-book API two days
  before the final). So ~87% of the time the mispricing sits inside a single tick — real in the
  mid-prices, gone at the touch.

## Reproduce

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python src/leadlag.py     # the lead-lag test
python src/pairtrade.py   # directional vs market-neutral, settled on results
python src/lagcurve.py    # edge as a function of quote lag
python src/gapdist.py     # cross-book gap vs the measured spread
```

No database, no network — everything reads the CSVs in `data/` (see [`data/README.md`](data/README.md)).

## Caveats

All P&L is **frictionless** — mid prices normalised to sum to one, no bid/ask, no fees. That is
the point of
`gapdist.py`: the real spread is wider than the gap, so the statistical edge does not survive
execution on these two books. Kalshi additionally charges trading fees that Polymarket does not.
"Home"/"away" is only the listed fixture order; the tournament is played at neutral venues.

## Licence

Code under the MIT licence (see `LICENSE`). The data are derived from public prediction-market
APIs and carry no personal or proprietary information.
