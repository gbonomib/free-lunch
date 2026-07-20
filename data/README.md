# Data

Three files, ~3 MB total. All derived from public prediction-market APIs during the 2026
World Cup; no personal data, nothing proprietary. Outcomes are indexed **0 = home, 1 = draw,
2 = away** everywhere.

### `odds.csv.gz` — the moneyline time series (both books)

The win/draw/loss prices for every match, from both venues, sampled through the tournament.
Prices are **normalised** (each row's three probabilities sum to 1); the raw bid/ask is *not*
here — see the note on spreads below.

| column | meaning |
|---|---|
| `match_id` | e.g. `WC2026-072` |
| `source` | `polymarket` or `kalshi` |
| `ts` | ISO-8601 UTC timestamp of the snapshot |
| `p_home`, `p_draw`, `p_away` | normalised probabilities (sum to 1) |

Polymarket was polled more frequently than Kalshi. **That is a property of the data collection,
not evidence about which market leads** — leadership is established separately, at equal sampling,
in `src/leadlag.py`.

### `results.csv` — final scores

`match_id`, `score_home`, `score_away` for all 104 matches (regulation/AET as recorded) — the
full tournament, third-place play-off and final included.

### `matches.csv` — fixtures

`match_id`, `home_team`, `away_team`, `kickoff_utc`, `stage`. "Home"/"away" are only the
listed order — the World Cup is played at neutral venues.

### On bid/ask spreads

The bundled prices are **mid** prices (normalised as above), so they carry no spread. The
one-cent (1pp) spread the analysis compares against was pulled **live** from each venue's public
order-book API two days before the final and is recorded as a constant in `src/gapdist.py`
(`LIVE_SPREAD_PP`), not stored as a series.
