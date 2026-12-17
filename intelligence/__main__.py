"""Local replay CLI. No fetch, keys or provider integrations."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
from .core import MODEL_VERSION, metrics, openfootball_day_records, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Local openfootball JSON")
    parser.add_argument("--competition", required=True)
    parser.add_argument("--season", required=True)
    parser.add_argument("--timezone", default="Europe/Lisbon")
    parser.add_argument("--test-start", type=datetime.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    raw = a.input.read_bytes()
    matches, skipped = openfootball_day_records(json.loads(raw), competition=a.competition,
                                                season=a.season, timezone_local=a.timezone)
    rows = replay(matches, a.test_start)
    result = {"mode": "day_proxy_research_only", "model_version": MODEL_VERSION,
              "competition": a.competition, "season": a.season, "timezone": a.timezone,
              "source_sha256": hashlib.sha256(raw).hexdigest(),
              "availability_policy": "local match date midnight plus 2 calendar days; not first-seen evidence",
              "test_start": a.test_start.isoformat(), "skipped_without_final_score": skipped,
              "metrics": metrics(rows), "test_predictions": rows}
    tmp = a.output.with_suffix(a.output.suffix + ".tmp")
    tmp.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(a.output)


if __name__ == "__main__":
    main()
