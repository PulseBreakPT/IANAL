"""Optional, offline analytics for authorized Roboflow Sports track exports."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import hypot, isfinite
from pathlib import Path
import json

LIMIT = 16_000_000
PLAYERS = {1, 2}  # goalkeeper and player in the upstream soccer example


def frame_rows(detections, pitch_points_m, *, time_s):
    """Adapt Supervision Detections plus already transformed points in metres."""
    ids, classes = detections.tracker_id, detections.class_id
    if ids is None or classes is None or not len(ids) == len(classes) == len(pitch_points_m):
        raise ValueError("Aligned tracker IDs, classes and pitch points required")
    return [
        {"time_s": float(time_s), "track": int(track), "x_m": float(x), "y_m": float(y)}
        for track, class_id, (x, y) in zip(ids, classes, pitch_points_m)
        if int(class_id) in PLAYERS and int(track) >= 0
    ]


def _number(value):
    return type(value) in (int, float) and isfinite(value)


def summarize(payload, *, rights_confirmed=False, max_gap_s=0.5):
    """Aggregate observed movement and binned positions; never infer possession."""
    if rights_confirmed is not True:
        raise ValueError("Local footage and derived tracking rights must be confirmed")
    if not _number(max_gap_s) or max_gap_s <= 0:
        raise ValueError("Invalid maximum time gap")
    if not isinstance(payload, dict) or payload.get("schema") != "ianal-pitch-tracks-v1":
        raise ValueError("Invalid track export schema")
    origin = payload.get("origin")
    if origin not in ("synthetic", "authorized-local-footage"):
        raise ValueError("Declare synthetic or authorized local footage")
    length, width = payload.get("pitch_length_m"), payload.get("pitch_width_m")
    if not all(_number(v) and v > 0 for v in (length, width)):
        raise ValueError("Positive pitch dimensions in metres required")
    rows = payload.get("samples")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 250_000:
        raise ValueError("Invalid sample count")
    tracks = defaultdict(list)
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid sample")
        track, time, x, y = (row.get(k) for k in ("track", "time_s", "x_m", "y_m"))
        if (type(track) is not int or track < 0 or not all(_number(v) for v in (time, x, y))
                or time < 0 or not 0 <= x <= length or not 0 <= y <= width):
            raise ValueError("Invalid track ID, timestamp or pitch coordinate")
        tracks[track].append((time, x, y))
    output = []
    for track, points in sorted(tracks.items()):
        points.sort()
        distance = elapsed = 0.0
        skipped = 0
        for (t1, x1, y1), (t2, x2, y2) in zip(points, points[1:]):
            dt = t2 - t1
            if dt == 0:
                raise ValueError("Duplicate track timestamp")
            if dt > max_gap_s:
                skipped += 1
                continue
            distance += hypot(x2 - x1, y2 - y1)
            elapsed += dt
        bins = Counter((min(5, int(x / length * 6)), min(3, int(y / width * 4)))
                       for _, x, y in points)
        output.append({
            "track": track, "observed_samples": len(points), "gap_segments_skipped": skipped,
            "observed_distance_m": round(distance, 3), "observed_duration_s": round(elapsed, 3),
            "observed_mean_speed_m_s": round(distance / elapsed, 3) if elapsed else None,
            "sample_bins": [
                {"column": col, "row": row, "samples": n} for (col, row), n in sorted(bins.items())
            ],
        })
    return {
        "schema": "ianal-pitch-summary-v1", "origin": origin, "tracks": output,
        "max_gap_s": max_gap_s, "grid": {"columns": 6, "rows": 4},
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="Local report; must not already exist")
    parser.add_argument("--confirm-local-rights", required=True, action="store_true")
    args = parser.parse_args()
    try:
        if not args.input.is_file():
            raise ValueError("Provide a regular local JSON file")
        with args.input.open("rb") as stream:
            raw = stream.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Input exceeds the size limit")
        report = summarize(json.loads(raw), rights_confirmed=args.confirm_local_rights)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
