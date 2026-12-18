"""Offline comparison of an IANAL forecast and one licensed local 1X2 snapshot."""
import argparse
from datetime import datetime
import hashlib
from hmac import compare_digest
import json
from math import fsum, isfinite
from pathlib import Path
from urllib.parse import urlparse

from .core import CLASSES, proportional_devig
from .lab import canonical

MAX_BYTES = 8_000_000


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError("An explicit timezone is required")
    return dt


def model_row(record, event_id):
    """Use only the original, digest-bound prospective forecast schema."""
    if record.get("mode") != "prospective":
        raise ValueError("A prospective forecast is required")
    payload = {key:value for key,value in record.items() if key != "digest"}
    digest = hashlib.sha256(canonical(payload)).hexdigest()
    if not isinstance(record.get("digest"), str) or not compare_digest(digest, record["digest"]):
        raise ValueError("Forecast digest mismatch")
    rows = [g for g in record["games"] if g.get("id") == event_id]
    if len(rows) != 1:
        raise ValueError("Forecast fixture absent or duplicated")
    return rows[0], digest


def compare_market(record, snapshot, *, rights_confirmed=False):
    """Accept an exact same-fixture snapshot known no later than forecast issuance."""
    if rights_confirmed is not True:
        raise ValueError("Confirm permission to use this local market snapshot")
    required = ("event_id","home","away","kickoff","observed_at","captured_at",
                "provider","market_id","source_url","rights_reference")
    if any(not isinstance(snapshot.get(key), str) or not snapshot[key].strip() for key in required):
        raise ValueError("Missing identity, timestamp or provenance")
    source = urlparse(snapshot["source_url"])
    if source.scheme != "https" or not source.hostname or source.username or source.password:
        raise ValueError("An HTTPS provenance reference is required")
    if snapshot.get("market") != "1x2-90m" or snapshot.get("format") != "decimal":
        raise ValueError("Requires a complete decimal 1X2 market at 90 minutes")
    game,digest = model_row(record,snapshot["event_id"])
    kickoff, issued = instant(game["kickoff"]),instant(record["issued_at"])
    market_kickoff = instant(snapshot["kickoff"])
    if (game["home"],game["away"],kickoff) != (snapshot["home"],snapshot["away"],market_kickoff):
        raise ValueError("Fixture or kickoff mismatch")
    observed,captured = instant(snapshot["observed_at"]),instant(snapshot["captured_at"])
    if not observed <= captured <= issued < kickoff:
        raise ValueError("Snapshot unavailable at forecast issuance or after kickoff")
    odds = snapshot.get("odds")
    p = game.get("probabilities",{}).get("1x2")
    if not isinstance(odds,dict) or set(odds)!=set(CLASSES):
        raise ValueError("Missing or unexpected decimal market outcomes")
    if not isinstance(p,dict) or set(p)!=set(CLASSES) or any(
            type(x) not in (int,float) or not isfinite(x) or not 0<=x<=1 for x in p.values()
    ) or abs(fsum(p.values())-1)>1e-10:
        raise ValueError("Invalid model probability distribution")
    try:
        market = proportional_devig([odds[k] for k in CLASSES])
    except OverflowError as error:
        raise ValueError("Invalid decimal odds") from error
    reference = dict(zip(CLASSES,market["probabilities"]))
    return {"event_id":game["id"], "forecast_digest":digest,
            "model_issued_at":record["issued_at"],
            "market_snapshot_sha256":hashlib.sha256(canonical(snapshot)).hexdigest(),
            "observed_at":snapshot["observed_at"], "captured_at":snapshot["captured_at"],
            "provider":snapshot["provider"], "market_id":snapshot["market_id"],
            "source_url":snapshot["source_url"], "rights_reference":snapshot["rights_reference"],
            "method":"proportional_devig", "model_1x2":p,
            "market_reference_1x2":reference, "market_overround":market["overround"],
            "model_minus_market_percentage_points":{k:100*(p[k]-reference[k]) for k in CLASSES},
            "offline_only":True}


def read_local(path):
    with path.open("rb") as f:
        content = f.read(MAX_BYTES+1)
    if len(content)>MAX_BYTES:
        raise ValueError("Oversized local input")
    return json.loads(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forecast",type=Path,required=True)
    parser.add_argument("--market",type=Path,required=True)
    parser.add_argument("--rights-confirmed",action="store_true")
    args = parser.parse_args()
    print(json.dumps(compare_market(read_local(args.forecast),read_local(args.market),
                                    rights_confirmed=args.rights_confirmed),ensure_ascii=False))


if __name__ == "__main__":
    main()
