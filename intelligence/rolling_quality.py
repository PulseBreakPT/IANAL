"""Reject incoherent rolling v1 editions before any publication write."""
from datetime import date, datetime, timedelta, timezone
from math import isfinite
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo


ZONE_NAME = "Europe/Lisbon"
_ZONE = ZoneInfo(ZONE_NAME)
_WINDOW = 4
_LIMIT = 50
_STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)\Z", re.ASCII)
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}\Z", re.ASCII)
_URLS = {
    "raw.githubusercontent.com": lambda p: bool(re.fullmatch(
        r"/openfootball/football\.json/(?:master|main|[0-9a-f]{40})/\d{4}(?:-\d{2})?/[a-z\d][a-z\d.\-]*\.json", p)),
    "api.openligadb.de": lambda p: bool(re.fullmatch(
        r"/getmatchdata/(?:ERE|[a-z\d][a-z\d.\-]*)/\d{4}", p)),
    "www.openligadb.de": lambda p: p == "/en/license",
    "github.com": lambda p: p == "/openfootball/football.json",
    "www.ligaportugal.pt": lambda p: (
        p.startswith("/backoffice/assets/") and p.lower().endswith(".pdf")),
    "ligaportugal.vsports.pt": lambda p: (
        bool(re.fullmatch(r"/mday/\d+/ojogo/[0-9a-f]+/?", p))),
}
_STATUSES = frozenset(("scheduled", "started", "finished", "postponed"))


def _check(test, where, reason):
    if not test:
        raise ValueError(f"{where}: {reason}")


def _mapping(value, where):
    _check(isinstance(value, dict), where, "expected object")
    return value


def _text(value, where, limit=500):
    _check(isinstance(value, str) and 0 < len(value) <= limit and value == value.strip()
           and not any(ord(c) < 32 or ord(c) == 127 for c in value), where, "invalid text")
    return value


def _stamp(value, where):
    _check(isinstance(value, str) and bool(_STAMP.fullmatch(value)), where, "expected UTC timestamp")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError as e:
        raise ValueError(f"{where}: invalid UTC timestamp") from e


def _date(value, where):
    _check(isinstance(value, str) and bool(_DAY.fullmatch(value)), where, "expected ISO date")
    try:
        return date.fromisoformat(value)
    except ValueError as e:
        raise ValueError(f"{where}: invalid ISO date") from e


def _url(value, where):
    raw = _text(value, where, 2000)
    _check(raw.isascii() and all(32 < ord(c) < 127 for c in raw) and "\\" not in raw,
           where, "invalid URL characters")
    try:
        parsed = urlsplit(raw)
        allowed = _URLS.get(parsed.netloc)
    except ValueError as e:
        raise ValueError(f"{where}: invalid source URL") from e
    _check(parsed.scheme == "https" and allowed and not parsed.query and not parsed.fragment
           and "%" not in parsed.path and ".." not in parsed.path.split("/") and allowed(parsed.path),
           where, "URL outside approved source paths")
    return raw


def _integer(value, where, upper=None):
    _check(type(value) is int and value >= 0 and (upper is None or value <= upper),
           where, "integer outside permitted range")
    return value


def _prob(value, where):
    return _integer(value, where, 1000)


def _sequence(value, where, length):
    _check(isinstance(value, list) and len(value) == length, where, f"expected {length} values")
    return value


def _one_x_two(value, where):
    values = [_prob(x, where) for x in _sequence(value, where, 3)]
    _check(sum(values) == 1000, where, "1X2 must sum to 1000")
    return values


def _metric(value, where, upper=None):
    _check(type(value) in (float, int), where, "expected a nonnegative finite number")
    try:
        finite = isfinite(value)
    except OverflowError:
        finite = False
    _check(finite and 0 <= value and (upper is None or value <= upper),
           where, "number outside permitted range")
    return value


def _score(value, where):
    return tuple(_integer(x, where, 50) for x in _sequence(value, where, 2))


