"""Generate a prospective multi-league panel from local OpenLigaDB snapshots."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import argparse
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from .core import Match, CLASSES
from .lab import canonical
from .prospective import Fixture, predict

LEAGUES = {"bl1": ("Bundesliga", "Europe/Berlin"), "bl2": ("2. Bundesliga", "Europe/Berlin"),
           "bl3": ("3. Liga", "Europe/Berlin"), "pl": ("Premier League", "Europe/London")}
SEASONS = (2026,)


def parse(raw, league, season):
    zone = ZoneInfo(LEAGUES[league][1])
    seen = set()
    for r in raw:
        match_id = r["matchID"]
        if type(match_id) is not int or match_id <= 0 or match_id in seen:
            raise ValueError(f"{league}/{season}: missing/duplicate match ID")
        seen.add(match_id)
        identity = f"{league}/{match_id}"
        at = datetime.fromisoformat(r["matchDateTimeUTC"].replace("Z","+00:00"))
        if at.utcoffset() != timedelta(0):
            raise ValueError("UTC timestamp required")
        teams = [r["team1"], r["team2"]]
        ids = [str(x["teamId"]) for x in teams]
        labels = [x["teamName"] for x in teams]
        f = Fixture(identity,*ids,at)
        if r["matchIsFinished"] is True:
            ft = [x for x in r["matchResults"] if x.get("resultTypeKind") == "After90Minutes"]
            if len(ft) != 1:
                continue
            local = at.astimezone(zone)
            available = local.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(days=2)
            result = Match(identity,*ids,at,available,ft[0]["pointsTeam1"],ft[0]["pointsTeam2"])
        elif r["matchIsFinished"] is False:
            result = None
        else:
            raise ValueError("Invalid match completion flag")
        yield f, labels, result, r["matchIsFinished"]


def _normalised_percent(probability):
    values = [1000*probability[k] for k in CLASSES]
    floors = [int(x) for x in values]
    for i in sorted(range(3),key=lambda j:values[j]-floors[j],reverse=True)[:1000-sum(floors)]:
        floors[i]+=1
    return floors


def _unit(p):
    if not 0 <= p <= 1:
        raise ValueError("Invalid probability")
    return round(p*1000)


def generate(snapshot_dir, issue, limit, other):
    if limit < 1:
        raise ValueError("Positive target required")
    cutoff = datetime(2026,8,1,tzinfo=timezone.utc)
    sources, histories, counts, candidate = {}, {}, {}, []
    for league in LEAGUES:
        sources[league],histories[league]=[],[]
        for season in SEASONS:
            file = snapshot_dir / f"{season}-{league}.json"
            content = file.read_bytes()
            sources[league].append({"season":season,"sha256":sha256(content).hexdigest(),
                                    "url":f"https://api.openligadb.de/getmatchdata/{league}/{season}"})
            for f, labels, result, finished in parse(json.loads(content),league,season):
                if result and result.available_at < issue:
                    histories[league].append(result)
                if season == 2026 and f.kickoff > issue and not finished:
                    candidate.append((f.kickoff,league,f.id,f,labels))
    for f in other["games"]:
        at = datetime.fromisoformat(f["kickoff"])
        if at > issue:
            candidate.append((at,"pt.1",f["id"],f,[f["home"],f["away"]]))
    chosen = sorted(candidate)[:limit]
    if len(chosen)<limit:
        raise ValueError("Insufficient eligible fixtures for the requested edition")
    by_league, forecasts = defaultdict(list), {}
    for _, league, _, match, _ in chosen:
        if league in LEAGUES:
            by_league[league].append(match)
    for league,fixtures in by_league.items():
        d=predict(fixtures,histories[league],issue,cutoff,sources[league])
        forecasts.update({g["id"]:g for g in d["games"]})
        counts[league]={"training":d["training_matches"],"current":d["current_season_matches"],
                        "last_result_day":d["last_result_day"],"digest_before_rounding":d["digest"]}
    games=[]
    for at,league,id_,f,labels in chosen:
        r=f if league=="pt.1" else forecasts[id_]
        p=r["probabilities"]
        horizon=(at-issue).total_seconds()/86400
        # Long-range distributions are still published for audit, without endorsing a winner.
        long_range=horizon>21
        reasons=list(r["abstention_reasons"])
        if long_range:
            reasons.append("Horizonte superior a 21 dias")
        games.append({"id":f"{league}/{id_}" if league=="pt.1" else id_,"league":league,
                      "kickoff_source_utc":at.astimezone(timezone.utc).isoformat(),
                      "teams":labels,"1x2_milli":_normalised_percent(p["1x2"]),
                      "over_2_5_milli":_unit(p["over_2_5"]),"btts_milli":_unit(p["btts"]),
                      "selection":None if reasons else r["selection"],"reasons":reasons})
    assert len({g["id"] for g in games})==len(games)
    doc={"mode":"prospective","issued_at":issue.isoformat(),"requested":limit,
         "provider":"OpenLigaDB (ODbL 1.0); Jornada 15 de Portugal por fontes Liga Portugal e OpenFootball",
         "source_licence":"https://www.openligadb.de/en/license",
         "portugal_snapshot_digest":other["digest"],"leagues":counts,
         "sources":sources,"games":games}
    return {**doc,"digest":sha256(canonical(doc)).hexdigest()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshots",type=Path,required=True)
    p.add_argument("--portugal",type=Path,required=True)
    p.add_argument("--as-of",required=True)
    p.add_argument("--limit",type=int,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    issue=datetime.fromisoformat(a.as_of)
    if issue.utcoffset() != timedelta(0):
        p.error("UTC edition timestamp required")
    d=generate(a.snapshots,issue,a.limit,json.loads(a.portugal.read_bytes()))
    a.output.write_bytes(canonical(d)+b"\n")


if __name__=="__main__":
    main()
