"""Import licensed, normalized CSV snapshots; no scraping, network or cache mutation."""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
import hashlib
import hmac
from io import StringIO
import json
from pathlib import Path
import re
from urllib.parse import urlparse

from .core import Match
from .prospective import Fixture, predict

FIELDS = ("event_id", "home_id", "away_id", "kickoff_utc", "observed_utc",
          "status", "home_goals_90", "away_goals_90")
SIZE = 8_000_000


def utc(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None or dt.utcoffset().total_seconds() != 0:
        raise ValueError("An explicit UTC offset is required")
    return dt


def source_policy(provider, url, licence, revision):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port or parsed.query or parsed.fragment:
        raise ValueError("Invalid source URL")
    if provider == "openfootball":
        return (licence == "CC0-1.0" and parsed.netloc == "raw.githubusercontent.com"
                and re.fullmatch(r"[a-f0-9]{40}", revision)
                and re.fullmatch(r"/openfootball/football\.json/"+revision+r"/[\w-]+/[\w.]+\.json", parsed.path))
    if provider == "openligadb":
        return (licence == "ODbL-1.0" and parsed.netloc == "api.openligadb.de"
                and re.fullmatch(r"[a-f0-9]{64}", revision)
                and re.fullmatch(r"/getmatchdata/[a-zA-Z0-9_-]+/[0-9]{4}", parsed.path))
    return False


@dataclass(frozen=True)
class Snapshot:
    manifest: dict
    history: tuple
    fixtures: tuple


def load_snapshot(content, manifest, as_of):
    """Check a local manifest and CSV against the offline prediction cut."""
    if len(content)>SIZE or not content:
        raise ValueError("Missing or oversized snapshot")
    required = ("provider", "source_url", "licence", "source_revision", "competition",
                "season", "captured_at", "csv_sha256")
    if any(not isinstance(manifest.get(k), str) or not manifest[k] for k in required):
        raise ValueError("Missing manifest field")
    if not source_policy(*(manifest[k] for k in ("provider","source_url","licence","source_revision"))):
        raise ValueError("Unapproved source policy")
    digest = hashlib.sha256(content).hexdigest()
    if not hmac.compare_digest(digest, manifest["csv_sha256"]):
        raise ValueError("Snapshot checksum mismatch")
    captured = utc(manifest["captured_at"])
    if as_of.utcoffset() is None or captured > as_of:
        raise ValueError("Snapshot unavailable at prediction cut")
    for field in ("competition", "season"):
        if not re.fullmatch(r"[a-zA-Z0-9._-]{1,32}",manifest[field]):
            raise ValueError("Invalid competition or season")
    rd = csv.DictReader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
    if tuple(rd.fieldnames or ()) != FIELDS:
        raise ValueError("Unexpected CSV schema")
    history, fixtures, seen = [], [], set()
    for row in rd:
        if None in row or None in row.values():
            raise ValueError("Malformed CSV row")
        event, home, away = (row[k] for k in ("event_id","home_id","away_id"))
        if any(not re.fullmatch(r"[a-zA-Z0-9._-]{1,80}", field) for field in (event,home,away)) or home == away or event in seen:
            raise ValueError("Invalid or duplicate fixture identity")
        seen.add(event)
        event = "/".join((manifest["provider"],manifest["competition"],manifest["season"],event))
        kick, observed = utc(row["kickoff_utc"]), utc(row["observed_utc"])
        if observed > captured or observed >= as_of:
            raise ValueError("Observation unavailable before prediction cut")
        score = (row["home_goals_90"],row["away_goals_90"])
        if row["status"] == "played":
            if not all(re.fullmatch(r"0|[1-9][0-9]?",s) for s in score):
                raise ValueError("A played fixture needs two 90-minute scores")
            history.append(Match(event,home,away,kick,observed,int(score[0]),int(score[1])))
        elif row["status"] == "scheduled":
            if any(score) or observed >= kick or kick <= as_of:
                raise ValueError("Scheduled fixture must be scoreless, observed before kickoff and still future")
            fixtures.append(Fixture(event,home,away,kick))
        else:
            raise ValueError("Unsupported fixture status")
    if not seen:
        raise ValueError("Empty fixture set")
    return Snapshot({key: manifest[key] for key in required},tuple(history),tuple(fixtures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--as-of", type=utc, required=True)
    parser.add_argument("--season-start", type=utc, required=True)
    args = parser.parse_args()
    with args.csv.open("rb") as f:
        content = f.read(SIZE+1)
    snapshot = load_snapshot(content,json.loads(args.manifest.read_text()),args.as_of)
    print(json.dumps(predict(snapshot.fixtures,snapshot.history,args.as_of,args.season_start,
                             snapshot.manifest), ensure_ascii=False))
if __name__ == "__main__":
    main()