def _event_range(values, total, predicate, where):
    """Known cells cannot exceed their event mass (nor its complement)."""
    inside = [p for h, a, p in values if predicate(h, a)]
    outside = [p for h, a, p in values if not predicate(h, a)]
    # Allow at most one milli-unit from largest-remainder 1X2 rounding
    # plus half a milli-unit per independently rounded known score.
    low_slack = 1 + (len(inside) + 1) // 2
    high_slack = 1 + (len(outside) + 1) // 2
    _check(sum(inside) <= total + low_slack and sum(outside) <= 1000 - total + high_slack,
           where, "exact scores contradict the aggregate market")


def _details(value, p, where):
    d = _mapping(value, where)
    over_15 = _prob(d["over_1_5_milli"], where) if "over_1_5_milli" in d else None
    over_35 = _prob(d["over_3_5_milli"], where) if "over_3_5_milli" in d else None
    if over_15 is not None:
        _check(max(p["over_2_5"], p["btts"]) <= over_15, where, "over 1.5 market is inconsistent")
    if over_35 is not None:
        _check(over_35 <= p["over_2_5"], where, "over 3.5 exceeds over 2.5")
    win, draw, away = p["1x2"]
    if "double_chance_milli" in d:
        dc = [_prob(v, where) for v in _sequence(d["double_chance_milli"], where, 3)]
        _check(dc == [1000-away, 1000-draw, 1000-win], where, "double chance contradicts 1X2")
    if "alternative_outcome_milli" in d:
        _check(_prob(d["alternative_outcome_milli"], where) == 1000 - max(p["1x2"]),
               where, "alternative outcome contradicts 1X2")
    if "outcome_disagreement_milli" in d:
        _prob(d["outcome_disagreement_milli"], where)
    if "expected_goals" in d:
        for x in _sequence(d["expected_goals"], where, 2):
            _metric(x, where, 12)
    if "matches_per_team" in d:
        for x in _sequence(d["matches_per_team"], where, 2):
            _integer(x, where)
    if "comparators_1x2_milli" in d:
        for xs in _mapping(d["comparators_1x2_milli"], where).values():
            _one_x_two(xs, where)
    if "top_scores" not in d:
        return
    cells = []
    for row in _sequence(d["top_scores"], where, 3):
        s = _mapping(row, where)
        cells.append((_integer(s.get("home"), where, 50), _integer(s.get("away"), where, 50),
                      _prob(s.get("probability_milli"), where)))
    _check(len({(h, a) for h, a, _ in cells}) == len(cells) and
           [q for _, _, q in cells] == sorted((q for _, _, q in cells), reverse=True),
           where, "exact scores must be distinct and ranked by probability")
    for total, event in (
        (win, lambda h, a: h > a), (draw, lambda h, a: h == a), (away, lambda h, a: h < a),
        (p["over_2_5"], lambda h, a: h + a >= 3), (p["btts"], lambda h, a: h > 0 and a > 0),
        (over_15, lambda h, a: h + a >= 2), (over_35, lambda h, a: h + a >= 4),
    ):
        if total is not None:
            _event_range(cells, total, event, where)


