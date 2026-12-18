"""Optional, offline check of penaltyblog models against the IANAL replay."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from math import fsum, isfinite, log
from pathlib import Path
import json

from intelligence.core import CLASSES, openfootball_day_records, replay
from intelligence.lab import RELEASE_SOURCE, REV

START = datetime(2026, 2, 1, tzinfo=timezone.utc)
VERSION = "1.13.2"


def window(matches, cutoff):
    return [g for g in matches if g.available_at < cutoff and g.cutoff < cutoff]


def measure(rows):
    if not rows:
        raise ValueError("No common fixtures")
    for p, outcome in rows:
        if len(p) != 3 or not all(isfinite(x) and 0 <= x <= 1 for x in p) or abs(fsum(p)-1) > 1e-8:
            raise ValueError("Invalid 1X2 distribution")
        if outcome not in CLASSES:
            raise ValueError("Unexpected outcome")
    data = [(p, CLASSES.index(outcome)) for p,outcome in rows]
    n = len(data)
    return {
        "games": n,
        "log_loss": fsum(-log(max(1e-15,p[i])) for p,i in data)/n,
        "brier": fsum((x-(i==j))**2 for p,i in data for j,x in enumerate(p))/n,
        "accuracy": sum(max(range(3),key=p.__getitem__)==i for p,i in data)/n,
    }


def run(paths):
    if version("penaltyblog") != VERSION:
        raise ValueError(f"Research requires penaltyblog=={VERSION}")
    from penaltyblog.models import BivariatePoissonGoalModel, PoissonGoalsModel
    rows, sources = [], []
    for (season, expected), path in zip(RELEASE_SOURCE, paths, strict=True):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"{season}: source SHA-256 mismatch")
        matches, _ = openfootball_day_records(json.loads(raw), competition="pt.1",
                                                season=season, timezone_local="Europe/Lisbon")
        rows.extend(matches)
        sources.append({"season":season,"sha256":expected,"license":"CC0-1.0",
                        "url":f"https://github.com/openfootball/football.json/blob/{REV}/{season}/pt.1.json"})
    scored = replay(rows,START)
    index = {x.id:x for x in rows}
    previous, models = None, {}
    results = {"ianal_independent":[],"penaltyblog_independent":[],"penaltyblog_bivariate":[]}
    training_sizes = []
    for r in scored:
        game = index[r["event_id"]]
        year, week, _ = game.cutoff.date().isocalendar()
        if (year,week) != previous:
            eligible = window(rows,game.cutoff)
            args = [[getattr(m,field) for m in eligible] for field in ("goals_home","goals_away","home","away")]
            models = {"penaltyblog_independent":PoissonGoalsModel(*args),
                      "penaltyblog_bivariate":BivariatePoissonGoalModel(*args)}
            for model in models.values():
                model.fit()
                if not model._res.success:
                    raise RuntimeError(f"Optimizer failed in {year}-W{week}")
            training_sizes.append(len(eligible))
            previous = (year,week)
        p = r["prediction"]["poisson_independente"]["1x2"]
        results["ianal_independent"].append(([p[c] for c in CLASSES],game.outcome))
        for name, model in models.items():
            forecast = model.predict(game.home,game.away,max_goals=16,normalize=True)
            results[name].append((forecast.home_draw_away,game.outcome))
    return {"mode":"offline-retrospective","penaltyblog_version":VERSION,
            "test_start":START.isoformat(),"training_policy":"First prediction of each ISO week: refit on results strictly available before that cutoff. IANAL replay updates at each cutoff.",
            "weeks":len(training_sizes),"training_matches_per_refit":training_sizes,
            "sources":sources,"scores":{k:measure(v) for k,v in results.items()},
            "production_promotion":False}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("season_2024",type=Path)
    parser.add_argument("season_2025",type=Path)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    output = json.dumps(run([args.season_2024,args.season_2025]),ensure_ascii=False,indent=2,sort_keys=True)+"\n"
    if args.output:
        args.output.write_text(output,encoding="utf-8")
    print(output,end="")


if __name__=="__main__":
    main()
