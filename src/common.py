"""Shared data access for the analysis scripts.

Everything reads the bundled CSVs under ``data/`` — there is no external database and no
network call. Prices are the two books' win/draw/loss probabilities, normalised to sum to 1;
outcomes are indexed 0 = home, 1 = draw, 2 = away throughout.
"""

from __future__ import annotations

import csv
import gzip
from collections import defaultdict
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

Series = list[tuple[float, tuple[float, float, float]]]   # [(epoch, (home, draw, away)), ...]


def _epoch(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def load_odds() -> dict[str, dict[str, Series]]:
    """{match_id: {'polymarket'|'kalshi': [(epoch, (h, d, a)), ...] sorted}}."""
    out: dict[str, dict[str, Series]] = defaultdict(lambda: defaultdict(list))
    with gzip.open(DATA / "odds.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            out[r["match_id"]][r["source"]].append(
                (_epoch(r["ts"]), (float(r["p_home"]), float(r["p_draw"]), float(r["p_away"]))))
    for m in out.values():
        for s in m.values():
            s.sort()
    return {k: dict(v) for k, v in out.items()}


def load_results() -> dict[str, int]:
    """{match_id: outcome} where outcome is 0 home / 1 draw / 2 away."""
    out: dict[str, int] = {}
    with open(DATA / "results.csv") as f:
        for r in csv.DictReader(f):
            h, a = int(r["score_home"]), int(r["score_away"])
            out[r["match_id"]] = 0 if h > a else (1 if h == a else 2)
    return out


def load_kickoffs() -> dict[str, float]:
    """{match_id: kickoff epoch}."""
    out: dict[str, float] = {}
    with open(DATA / "matches.csv") as f:
        for r in csv.DictReader(f):
            if r["kickoff_utc"]:
                out[r["match_id"]] = _epoch(r["kickoff_utc"])
    return out


def ff(series: Series, t: float) -> tuple[float, float, float] | None:
    """Forward-fill: the last (h, d, a) at or before time ``t`` (None if the series hasn't begun)."""
    v = None
    for e, p in series:
        if e <= t:
            v = p
        else:
            break
    return v


def _normalise(h: float, d: float, a: float) -> tuple[float, float, float]:
    s = h + d + a
    return (h / s, d / s, a / s) if s else (1 / 3, 1 / 3, 1 / 3)


def blended_series(books: dict[str, Series]) -> Series:
    """Equal-weight blend of the two books at every snapshot time, normalised to sum to 1,
    each source forward-filled. Mirrors how the live engine combined Polymarket and Kalshi."""
    srcs = list(books.values())
    times = sorted({t for s in srcs for t, _ in s})
    out: Series = []
    for t in times:
        vals = [v for s in srcs if (v := ff(s, t)) is not None]
        if not vals:
            continue
        out.append((t, _normalise(*(sum(v[o] for v in vals) / len(vals) for o in range(3)))))
    return out


def result_of(sh: int, sa: int) -> int:
    return 0 if sh > sa else (1 if sh == sa else 2)
