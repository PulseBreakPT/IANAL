"""Offline chronological benchmark; never used by the live forecasts."""
import argparse
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path

KEYS = ("casa", "empate", "fora")
MODELS = ("poisson_independente", "dixon_coles")
ARCHIVE_SHA = "ab652880844f9358ec2638f1160c7af46dbdd53adc330f223ec92b596cd30d2e"


def loss(p, y):
    return -math.log(max(1e-15, p[y]))


def report(raw):
    if hashlib.sha256(raw).hexdigest() != ARCHIVE_SHA:
        raise ValueError("Unexpected archive bytes; do not silently substitute research data")
    document = json.loads(raw)
    rows = []
    seen = set()
    for entry in document["archive"]:
        s, result = entry["snapshot"], entry["result"]["outcome"]
        event_id = s["event_id"]
        if event_id in seen:
            raise ValueError("Duplicate event")
        seen.add(event_id)
        cutoff, fit = [datetime.fromisoformat(s[k]) for k in ("cutoff", "fit_at")]
        if cutoff.utcoffset() is None or fit.utcoffset() is None or fit > cutoff:
            raise ValueError("Missing or leaking timestamp")
        predictions = [tuple(s["prediction"][name]["1x2"][k] for k in KEYS) for name in MODELS]
        for p in predictions:
            if not all(0 <= v <= 1 for v in p) or not math.isclose(math.fsum(p), 1.0, abs_tol=1e-9):
                raise ValueError("Invalid probabilities")
        rows.append((cutoff, event_id, KEYS.index(result), *predictions))
    rows.sort()
    days = sorted({row[0].date() for row in rows})
    if len(days) < 10:
        raise ValueError("Too few distinct match dates")
    boundary = days[len(days)//2]
    train = [r for r in rows if r[0].date() < boundary]
    test = [r for r in rows if r[0].date() >= boundary]

    def forecast(row, w):
        return tuple((1-w)*a+w*b for a,b in zip(row[3], row[4]))

    def evaluate(group,w):
        observations = [(r[2],forecast(r,w)) for r in group]
        n = len(group)
        return {"n":n, "log_loss":math.fsum(loss(p,y) for y,p in observations)/n,
                "brier":math.fsum(sum((v-(j==y))**2 for j,v in enumerate(p)) for y,p in observations)/n,
                "accuracy":sum(max(range(3),key=p.__getitem__)==y for y,p in observations)/n}

    weight = min((i/20 for i in range(21)), key=lambda w: evaluate(train,w)["log_loss"])
    return {"research_only":True, "archive_sha256":ARCHIVE_SHA, "split_at":boundary.isoformat(),
            "calibration_games":len(train), "dixon_coles_weight":weight,
            "holdout":{"poisson":evaluate(test,0), "dixon_coles":evaluate(test,1), "blend":evaluate(test,weight)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("data/lab-pt.json"))
    print(json.dumps(report(parser.parse_args().archive.read_bytes()), indent=2, allow_nan=False))