def _game(value, day, generated, where, urls, seen, known):
    row = _mapping(value, where)
    identity = _text(row.get("id"), where + ".id", 200)
    _check(identity not in seen, where, "duplicate match ID across the four days")
    seen.add(identity)
    league = _text(row.get("competition"), where + ".competition", 150)
    home, away = (_text(row.get(t), where + "." + t, 150) for t in ("home", "away"))
    _check(home.casefold() != away.casefold(), where, "a team cannot play itself")
    _text(row.get("source_label"), where + ".source_label", 150)
    url = _url(row.get("source_url"), where + ".source_url")
    _check(url in urls or urlsplit(url).netloc in ("www.ligaportugal.pt", "ligaportugal.vsports.pt"),
           where, "match source is missing from this edition's source list")
    status = row.get("status")
    _check(isinstance(status, str) and status in _STATUSES, where, "unknown match status")
    kickoff = None
    if row.get("kickoff") is not None:
        kickoff = _stamp(row["kickoff"], where + ".kickoff")
        _check(kickoff.astimezone(_ZONE).date() == day, where, "kickoff is on another Lisbon date")
        key = (league.casefold(), home.casefold(), away.casefold(), kickoff)
        _check(key not in known, where, "same teams and competition at the same kickoff")
        known.add(key)
    if status == "scheduled":
        _check(kickoff is None or kickoff > generated, where, "scheduled kickoff already passed")
    if status == "started":
        _check(kickoff is not None and kickoff <= generated, where, "started match requires a past kickoff")
    result = row.get("result")
    if status == "finished":
        _score(result, where + ".result")
        _check(day <= generated.astimezone(_ZONE).date() and (kickoff is None or kickoff <= generated),
               where, "finished match cannot be in the future")
    else:
        _check(result is None, where, "final score cannot appear before match is finished")
    given = row.get("probabilities")
    if given is None:
        _check(row.get("issued_at") is None and row.get("details") is None, where,
               "no timestamp or model details without probabilities")
        return
    _check(kickoff is not None and status != "postponed", where, "probabilities require a known non-postponed kickoff")
    issued = _stamp(row.get("issued_at"), where + ".issued_at")
    _check(issued <= generated and issued < kickoff,
           where, "probabilities were not issued before the kickoff and by publication")
    p = _mapping(given, where + ".probabilities")
    p = {"1x2": _one_x_two(p.get("1x2"), where + ".1x2"),
         "over_2_5": _prob(p.get("over_2_5"), where + ".over_2_5"),
         "btts": _prob(p.get("btts"), where + ".btts")}
    if row.get("details") is not None:
        _details(row["details"], p, where + ".details")


def validate(doc):
    """Validate all published rows, including archived/stale ones; return None or raise ValueError."""
    doc = _mapping(doc, "edition")
    _check(type(doc.get("version")) is int and doc["version"] == 1, "edition", "unknown version")
    _check(doc.get("timezone") == ZONE_NAME, "edition", "timezone must be Europe/Lisbon")
    generated = _stamp(doc.get("generated_at"), "edition.generated_at")
    today = generated.astimezone(_ZONE).date()
    days = _sequence(doc.get("days"), "edition.days", _WINDOW)
    sources = doc.get("sources")
    _check(isinstance(sources, list) and bool(sources), "edition.sources", "missing sources")
    urls = set()
    any_ok = False
    for i, item in enumerate(sources):
        where = f"edition.sources[{i}]"
        item = _mapping(item, where)
        _text(item.get("label"), where + ".label")
        urls.add(_url(item.get("url"), where + ".url"))
        state = item.get("state")
        _check(state in ("ok", "unavailable"), where, "unknown source state")
        any_ok |= state == "ok"
        if item.get("licence") is not None:
            _url(item["licence"], where + ".licence")
        if item.get("fetched_at") is not None:
            _check(_stamp(item["fetched_at"], where + ".fetched_at") <= generated,
                   where, "source fetched after publication")
    _check(any_ok, "edition.sources", "no available source")
    card = _mapping(doc.get("scorecard"), "edition.scorecard")
    _integer(card.get("resolved"), "scorecard.resolved")
    if "score_detail_resolved" in card:
        _integer(card["score_detail_resolved"], "scorecard.score_detail_resolved", card["resolved"])
    for k, upper in (("accuracy", 1), ("log_loss", None), ("brier", 2), ("rps", 1),
                     ("exact_score_accuracy", 1), ("top_3_score_accuracy", 1), ("total_goals_mae", None)):
        if card.get(k) is not None:
            _check(card["resolved"] > 0, "scorecard." + k, "metric without resolved matches")
            _metric(card[k], "scorecard." + k, upper)
    if card.get("exact_score_accuracy") is not None and card.get("top_3_score_accuracy") is not None:
        _check(card["exact_score_accuracy"] <= card["top_3_score_accuracy"],
               "scorecard", "top-one accuracy exceeds top-three")
    seen, known = set(), set()
    for i, day in enumerate(days):
        where = f"edition.days[{i}]"
        day = _mapping(day, where)
        d = _date(day.get("date"), where + ".date")
        _check((d - today).days == i, where, "dates must be consecutive Lisbon calendar dates")
        rows = day.get("games")
        _check(isinstance(rows, list) and len(rows) <= _LIMIT, where, "daily limit of 50 exceeded or invalid list")
        for j, row in enumerate(rows):
            _game(row, d, generated, f"{where}.games[{j}]", urls, seen, known)
