"""Build an auditable retrospective lab artifact without network access."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import fsum, log
from pathlib import Path
from random import Random

from . import core
from .dixon_coles import DixonColes

VERSION = "ianal-lab-2.0"
RELEASE_SOURCE = [
    ("2024-25", "204a047e80abae556e9aed6afede82335d93866a49b479f585313ae5e7a9ecff"),
    ("2025-26", "c35c7b249ce7f3eb21c543d89ca32a3654cb218ed79c22ce6a9765fead5334da"),
]
REV = "254520874b77d916d77ce64888e7889963b4efc6"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def archive_digest(previous, snapshot):
    return sha256(previous.encode("ascii") + b"\n" + canonical(snapshot)).hexdigest()


def verify_archive(rows, expected_root):
    last = "0" * 64
    for row in rows:
        digest = archive_digest(last, row["snapshot"])
        if digest != row["digest"]:
            return False
        last = digest
    return last == expected_root


def compare(rows):
    grouped = defaultdict(list)
    for row in rows:
        event = row["snapshot"]
        result = row["result"]["outcome"]
        p = event["prediction"]
        delta = -log(p["dixon_coles"]["1x2"][result]) + log(p["poisson_independente"]["1x2"][result])
        grouped[tuple(event["week"])].append(delta)
    blocks = [grouped[k] for k in sorted(grouped)]
    if len(blocks) < 8:
        return None
    prng = Random(2601)
    draws = []
    for _ in range(1000):
        sampled = prng.choices(blocks, k=len(blocks))
        draws.append(fsum(fsum(b) for b in sampled) / sum(map(len, sampled)))
    draws.sort()
    return {"reference": "poisson_independente", "candidate": "dixon_coles", "metric": "log_loss_1x2",
            "delta": fsum(fsum(b) for b in blocks) / len(rows), "interval_95": [draws[25], draws[974]],
            "blocks": len(blocks), "samples": len(draws), "seed": 2601}


def reliability(rows):
    summary = {}
    for model in rows[0]["snapshot"]["prediction"]:
        markets = {"1x2/" + k: (lambda p, r, k=k: (p["1x2"][k], r["outcome"] == k))
                   for k in core.CLASSES}
        for market in ("over_2_5", "btts"):
            if market in rows[0]["snapshot"]["prediction"][model]:
                markets[market] = lambda p, r, market=market: (p[market], r[market])
        target = {}
        for market, pair in markets.items():
            bins = [[] for _ in range(5)]
            for row in rows:
                p, y = pair(row["snapshot"]["prediction"][model], row["result"])
                bins[min(4, int(5*p))].append((p, y))
            target[market] = [{"lo": i/5, "hi": (i+1)/5, "n": len(b),
                               "mean_forecast": fsum(p for p, _ in b)/len(b) if b else None,
                               "observed_rate": sum(y for _, y in b)/len(b) if b else None}
                              for i, b in enumerate(bins)]
        summary[model] = target
    return summary


def build(matches, start, provenance):
    if start.utcoffset() is None:
        raise ValueError("Timezone-aware cutoff required")
    matches = sorted(matches, key=lambda x: (x.cutoff, x.id))
    baseline = core.replay(matches, start)
    if not baseline:
        raise ValueError("Empty evaluation period")
    lookup = {m.id: m for m in matches}
    last, week, archive = "0" * 64, None, []
    for row in baseline:
        m = lookup[row["event_id"]]
        date = m.cutoff.date().isocalendar()
        bucket = [date.year, date.week]
        if week != bucket:
            week = bucket
            history = [h for h in matches if h.available_at < m.cutoff]
            fit_at = m.cutoff.isoformat()
            model = DixonColes().fit(history, m.cutoff)
        dc = model.predict(m.home, m.away)
        row["prediction"]["dixon_coles"] = dc
        snapshot = {k: row[k] for k in ("event_id", "cutoff", "training_matches", "prediction")}
        snapshot.update(home=m.home, away=m.away, week=week, fit_at=fit_at, model_version=VERSION,
                        dixon_coles_training_matches=model.training_matches,
                        low_history=min(model.counts[m.home], model.counts[m.away]) < 5)
        last = archive_digest(last, snapshot)
        archive.append({"snapshot": snapshot, "digest": last,
                        "result": {k: row[k] for k in ("outcome", "over_2_5", "btts")},
                        "final_score": [m.goals_home, m.goals_away]})
    return {"version": VERSION, "mode": "retrospective", "start": start.isoformat(),
            "policy": "Data local aproximada; resultados tratados como disponíveis à meia-noite local dois dias depois. Refit na primeira previsão da semana ISO.",
            "provenance": provenance, "root_digest": last, "metrics": core.metrics(baseline),
            "reliability": reliability(archive), "comparison": compare(archive), "archive": archive}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--season-2024", type=Path, required=True)
    parser.add_argument("--season-2025", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    matches, provenance = [], []
    for (season, expected), path in zip(RELEASE_SOURCE, (args.season_2024, args.season_2025)):
        payload = path.read_bytes()
        if sha256(payload).hexdigest() != expected:
            parser.error(f"Digest mismatch: {season}")
        rows, skipped = core.openfootball_day_records(json.loads(payload), competition="pt.1",
                                                       season=season, timezone_local="Europe/Lisbon")
        matches.extend(rows)
        provenance.append({"season": season, "sha256": expected, "complete": len(rows),
                           "excluded_without_score": skipped, "license": "CC0-1.0",
                           "url": f"https://github.com/openfootball/football.json/blob/{REV}/{season}/pt.1.json"})
    report = build(matches, datetime(2026, 2, 1, tzinfo=timezone.utc), provenance)
    args.output.write_bytes(canonical(report) + b"\n")


if __name__ == "__main__":
    main()
