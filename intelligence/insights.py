"""Camada derivada de uma edição congelada: golos esperados, confiança validada e mercados mais seguros."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from math import exp, fsum, log, sqrt
from pathlib import Path

from .core import CLASSES, poisson_masses
from .integrity import wilson
from .lab import canonical, verify_archive
from .openligadb import _normalised_percent

VERSION = "ianal-inteligencia-1.0.0"
DIVERGE = "Modelos divergem no desfecho mais provável"
THIN = "Histórico recente insuficiente"
TIERS = ((.60, "alta"), (.48, "media"), (0., "baixa"))
SPLIT = .12
HORIZON = 21
ELITE = .90
SHARES = (.1, .2, .3, .5, 1.)
# Taxa de referência sem informação de cada mercado; a fiabilidade só encolhe o excesso sobre ela.
MARKETS = {"1": 1/3, "X": 1/3, "2": 1/3, "1X": 2/3, "X2": 2/3, "12": 2/3,
           "+1.5": .5, "-1.5": .5, "+2.5": .5, "-2.5": .5, "-3.5": .5, "+3.5": .5,
           "btts": .5, "no_btts": .5}
OUTCOME_MARKETS = {"1", "X", "2", "1X", "X2", "12"}


def _over(total, line):
    """P(golos totais > line) para uma soma de Poisson independentes."""
    term, below = exp(-total), 0.
    for k in range(int(line) + 1):
        below += term
        term *= total / (k + 1)
    return max(0., 1. - below)


def _one_x_two(home, away):
    p, q = poisson_masses(home), poisson_masses(away)
    cdf, running = [], 0.
    for x in q:
        running += x
        cdf.append(running)
    win = fsum(p[i] * cdf[min(i, len(cdf)) - 1] for i in range(1, len(p)))
    draw = fsum(p[i] * q[i] for i in range(min(len(p), len(q))))
    return [win, draw, max(0., 1. - win - draw)]


def _loss(home, away, target):
    model = [*_one_x_two(home, away), _over(home + away, 2),
             (1 - exp(-home)) * (1 - exp(-away))]
    return fsum((x - y) ** 2 for x, y in zip(model, target))


def fit_rates(one_x_two, over, btts):
    """Recupera os golos esperados de casa e fora que reproduzem as probabilidades publicadas."""
    target = [*one_x_two, over, btts]
    lo, hi = .02, 11.
    for _ in range(70):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _over(mid, 2) < min(max(over, 1e-4), 1 - 1e-4) else (lo, mid)
    total = (lo + hi) / 2
    share = min(.85, max(.15, .5 + (one_x_two[0] - one_x_two[2]) / 2))
    home, away = total * share, total * (1 - share)
    best, step = _loss(home, away, target), .25
    while step > 1e-6:
        for dh, da in ((step, 0), (-step, 0), (0, step), (0, -step), (step, -step), (-step, step)):
            h, a = home + dh, away + da
            if .02 <= h <= 8 and .02 <= a <= 8 and (value := _loss(h, a, target)) < best:
                home, away, best = h, a, value
                break
        else:
            step /= 2
    return home, away, sqrt(best / len(target))


def market_probabilities(one_x_two, over, btts, home, away):
    """Mercados publicados quando existem; os restantes vêm dos golos esperados ajustados."""
    h, d, a = one_x_two
    total = home + away
    return {"1": h, "X": d, "2": a, "1X": h + d, "X2": d + a, "12": h + a,
            "+1.5": _over(total, 1), "-1.5": 1 - _over(total, 1),
            "+2.5": over, "-2.5": 1 - over,
            "+3.5": _over(total, 3), "-3.5": 1 - _over(total, 3),
            "btts": btts, "no_btts": 1 - btts,
            "clean_home": exp(-away), "clean_away": exp(-home)}


def horizon_factor(days):
    if days <= 7:
        return 1.
    if days <= HORIZON:
        return 1 - .2 * (days - 7) / (HORIZON - 7)
    return max(.6, .8 - .2 * (days - HORIZON) / 39)


def spread_of(primary, alternatives):
    key = max(CLASSES, key=primary.get)
    values = [primary[key], *(p[key] for p in alternatives)]
    return max(values) - min(values)


def factors(days, spread, reasons, expected_spread):
    """Fiabilidade da previsão: horizonte, divergência entre modelos e histórico."""
    if spread is None:
        spread = expected_spread["high" if DIVERGE in reasons else "low"]
    return {"horizonte": horizon_factor(days), "modelos": 1 - min(spread, .3),
            "historico": .85 if THIN in reasons else 1.}


def adjusted(probability, baseline, factor):
    return baseline + (probability - baseline) * factor


def tier(probability):
    return next(name for limit, name in TIERS if probability >= limit)


def safest(markets, f):
    """O mercado com maior probabilidade depois de encolher para a taxa sem informação."""
    goals = f["horizonte"] * f["historico"]
    scored = {k: adjusted(markets[k], base, goals * (f["modelos"] if k in OUTCOME_MARKETS else 1))
              for k, base in MARKETS.items()}
    key = max(scored, key=lambda k: (scored[k], -list(MARKETS).index(k)))
    return key, scored[key]


def confidence(one_x_two, f):
    pick = max(range(3), key=lambda i: (one_x_two[i], -i))
    value = adjusted(one_x_two[pick], 1/3, f["horizonte"] * f["modelos"] * f["historico"])
    return CLASSES[pick], value


def hit(market, score):
    h, a = score
    total = h + a
    return {"1": h > a, "X": h == a, "2": h < a, "1X": h >= a, "X2": h <= a, "12": h != a,
            "+1.5": total > 1, "-1.5": total < 2, "+2.5": total > 2, "-2.5": total < 3,
            "+3.5": total > 3, "-3.5": total < 4, "btts": min(h, a) > 0, "no_btts": min(h, a) == 0}[market]


def _summary(rows):
    n, hits = len(rows), sum(ok for _, ok in rows)
    low, high = wilson(hits, n) if n else (None, None)
    return {"n": n, "hits": hits, "rate": hits / n if n else None,
            "interval_95": [low, high] if n else None,
            "mean_estimate": fsum(p for p, _ in rows) / n if n else None}


def coverage(rows):
    """Acerto quando só se aceitam as previsões mais fortes: a troca entre cobertura e precisão."""
    ordered = sorted(rows, key=lambda r: -r[0])
    out = []
    for share in SHARES:
        chosen = ordered[:max(1, round(len(ordered) * share))]
        hits = sum(ok for _, ok in chosen)
        out.append({"share": share, "n": len(chosen), "hits": hits, "rate": hits / len(chosen),
                    "threshold": chosen[-1][0]})
    return out


def validate(lab):
    """Aplica exatamente as mesmas regras ao arquivo retrospetivo e mede o acerto real."""
    if lab["mode"] != "retrospective" or not verify_archive(lab["archive"], lab["root_digest"]):
        raise ValueError("Arquivo retrospetivo inválido")
    spreads, rows = {"low": [], "high": []}, []
    for row in lab["archive"]:
        p = row["snapshot"]["prediction"]
        poisson = p["poisson_independente"]
        s = spread_of(poisson["1x2"], [p["elo_davidson"]["1x2"], p["dixon_coles"]["1x2"]])
        spreads["high" if s > SPLIT else "low"].append(s)
        rows.append((row, poisson, s))
    expected = {k: fsum(v) / len(v) for k, v in spreads.items()}
    tiers, picks, pools = {name: [] for _, name in TIERS}, [], {"consenso": [], "poisson": []}
    for row, poisson, s in rows:
        p = row["snapshot"]["prediction"]
        y, score = row["result"]["outcome"], row["final_score"]
        thin = [THIN] if row["snapshot"]["low_history"] else []
        f = factors(0, s, thin, expected)
        probs = [poisson["1x2"][k] for k in CLASSES]
        key, value = confidence(probs, f)
        tiers[tier(value)].append((value, key == y))
        home, away, _ = fit_rates(probs, poisson["over_2_5"], poisson["btts"])
        market, chance = safest(market_probabilities(probs, poisson["over_2_5"], poisson["btts"], home, away), f)
        picks.append((chance, hit(market, score)))
        pool = {k: fsum(p[m]["1x2"][k] for m in ("poisson_independente", "elo_davidson", "dixon_coles")) / 3
                for k in CLASSES}
        for name, q in (("consenso", pool), ("poisson", poisson["1x2"])):
            pools[name].append((q, y))
    models = {}
    for name, items in pools.items():
        n = len(items)
        models[name] = {"log_loss": fsum(-log(max(q[y], 1e-15)) for q, y in items) / n,
                        "brier": fsum((q[k] - (k == y)) ** 2 for q, y in items for k in CLASSES) / n,
                        "accuracy": sum(max(q, key=q.get) == y for q, y in items) / n}
    return expected, {"sample": len(rows), "lab_root_digest": lab["root_digest"],
                      "scope": "Liga Portugal, previsões reconstruídas depois dos jogos",
                      "tiers": {k: _summary(v) for k, v in tiers.items()},
                      "safest": _summary(picks), "models": models,
                      "elite": _summary([r for r in picks if r[0] >= ELITE]),
                      "coverage": {"1x2": coverage([r for t in tiers.values() for r in t]), "safest": coverage(picks)},
                      "expected_spread": expected}


def _milli(x):
    return round(1000 * x)


def build(edition, portugal, lab):
    payload = {k: v for k, v in edition.items() if k != "digest"}
    if edition["mode"] != "prospective" or sha256(canonical(payload)).hexdigest() != edition["digest"]:
        raise ValueError("Edição alterada ou inválida")
    if edition["portugal_snapshot_digest"] != portugal["digest"]:
        raise ValueError("Jornada portuguesa não corresponde à edição")
    expected, validation = validate(lab)
    issued = datetime.fromisoformat(edition["issued_at"])
    local = {"pt.1/" + g["id"]: g for g in portugal["games"]}
    games, ranking = {}, []
    for g in edition["games"]:
        days = (datetime.fromisoformat(g["kickoff_source_utc"]) - issued).total_seconds() / 86400
        pt, spread, consensus = local.get(g["id"]), None, None
        if pt:
            source = pt["probabilities"]
            probs, over, btts = [source["1x2"][k] for k in CLASSES], source["over_2_5"], source["btts"]
            alternatives = [pt["comparators_1x2"]["elo_davidson"], pt["comparators_1x2"]["dixon_coles"]]
            spread = spread_of(source["1x2"], alternatives)
            pool = {k: fsum((source["1x2"][k], *(m[k] for m in alternatives))) / 3 for k in CLASSES}
            tops = [max(CLASSES, key=m.get) for m in (source["1x2"], *alternatives)]
            consensus = {"1x2_milli": _normalised_percent(pool), "outcome": max(CLASSES, key=pool.get),
                         "agreement": max(tops.count(k) for k in CLASSES)}
        else:
            probs = [x / 1000 for x in g["1x2_milli"]]
            over, btts = g["over_2_5_milli"] / 1000, g["btts_milli"] / 1000
        home, away, residual = fit_rates(probs, over, btts)
        markets = market_probabilities(probs, over, btts, home, away)
        f = factors(days, spread, g["reasons"], expected)
        pick, value = confidence(probs, f)
        market, chance = safest(markets, f)
        games[g["id"]] = {"rates": [round(home, 4), round(away, 4)], "fit_rms": round(residual, 5),
                          "days": round(days, 2), "factors": {k: round(v, 3) for k, v in f.items()},
                          "confidence": {"outcome": pick, "p": round(value, 4), "tier": tier(value)},
                          "safest": {"market": market, "p": round(chance, 4), "model_p": round(markets[market], 4),
                                     "elite": chance >= ELITE},
                          "markets_milli": {k: _milli(v) for k, v in markets.items()},
                          **({"consensus": consensus} if consensus else {})}
        if days <= HORIZON:
            ranking.append((-chance, g["kickoff_source_utc"], g["id"]))
    doc = {"version": VERSION, "mode": "derived", "source_digest": edition["digest"],
           "portugal_digest": portugal["digest"], "issued_at": edition["issued_at"],
           "method": {"tiers": {name: limit for limit, name in TIERS}, "horizon_days": HORIZON,
                      "baselines": MARKETS, "spread_split": SPLIT, "elite": ELITE},
           "validation": validation,
           "ranking": [i for _, _, i in sorted(ranking)[:12]],
           "games": games}
    return {**doc, "digest": sha256(canonical(doc)).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition", type=Path, default=Path("data/previsoes-299.json"))
    parser.add_argument("--portugal", type=Path, default=Path("data/forecast-2026-27-j15.json"))
    parser.add_argument("--lab", type=Path, default=Path("data/lab-pt.json"))
    parser.add_argument("--output", type=Path, default=Path("data/inteligencia-299.json"))
    a = parser.parse_args()
    read = lambda p: json.loads(p.read_bytes())
    a.output.write_bytes(canonical(build(read(a.edition), read(a.portugal), read(a.lab))) + b"\n")


if __name__ == "__main__":
    main()
