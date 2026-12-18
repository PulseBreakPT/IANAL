"""Read local historical event packs. Not imported by the forecast publisher."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from math import isfinite
from pathlib import Path

PACKS = {
    "wyscout": ("https://doi.org/10.6084/m9.figshare.c.4415000.v5", "CC BY 4.0", "Pappalardo et al.; Wyscout"),
    "skillcorner": ("https://github.com/SkillCorner/opendata/tree/4340d274572876239c154c90bc507a9b3250a656",
                    "MIT", "SkillCorner Open Data"),
}


def _coordinate(n):
    if type(n) not in (int, float) or not isfinite(n) or not 0 <= n <= 100:
        raise ValueError("Invalid Wyscout percentage coordinate")
    return min(int(n // 25), 3)


def _wyscout(raw):
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected the extracted Wyscout events JSON list")
    ids, matches, events = set(), set(), Counter()
    grid = [[0] * 4 for _ in range(4)]
    shots = 0
    for row in rows:
        mid, identity, typ = (row.get(k) for k in ("matchId", "id", "eventId"))
        if any(type(n) is not int or n <= 0 for n in (mid, identity, typ)) or (mid, identity) in ids:
            raise ValueError("Invalid or duplicate Wyscout identity")
        ids.add((mid, identity))
        matches.add(mid)
        events[str(typ)] += 1
        if typ == 10:
            positions = row.get("positions")
            if not isinstance(positions, list) or not positions or not isinstance(positions[0], dict):
                raise ValueError("Shot missing its starting point")
            x, y = (_coordinate(positions[0].get(k)) for k in ("x", "y"))
            grid[y][x] += 1
            shots += 1
    return {"matches": len(matches), "events": len(rows), "event_family_counts": dict(events),
            "shot_family_10": shots, "shot_origin_grid_yx_4x4": grid,
            "notes": "Family 10 only; not xG, chance quality, or a full accounting of set-piece attempts."}


def _skillcorner(raw):
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    required = {"index", "match_id", "period", "duration", "team_in_possession_id", "team_in_possession_phase_type"}
    if not required <= set(rows.fieldnames or ()):
        raise ValueError("Expected SkillCorner phases_of_play CSV")
    ids, matches = set(), set()
    phases, seconds = Counter(), Counter()
    for row in rows:
        if None in row:
            raise ValueError("Unexpected CSV columns")
        idx, match_id, period, team_id = (int(row[k]) for k in ("index", "match_id", "period", "team_in_possession_id"))
        name = row["team_in_possession_phase_type"].strip()
        length = float(row["duration"])
        if idx < 0 or min(match_id, period, team_id) <= 0 or not name or not isfinite(length) or length < 0:
            raise ValueError("Invalid SkillCorner phase")
        if (match_id, idx) in ids:
            raise ValueError("Repeated SkillCorner phase")
        ids.add((match_id, idx))
        matches.add(match_id)
        phases[name] += 1
        seconds[name] += length
    if not ids:
        raise ValueError("Empty SkillCorner phases file")
    return {"matches": len(matches), "phases": len(ids), "phase_type_counts": dict(phases),
            "phase_seconds_by_type": {k: round(v, 3) for k, v in seconds.items()},
            "notes": "Phase rows and summed phase durations, not an estimate of exclusive possession time."}


def audit(pack: str, raw: bytes):
    if pack not in PACKS or not isinstance(raw, bytes) or len(raw) > 160_000_000:
        raise ValueError("Unsupported pack or file larger than 160 MB")
    url, licence, attribution = PACKS[pack]
    summary = {"wyscout": _wyscout, "skillcorner": _skillcorner}[pack](raw)
    return {"mode": "offline-historical", "pack": pack, "source": url, "license": licence,
            "attribution": attribution, "input_sha256": sha256(raw).hexdigest(), **summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", choices=PACKS)
    parser.add_argument("file", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with args.file.open("rb") as source:
        report = audit(args.pack, source.read(160_000_001))
    output = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
