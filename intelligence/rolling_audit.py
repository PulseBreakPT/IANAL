"""Allowlist-only export of saved prospective forecast snapshots."""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path
import re

LIMIT = 1500
IDENTITY = re.compile(r"[a-z0-9.]+/(?:ol/[1-9][0-9]*|[0-9]{4}/of/[0-9a-f]{20})")
MODEL = re.compile(r"[a-zA-Z0-9._/-]{1,100}")


def stamp(raw):
    value = datetime.fromisoformat(raw)
    if value.utcoffset() != timedelta(0):
        raise ValueError("Audit timestamps must be UTC-aware")
    return value


def label(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 150 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("Invalid public fixture label")
    return value


def snapshot(s, generated):
    issued, kickoff = stamp(s["issued_at"]), stamp(s["kickoff"])
    if issued >= kickoff or issued > generated:
        raise ValueError("Non-prospective ledger record")
    p = s["probabilities"]["1x2"]
    if not isinstance(p, list) or len(p) != 3 or any(type(v) is not int or not 0 <= v <= 1000 for v in p) or sum(p) != 1000:
        raise ValueError("Invalid ledger probabilities")
    model = s.get("model")
    if model is not None and (not isinstance(model, str) or not MODEL.fullmatch(model)):
        raise ValueError("Invalid model provenance")
    return {"issued_at": s["issued_at"], "kickoff": s["kickoff"],
            "probabilities": {"1x2": list(p)}, "model": model}


def export(ledger, prior=None):
    if ledger.get("version") != 1:
        raise ValueError("Unknown ledger format")
    generated = stamp(ledger["generated_at"])
    prior_entries = (prior or {}).get("entries", {})
    rows, excluded = [], 0
    for identity, entry in ledger["entries"].items():
        if not (entry.get("first") and entry.get("latest")):
            continue
        if not IDENTITY.fullmatch(identity):
            raise ValueError("Unknown fixture provenance")
        first, latest = (snapshot(entry[name], generated) for name in ("first", "latest"))
        first_issued, latest_issued = stamp(first["issued_at"]), stamp(latest["issued_at"])
        if first_issued > latest_issued:
            raise ValueError("Reversed ledger history")
        previous = prior_entries.get(identity, {})
        if previous.get("first") and previous["first"] != entry["first"]:
            raise ValueError("Original forecast was rewritten")
        previous_kickoff = previous.get("earliest_observed_kickoff")
        if previous_kickoff and latest_issued >= stamp(previous_kickoff) and previous.get("latest") != entry["latest"]:
            raise ValueError("Forecast was changed after the preceding kickoff lock")
        earliest = entry.get("earliest_observed_kickoff")
        # A retrospective schedule correction is not proof of post-start writing.
        # Exclude it rather than claim prospective comparability.
        if earliest and latest_issued >= stamp(earliest):
            excluded += 1
            continue
        observed = entry.get("observed_kickoff")
        # Legacy ledgers may have no competition on already retired records.
        if not observed or not entry.get("competition"):
            excluded += 1
            continue
        at = stamp(observed)
        home, away = map(label, entry["teams"])
        if home.casefold() == away.casefold():
            raise ValueError("Invalid fixture identity")
        result = entry.get("result")
        if result is not None:
            if not isinstance(result, list) or len(result) != 2 or any(type(g) is not int or not 0 <= g <= 50 for g in result):
                raise ValueError("Invalid football score")
            if at > generated or at != stamp(latest["kickoff"]):
                result = None
        rows.append({"id": identity, "competition": label(entry["competition"]),
                     "home": home, "away": away, "kickoff": observed,
                     "first": first, "latest": latest, "result": result,
                     "source": "OpenLigaDB" if "/ol/" in identity else "OpenFootball"})
    rows.sort(key=lambda row: (stamp(row["kickoff"]), row["id"]), reverse=True)
    return {"version": 1, "generated_at": ledger["generated_at"],
            "games": rows[:LIMIT], "truncated": max(0, len(rows) - LIMIT), "excluded": excluded}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--previous-ledger", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    doc = export(json.loads(args.ledger.read_bytes()), json.loads(args.previous_ledger.read_bytes()))
    args.output.write_text(json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n",
                           encoding="utf-8")
