"""Offline research simulator for complete OpenLigaDB league snapshots."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from math import exp
from pathlib import Path
from random import Random

COMPETITIONS = {"bl1": ("Bundesliga", 18), "pl": ("Premier League", 20)}
LICENCE = "https://www.openligadb.de/en/license"
VERSION = "league-finish-research-1"


def instant(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() != timedelta(0):
        raise ValueError("UTC timestamps required")
    return t


def poisson(rng, rate):
    threshold, product, n = exp(-rate), rng.random(), 0
    while product > threshold:
        n += 1
        product *= rng.random()
    return n


def add(table, home, away, h, a):
    table[home][0] += 3 if h > a else int(h == a)
    table[away][0] += 3 if a > h else int(h == a)
    table[home][1] += h - a
    table[away][1] += a - h
    table[home][2] += h
    table[away][2] += a


def simulate(raw, code, season, snapshot_at, as_of, trials=10000, seed=13):
    """Only a point-in-time snapshot may be used, not a retroactive results dump."""
    league, size = COMPETITIONS[code]
    if type(season) is not int or not 2000 <= season <= 2100:
        raise ValueError("invalid season")
    cut, captured = instant(as_of), instant(snapshot_at)
    if not 0 <= (cut - captured).total_seconds() <= 86400:
        raise ValueError("snapshot must have been collected within 24h before cutoff")
    if type(trials) is not int or not 1 <= trials <= 50000:
        raise ValueError("trials must be between 1 and 50000")
    data = json.loads(raw)
    if not isinstance(data, list) or len(data) != size * (size - 1):
        raise ValueError("incomplete double round-robin fixture list")
    teams, pairs, ids, completed, remaining = {}, set(), set(), [], []
    for row in data:
        mid = row["matchID"]
        h, a = (row[k]["teamId"] for k in ("team1", "team2"))
        if any(type(n) is not int or n <= 0 for n in (mid, h, a)):
            raise ValueError("invalid ID")
        finished, start = row["matchIsFinished"], instant(row["matchDateTimeUTC"])
        if start.year not in (season, season + 1):
            raise ValueError("wrong fixture season")
        if type(finished) is not bool or h == a or mid in ids or (h,a) in pairs:
            raise ValueError("invalid or duplicate fixture")
        pairs.add((h,a))
        ids.add(mid)
        for tid, team in ((h,row["team1"]),(a,row["team2"])):
            name = team["teamName"].strip()
            if not name or teams.setdefault(tid,name) != name:
                raise ValueError("inconsistent team identity")
        if finished:
            if start + timedelta(hours=2) > captured:
                raise ValueError("result too close to or later than snapshot")
            scores = [r for r in row["matchResults"] if r.get("resultTypeKind") == "After90Minutes"]
            if len(scores) != 1:
                raise ValueError("expected exactly one regulation-time score")
            x, y = scores[0]["pointsTeam1"], scores[0]["pointsTeam2"]
            if any(type(n) is not int or not 0 <= n <= 30 for n in (x,y)):
                raise ValueError("invalid regulation-time score")
            completed.append((h,a,x,y))
        else:
            if start <= cut:
                raise ValueError("unresolved past fixture; verify postponement or source freshness")
            remaining.append((mid,h,a))
    if len(teams) != size or pairs != {(h,a) for h in teams for a in teams if h != a}:
        raise ValueError("missing team pairing")
    if len(set(teams.values())) != size:
        raise ValueError("ambiguous team names")
    form = defaultdict(lambda: [0,0,0])
    base = {t:[0,0,0] for t in teams}
    home_total = away_total = 0
    for h,a,x,y in completed:
        add(base,h,a,x,y)
        for key, gf, ga in (((h,0),x,y),((a,1),y,x)):
            form[key][0] += 1
            form[key][1] += gf
            form[key][2] += ga
        home_total += x
        away_total += y
    if remaining and any(form[t,venue][0] < 2 for t in teams for venue in (0,1)):
        raise ValueError("each team requires two completed home and two away fixtures")
    league_h = home_total/len(completed)
    league_a = away_total/len(completed)
    def rate(team, venue, index, mean):
        n = form[team,venue][0]
        return (form[team,venue][index] + 5*mean)/(n+5)
    fixtures = []
    for _,h,a in sorted(remaining):
        lh = (rate(h,0,1,league_h) + rate(a,1,2,league_h))/2
        la = (rate(a,1,1,league_a) + rate(h,0,2,league_a))/2
        fixtures.append((h,a,lh,la))
    rng = Random(seed)
    ranks = {t:Counter() for t in teams}
    for _ in range(trials):
        table = {t:v.copy() for t,v in base.items()}
        for h,a,lh,la in fixtures:
            add(table,h,a,poisson(rng,lh),poisson(rng,la))
        order = sorted(sorted(teams),key=lambda t:(*table[t],rng.random()),reverse=True)
        for position,t in enumerate(order,1):
            ranks[t][position] += 1
    return {"mode":"research_only", "model":VERSION, "competition":league,
            "snapshot_utc":snapshot_at, "as_of_utc":as_of, "season":season,
            "source":f"https://api.openligadb.de/getmatchdata/{code}/{season}",
            "source_sha256":sha256(raw).hexdigest(), "licence":LICENCE,
            "completed":len(completed), "remaining":len(remaining), "trials":trials, "seed":seed,
            "assumptions":["Independent Poisson goals; current season home/away GF and GA, shrunk toward league means with five pseudo-matches.",
                           "Rank by points, goal difference, goals scored, then seeded uniform random draw. No head-to-head rules, special playoffs or point deductions.",
                           "Trial frequencies are model-conditional, not guarantees, and measure only simulated uncertainty."],
            "teams":[{"team":teams[t],"points":base[t][0],
                      "position_counts":[ranks[t][p] for p in range(1,size+1)]} for t in sorted(teams)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot",type=Path)
    parser.add_argument("code",choices=COMPETITIONS)
    parser.add_argument("season",type=int)
    parser.add_argument("--snapshot-at",required=True)
    parser.add_argument("--as-of",required=True)
    parser.add_argument("--trials",type=int,default=10000)
    parser.add_argument("--seed",type=int,default=13)
    args = parser.parse_args()
    print(json.dumps(simulate(args.snapshot.read_bytes(),args.code,args.season,args.snapshot_at,
                              args.as_of,args.trials,args.seed),ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
