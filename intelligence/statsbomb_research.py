"""Private, explicitly authorised one-match StatsBomb → SPADL research CLI."""
import argparse
from collections import Counter
import json
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

PIN = "1.5.3"
TERMS = "https://github.com/hudl/open-data/blob/master/LICENSE.pdf"
MAX_EVENT_BYTES = 64 * 1024 * 1024


def summarise(root, game_id, home_team_id, *, authorised=False):
    """Use only the supplied local event file; return aggregate counts, no raw rows."""
    if authorised is not True:
        raise PermissionError("Authorised private noncommercial research must be explicit")
    if any(type(x) is not int or x <= 0 for x in (game_id, home_team_id)):
        raise ValueError("Positive game and home team IDs required")
    root = Path(root).resolve(strict=True)
    file = root / "events" / f"{game_id}.json"
    if file.resolve(strict=True) != file or not file.is_file():
        raise ValueError("Expected a regular local event file; symlinks are not supported")
    with file.open("rb") as f:
        raw = f.read(MAX_EVENT_BYTES + 1)
    if len(raw) > MAX_EVENT_BYTES:
        raise ValueError("Event file too large")
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows or any(not isinstance(r, dict) for r in rows):
        raise ValueError("Expected a non-empty local StatsBomb event array")
    ids = [row.get("id") for row in rows]
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Missing or repeated event ID")
    teams = {r["team"]["id"] for r in rows if isinstance(r.get("team"), dict)
             and type(r["team"].get("id")) is int}
    if home_team_id not in teams or len(teams) != 2:
        raise ValueError("Expected two teams, including the verified home team")
    if version("socceraction") != PIN:
        raise RuntimeError(f"Install the optional socceraction {PIN} environment")
    from socceraction.data.statsbomb import StatsBombLoader
    from socceraction.spadl import config
    from socceraction.spadl.statsbomb import convert_to_actions
    events = StatsBombLoader(getter="local", root=str(root)).events(game_id, load_360=False)
    actions = convert_to_actions(events, home_team_id)
    with file.open('rb') as f:
        reread = f.read(MAX_EVENT_BYTES + 1)
    if reread != raw:
        raise ValueError("Local event file was modified during processing")
    counts = Counter(config.actiontypes[int(i)] for i in actions["type_id"])
    return {"scope": "private_noncommercial_research", "game_id": game_id,
            "source": "StatsBomb", "source_terms": TERMS,
            "events_sha256": sha256(raw).hexdigest(),
            "converter": f"socceraction/{PIN}", "events": len(events),
            "spadl_actions": len(actions), "action_counts": dict(sorted(counts.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--game-id", type=int, required=True)
    parser.add_argument("--home-team-id", type=int, required=True)
    parser.add_argument("--authorised-private-research", action="store_true", required=True)
    args = parser.parse_args()
    print(json.dumps(summarise(args.root, args.game_id, args.home_team_id,
                              authorised=args.authorised_private_research), indent=2))


if __name__ == "__main__":
    main()
