"""Reproducible pre-match football baselines; no network or order execution."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from heapq import heappop, heappush
from itertools import product
from math import exp, fsum, isfinite, log, sqrt

CLASSES = ("casa", "empate", "fora")
MODEL_VERSION = "baselines-v0.1.0"


@dataclass(frozen=True)
class Match:
    id: str
    home: str
    away: str
    cutoff: datetime
    available_at: datetime
    goals_home: int
    goals_away: int

    def __post_init__(self):
        if not all(isinstance(s, str) and s.strip() and s == s.strip()
                   for s in (self.id, self.home, self.away)) or self.home == self.away:
            raise ValueError("Invalid match identity")
        if any(t.utcoffset() is None for t in (self.cutoff, self.available_at)):
            raise ValueError("Both timestamps must be timezone aware")
        if self.available_at <= self.cutoff:
            raise ValueError("A final score cannot be available at prediction time")
        if any(type(g) is not int or not 0 <= g <= 50 for g in (self.goals_home, self.goals_away)):
            raise ValueError("Invalid final score")

    @property
    def outcome(self):
        return "casa" if self.goals_home > self.goals_away else "fora" if self.goals_home < self.goals_away else "empate"


def poisson_masses(rate, tol=1e-12):
    if not isfinite(rate) or not 0 <= rate <= 12 or not 0 < tol < 1:
        raise ValueError("Rate or tail tolerance outside supported range")
    masses = [exp(-rate)]
    while 1 - fsum(masses) > tol:
        n = len(masses)
        if n >= 100:
            raise ArithmeticError("Poisson tail did not converge")
        masses.append(masses[-1] * rate / n)
    total = fsum(masses)
    return [p / total for p in masses]


def score_markets(home_rate, away_rate):
    one_x_two = dict.fromkeys(CLASSES, 0.0)
    over, btts = 0.0, 0.0
    for (h, p), (a, q) in product(enumerate(poisson_masses(home_rate)), enumerate(poisson_masses(away_rate))):
        mass = p * q
        one_x_two["casa" if h > a else "fora" if a > h else "empate"] += mass
        if h + a >= 3:
            over += mass
        if h > 0 and a > 0:
            btts += mass
    return {"1x2": one_x_two, "over_2_5": over, "btts": btts}


def proportional_devig(prices):
    if len(prices) < 2 or any(type(x) not in (int, float) or not isfinite(x) or x <= 1 for x in prices):
        raise ValueError("Complete, valid decimal odds required")
    total = fsum(1 / p for p in prices)
    return {"overround": total - 1, "probabilities": [(1 / p) / total for p in prices]}


def expected_value(probability, decimal_odds):
    """Illustrative net payoff per unit for one outcome, no pushes."""
    if not isfinite(probability) or not 0 <= probability <= 1 or not isfinite(decimal_odds) or decimal_odds <= 1:
        raise ValueError("Invalid probability or odds")
    return probability * decimal_odds - 1


def openfootball_day_records(document, *, competition, season, timezone_local):
    """Approximate daily replay only; neither kickoff times nor historical availability are asserted."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(timezone_local)
    rows, skipped = [], 0
    for match in document["matches"]:
        score = match.get("score")
        if not isinstance(score, dict) or score.get("ft") is None:
            skipped += 1
            continue
        ft = score["ft"]
        if not isinstance(ft, list) or len(ft) != 2:
            raise ValueError("Invalid openfootball score.ft")
        local_day = datetime.strptime(match["date"], "%Y-%m-%d").replace(tzinfo=tz)
        identity = "/".join((competition, season, match["date"], match["team1"], match["team2"]))
        rows.append(Match(identity, match["team1"], match["team2"],
                          local_day.astimezone(timezone.utc),
                          (local_day + timedelta(days=2)).astimezone(timezone.utc), *ft))
    return rows, skipped


