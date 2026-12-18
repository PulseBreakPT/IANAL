"""Point-in-time historical analogues for one competition (research only).

The returned frequencies describe a neighbour sample. They are not calibrated
forecast probabilities, recommendations, or inputs to the production model.
"""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from heapq import heappop, heappush
from math import fsum, isfinite, sqrt
from statistics import pstdev

from .core import Baselines, CLASSES, Match

VERSION = "analogues-v1"
MIN_SAMPLE = 30
MAX_SAMPLE = 50
MIN_TEAM_HISTORY = 3
MAX_DISTANCE = 1.10
# Defensible fixed scale floors prevent an almost constant feature dominating.
_SCALE_FLOORS = (30.0, 30.0, 0.15, 0.15)


@dataclass(frozen=True)
class _Fixture:
    home: str
    away: str


@dataclass(frozen=True)
class _Reference:
    match: Match
    features: tuple[float, ...]


def _support(fit, team):
    h = fit.home.get(team, (0,))
    a = fit.away.get(team, (0,))
    return h[0] + a[0]


def _features(fit, home, away):
    h, a = fit.score_rates(_Fixture(home, away))
    return (fit.rating[home], fit.rating[away], h, a)


def _aware(value):
    return isinstance(value, datetime) and value.utcoffset() is not None


def _team(value):
    return isinstance(value, str) and value != "" and value.strip() == value


def _distance(target, row, scale):
    return sqrt(fsum(((x - y) / s) ** 2 for x, y, s in zip(target, row, scale)) / len(scale))


class Analogues:
    """Precompute causal feature snapshots, then query at an issuance cutoff.

    Supply only one competition's Match records and stable, provider-mapped
    team IDs. Pass as_of when computing a forecast before kickoff. Omit it
    only for historical replay at kickoff. Match.available_at must represent
    when the result was actually known, not its date of occurrence.
    """
    def __init__(self, history, references):
        self._history = history
        self._references = references

    @classmethod
    def from_history(cls, history):
        rows = tuple(history)
        if any(not isinstance(m, Match) for m in rows):
            raise TypeError("History must contain Match records")
        if len({m.id for m in rows}) != len(rows):
            raise ValueError("Duplicate historical match ID")
        by_kickoff = sorted(rows, key=lambda m: (m.cutoff, m.id))
        fit, pending, refs = Baselines(), [], []
        for m in by_kickoff:
            while pending and pending[0][0] < m.cutoff:
                fit.observe(heappop(pending)[2])
            if min(_support(fit, m.home), _support(fit, m.away)) >= MIN_TEAM_HISTORY:
                refs.append(_Reference(m, _features(fit, m.home, m.away)))
            heappush(pending, (m.available_at, m.id, m))
        return cls(tuple(sorted(rows, key=lambda m: (m.available_at, m.id))), tuple(refs))

    def query(self, home, away, kickoff, *, as_of=None):
        """Return a JSON-serializable descriptive result; never place bets."""
        cutoff = kickoff if as_of is None else as_of
        if not (_aware(kickoff) and _aware(cutoff)) or cutoff > kickoff:
            raise ValueError("Timezone-aware issuance must not be after kickoff")
        if not (_team(home) and _team(away)) or home == away:
            raise ValueError("Distinct stable team IDs required")

        refs = [r for r in self._references if r.match.available_at < cutoff]
        result = {
            "version": VERSION,
            "as_of": cutoff.isoformat(),
            "kickoff": kickoff.isoformat(),
            "eligible_count": len(refs),
            "nearby_count": 0,
            "sample_count": 0,
            "median_distance": None,
            "frequencies": None,
            "neighbours": [],
            "reason": None,
        }
        fit = Baselines()
        for m in self._history:
            if m.available_at >= cutoff:
                break
            fit.observe(m)
        if min(_support(fit, home), _support(fit, away)) < MIN_TEAM_HISTORY:
            result["reason"] = "insufficient_team_history"
            return result
        if len(refs) < MIN_SAMPLE:
            result["reason"] = "insufficient_reference_history"
            return result

        # Differences cancel the fitted means; only sample scale is needed.
        variations = tuple(pstdev(col) for col in zip(*(r.features for r in refs)))
        if sum(v > 1e-12 for v in variations) < 2:
            result["reason"] = "insufficient_feature_variation"
            return result
        scale = tuple(max(s, floor) for s, floor in zip(variations, _SCALE_FLOORS))
        target = _features(fit, home, away)
        if not all(isfinite(x) for x in target):
            result["reason"] = "invalid_target_features"
            return result
        ranked = sorted(
            ((_distance(target, r.features, scale), r.match.id, r.match) for r in refs),
            key=lambda row: row[:2],
        )
        nearby = [row for row in ranked if row[0] <= MAX_DISTANCE]
        result["nearby_count"] = len(nearby)
        if len(nearby) < MIN_SAMPLE:
            result["reason"] = "insufficient_nearby_matches"
            return result

        selected = nearby[:MAX_SAMPLE]
        n = len(selected)
        midpoint = (selected[(n - 1) // 2][0] + selected[n // 2][0]) / 2
        outcomes = Counter(m.outcome for _, _, m in selected)
        result.update(
            sample_count=n,
            median_distance=round(midpoint, 4),
            frequencies={
                "1x2": {label: outcomes[label] / n for label in CLASSES},
                "over_2_5": sum(m.goals_home + m.goals_away > 2 for _, _, m in selected) / n,
                "btts": sum(min(m.goals_home, m.goals_away) > 0 for _, _, m in selected) / n,
            },
            neighbours=[
                {"id": match_id, "distance": round(distance, 4)}
                for distance, match_id, _ in selected
            ],
        )
        return result
