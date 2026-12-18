"""Descriptive pre-match uncertainty and paired prospective model checks."""
from collections import Counter
from math import fsum, log

from .core import CLASSES, score_markets
from .openligadb import _unit


def score_details(cells, primary, rates):
    """One exact joint distribution; analytic sensitivity is not a confidence interval."""
    top = sorted(cells, key=lambda x: (-x[2], x[0] + x[1], x[0], x[1]))[:5]
    # At exactly zero two Poisson marginals may yield one cell; no invented zero
    # tail outside the numerical model is needed. Production rates are positive.
    total, margins = Counter(), Counter()
    for h, a, p in cells:
        total[h+a] += p
        margins[h-a] += p
    diagonal = [fsum(p for h, a, p in cells if h == a == n) for n in range(3)]
    diagonal.append(fsum(p for h, a, p in cells if h == a and h > 2))
    home, away = rates
    # Each perturbation tests sensitivity to one rate or an opposed pair. These
    # are not probabilistically weighted and do not stand in for injuries.
    multipliers = ((.9, 1), (1.1, 1), (1, .9), (1, 1.1), (.9, 1.1), (1.1, .9))
    alternatives = [score_markets(min(12, home*h), min(12, away*a))['1x2'] for h, a in multipliers]
    key = max(CLASSES, key=primary.get)
    return {
        'top5_scores': [{'home': h, 'away': a, 'probability_milli': _unit(p)} for h, a, p in top],
        'top3_mass_milli': _unit(fsum(p for _, _, p in top[:3])),
        'top5_mass_milli': _unit(fsum(p for _, _, p in top)),
        'draw_scores_milli': [_unit(p) for p in diagonal],
        'clean_sheet_milli': [_unit(fsum(p for h, a, p in cells if a == 0)),
                              _unit(fsum(p for h, a, p in cells if h == 0))],
        'win_by_three_plus_milli': [_unit(fsum(p for h, a, p in cells if h-a >= 3)),
                                    _unit(fsum(p for h, a, p in cells if a-h >= 3))],
        'modal_total_goals': max(total, key=lambda n: (total[n], -n)),
        'modal_signed_margin': max(margins, key=lambda n: (margins[n], -abs(n), -n)),
        'normalized_entropy': round(-fsum(p*log(p) for p in primary.values() if p) / log(3), 6),
        'sensitivity_milli': _unit(max(abs(v[key] - primary[key]) for v in alternatives)),
        'tipping_scenarios': sum(max(CLASSES, key=v.get) != key for v in alternatives),
        'scenario_count': len(alternatives),
    }


def _outcome(e):
    home, away = e['result']
    return 0 if home > away else 1 if home == away else 2


def _metrics(rows):
    if not rows:
        return {'resolved': 0, 'correct': 0, 'accuracy': None, 'log_loss': None, 'brier': None}
    n = len(rows)
    correct = sum(max(range(3), key=p.__getitem__) == y for p, y in rows)
    return {'resolved': n, 'correct': correct, 'accuracy': round(correct/n, 6),
            'log_loss': round(fsum(-log(max(1e-15, p[y]/1000)) for p, y in rows)/n, 6),
            'brier': round(fsum((p[i]/1000 - (i == y))**2 for p, y in rows for i in range(3))/n, 6)}


def model_audit(settled):
    """Compare rivals only on the intersection of real scored games and forecasts."""
    challengers = {}
    groups = {}
    for kind in ('elo', 'dixon_coles'):
        paired, baseline = [], []
        for e in settled:
            latest = e['latest']
            alt = (latest.get('details') or {}).get('comparators_1x2_milli', {}).get(kind)
            if alt is None:
                continue
            y = _outcome(e)
            paired.append((alt, y))
            baseline.append((latest['probabilities']['1x2'], y))
        cmp, reference = _metrics(paired), _metrics(baseline)
        challengers[kind] = {**cmp, 'baseline_log_loss': reference['log_loss'],
                             'baseline_brier': reference['brier']}
    for e in settled:
        league = e.get('competition')
        if league:
            groups.setdefault(league, []).append((e['latest']['probabilities']['1x2'], _outcome(e)))
    return {'challengers': challengers, 'by_competition': {k: _metrics(v) for k, v in sorted(groups.items())}}