class Baselines:
    """Recency-unweighted, regularised rates and transparent Elo-Davidson comparator."""
    def __init__(self):
        self.home = defaultdict(lambda: [0, 0, 0])
        self.away = defaultdict(lambda: [0, 0, 0])
        self.rating = defaultdict(lambda: 1500.0)
        self.n = self.hg = self.ag = self.draws = 0
        self.class_counts = dict.fromkeys(CLASSES, 0)

    @staticmethod
    def smooth(k, n, prior, weight=8):
        return (k + weight * prior) / (n + weight)

    def ratings(self, m):
        ratio = 10 ** ((self.rating[m.home] + 50 - self.rating[m.away]) / 400)
        draw_rate = self.smooth(self.draws, self.n, .27, 24)
        draw_weight = 2 * draw_rate / (1 - draw_rate) * sqrt(ratio)
        total = ratio + 1 + draw_weight
        return dict(zip(CLASSES, (ratio / total, draw_weight / total, 1 / total)))

    def score_rates(self, m):
        """Expected goal counts for the existing independent Poisson model."""
        hbase = self.smooth(self.hg, self.n, 1.45, 24)
        abase = self.smooth(self.ag, self.n, 1.15, 24)
        hn, hf, hc = self.home[m.home]
        an, af, ac = self.away[m.away]
        h = self.smooth(hf, hn, hbase) * self.smooth(ac, an, hbase) / hbase
        a = self.smooth(af, an, abase) * self.smooth(hc, hn, abase) / abase
        return h, a

    def predict(self, m):
        h, a = self.score_rates(m)
        prior = {k: (self.class_counts[k]+1)/(self.n+3) for k in CLASSES}
        return {"frequencia": {"1x2": prior},
                "elo_davidson": {"1x2": self.ratings(m)},
                "poisson_independente": score_markets(h, a)}

    def observe(self, m):
        p = self.ratings(m)
        expected = p["casa"] + .5 * p["empate"]
        actual = {"casa": 1, "empate": .5, "fora": 0}[m.outcome]
        delta = 24 * (actual - expected)
        self.rating[m.home] += delta
        self.rating[m.away] -= delta
        self.class_counts[m.outcome] += 1
        self.n += 1
        self.hg += m.goals_home
        self.ag += m.goals_away
        self.draws += int(m.outcome == "empate")
        for record, gf, ga in [(self.home[m.home], m.goals_home, m.goals_away),
                               (self.away[m.away], m.goals_away, m.goals_home)]:
            record[0] += 1
            record[1] += gf
            record[2] += ga


def replay(matches, test_start):
    """No updates from results not strictly available at the cutoff."""
    ordered = sorted(matches, key=lambda a: (a.cutoff, a.id))
    if len({m.id for m in ordered}) != len(ordered):
        raise ValueError("Duplicate event")
    if test_start.utcoffset() is None:
        raise ValueError("Test start must have timezone")
    fit, pending, scored = Baselines(), [], []
    for m in ordered:
        while pending and pending[0][0] < m.cutoff:
            fit.observe(heappop(pending)[2])
        if m.cutoff >= test_start:
            scored.append({"event_id": m.id, "cutoff": m.cutoff.isoformat(),
                           "training_matches": fit.n, "prediction": fit.predict(m),
                           "outcome": m.outcome, "over_2_5": m.goals_home+m.goals_away>=3,
                           "btts": min(m.goals_home,m.goals_away)>0})
        heappush(pending, (m.available_at, m.id, m))
    return scored


def metrics(rows):
    if not rows:
        raise ValueError("No test matches in the requested period")
    out = {}
    for model in rows[0]["prediction"]:
        loss = brier = accuracy = 0.0
        for row in rows:
            p = row["prediction"][model]["1x2"]
            y = row["outcome"]
            loss -= log(max(1e-15, p[y]))
            brier += fsum((p[k] - (k == y)) ** 2 for k in CLASSES)
            accuracy += max(p, key=p.get) == y
        n = len(rows)
        out[model] = {"n": n, "log_loss": loss / n, "brier": brier / n, "accuracy": accuracy / n}
        if "over_2_5" in rows[0]["prediction"][model]:
            for market in ("over_2_5", "btts"):
                out[model][market] = {"brier": fsum((r["prediction"][model][market] - r[market]) ** 2 for r in rows)/n}
    return out
