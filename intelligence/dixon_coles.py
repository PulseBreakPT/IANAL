"""Regularised, time-weighted Dixon–Coles score model (standard library)."""
from collections import Counter
from math import exp, fsum, isfinite, log, sqrt

from .core import CLASSES, poisson_masses


def adjustment(home, away, h, a, rho):
    """Return tau and partial derivatives by log(home), log(away), rho."""
    if (h, a) == (0, 0):
        v = -home * away * rho
        return 1 + v, v, v, -home * away
    if (h, a) == (0, 1):
        return 1 + home * rho, home * rho, 0, home
    if (h, a) == (1, 0):
        return 1 + away * rho, 0, away * rho, away
    if (h, a) == (1, 1):
        return 1 - rho, 0, 0, -1
    return 1, 0, 0, 0


def score_distribution(home, away, rho):
    if not all(map(isfinite, (home, away, rho))) or not all(
        adjustment(home, away, h, a, rho)[0] > 0 for h, a in ((0, 0), (0, 1), (1, 0), (1, 1))
    ):
        raise ValueError("Invalid Dixon–Coles parameters")
    cells = [(h, a, p * q * adjustment(home, away, h, a, rho)[0])
             for h, p in enumerate(poisson_masses(home))
             for a, q in enumerate(poisson_masses(away))]
    total = fsum(p for _, _, p in cells)
    return [(h, a, p / total) for h, a, p in cells]


def markets(cells):
    outcomes, over, both = dict.fromkeys(CLASSES, 0.0), 0.0, 0.0
    for h, a, p in cells:
        outcomes["casa" if h > a else "fora" if a > h else "empate"] += p
        over += p * (h + a >= 3)
        both += p * (min(h, a) > 0)
    return {"1x2": outcomes, "over_2_5": over, "btts": both}


class DixonColes:
    """Fixed research configuration. Teams with no history receive zero (league) effects."""
    half_life_days = 180
    penalty = 2.0
    iterations = 100
    log_rate_limits = (log(.03), log(6))

    @classmethod
    def rate(cls, z):
        lo, hi = cls.log_rate_limits
        return exp(max(lo, min(hi, z))), lo < z < hi

    def fit(self, history, at):
        # Defence effects express goals conceded; shrinkage pins the intercept/effect ambiguity.
        if at.utcoffset() is None:
            raise ValueError("Timezone-aware fit timestamp required")
        history = sorted(history, key=lambda m: (m.available_at, m.id))
        if any(m.available_at >= at or m.cutoff >= at for m in history):
            raise ValueError("Result not strictly available at the training cutoff")
        teams = sorted({team for m in history for team in (m.home, m.away)})
        self.teams = {team: 3 + 2 * i for i, team in enumerate(teams)}
        self.counts = Counter(team for m in history for team in (m.home, m.away))
        rows = [(self.teams[m.home], self.teams[m.away], m.goals_home, m.goals_away,
                 2 ** (-(at - m.cutoff).total_seconds() / 86400 / self.half_life_days))
                for m in history]
        self.params = theta = [log(1.15), log(1.45/1.15), 0.] + [0.] * (2 * len(teams))
        self.training_matches = len(rows)
        if not rows:
            return self
        scale = max(1.0, fsum(row[-1] for row in rows))
        first = [0.] * len(theta)
        second = first.copy()
        for step in range(1, self.iterations + 1):
            grad = [0., 0., self.penalty * theta[2]] + [self.penalty*x for x in theta[3:]]
            for i, j, h, a, w in rows:
                lam, h_unclipped = self.rate(theta[0] + theta[1] + theta[i] + theta[j+1])
                mu, a_unclipped = self.rate(theta[0] + theta[j] + theta[i+1])
                tau, dh, da, dr = adjustment(lam, mu, h, a, theta[2])
                g = w * (lam - h - dh/tau) * h_unclipped
                k = w * (mu - a - da/tau) * a_unclipped
                grad[0] += g + k
                grad[1] += g
                grad[2] -= w * dr/tau
                grad[i] += g
                grad[j+1] += g
                grad[j] += k
                grad[i+1] += k
            for i, g in enumerate(grad):
                g /= scale
                first[i] = .9*first[i] + .1*g
                second[i] = .999*second[i] + .001*g*g
                theta[i] -= .025 * (first[i]/(1-.9**step)) / (sqrt(second[i]/(1-.999**step)) + 1e-8)
            # With rates <= 6 these bounds keep all four tau corrections strictly positive.
            theta[2] = max(-.16, min(.027, theta[2]))
        return self

    def predict(self, home, away):
        def effect(team, offset):
            i = self.teams.get(team)
            return self.params[i + offset] if i is not None else 0.
        intercept, venue, rho = self.params[:3]
        lam, _ = self.rate(intercept + venue + effect(home, 0) + effect(away, 1))
        mu, _ = self.rate(intercept + effect(away, 0) + effect(home, 1))
        return {"rates": [lam, mu], "rho": rho, **markets(score_distribution(lam, mu, rho))}
