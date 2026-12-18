"""Offline review for pinned OpenFootball data packs. Never publishes forecasts."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
import re
import unicodedata

SOURCES = frozenset({"openfootball/europe", "openfootball/world",
                     "openfootball/south-america", "openfootball/champions-league"})
# This historical registry is not authoritative for disputed sporting successors.
_PT_BLOCKED = frozenset({"belenenses sad", "belenenses futebol",
                         "os belenenses futebol", "os belenenses sociedade desportiva de futebol sad"})


def club_key(label):
    letters = unicodedata.normalize("NFKD", label).casefold()
    letters = "".join(c for c in letters if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", letters).split())


def portuguese_club_aliases(clubs_txt):
    """Return alias -> possible canonical names; exact only, reserves kept separate."""
    index = {}
    canonical = None
    for raw in clubs_txt.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("="):
            continue
        if line.startswith("|"):
            if canonical is None:
                raise ValueError("Orphan club alias")
            labels = line[1:].split("|")
        else:
            canonical = re.sub(r"^[ivx]+\)\s+", "", line.split(",", 1)[0], flags=re.I)
            labels = [canonical]
        for label in labels:
            key = club_key(re.sub(r"\s*\[[a-z]{2}\]$", "", label.strip(), flags=re.I))
            if key and key not in _PT_BLOCKED:
                index.setdefault(key, set()).add(canonical)
    return {k: tuple(sorted(v)) for k, v in sorted(index.items())}


def resolve_club(label, aliases):
    candidates = aliases.get(club_key(label), ())
    return candidates[0] if len(candidates) == 1 else None


@dataclass(frozen=True)
class PackObservation:
    event_id: str
    scheduled_at: datetime | None
    final_known_at: datetime | None = None


def audit_pack(repository, commit, raw_bytes, fetched_at, as_of, observations, *, verified_ids=()):
    """Review normalized observations from one real Football.TXT competition/season.

    verified_ids is the set independently reconciled against an official source
    (competition, clubs, kickoff and status). This audit does not fetch or verify it.
    """
    if any(t.tzinfo is None or t.utcoffset() is None for t in (fetched_at, as_of)):
        raise ValueError("Timezone-aware timestamps required")
    result = {"repository": repository, "revision": commit, "sha256": sha256(raw_bytes).hexdigest(),
              "fetched_at": fetched_at.isoformat(), "as_of": as_of.isoformat(), "review_only": True}
    reasons = []
    if repository not in SOURCES or not re.fullmatch(r"[a-f0-9]{40}", commit) or not raw_bytes:
        reasons.append("proveniência não admitida")
    if fetched_at > as_of or as_of - fetched_at > timedelta(days=2):
        reasons.append("recolha fora da janela")
    rows = list(observations)
    ids = {x.event_id for x in rows}
    if not ids or "" in ids or len(ids) != len(rows):
        reasons.append("identidade ausente ou duplicada")
    recent, eligible = [], []
    verified_ids = set(verified_ids)
    for row in rows:
        timestamps = [t for t in (row.scheduled_at, row.final_known_at) if t is not None]
        if any(t.tzinfo is None or t.utcoffset() is None for t in timestamps):
            reasons.append("hora sem fuso")
            continue
        if row.final_known_at is not None:
            if row.scheduled_at is None or not row.scheduled_at < row.final_known_at <= fetched_at:
                reasons.append("resultado não observável no corte")
            elif row.scheduled_at >= as_of - timedelta(days=10):
                recent.append(row.event_id)
        elif row.scheduled_at and as_of < row.scheduled_at <= as_of + timedelta(days=4) and row.event_id in verified_ids:
            eligible.append(row.event_id)
    if not recent:
        reasons.append("sem resultados nos últimos dez dias")
    if not eligible:
        reasons.append("sem jogo futuro com hora confirmado independentemente")
    return {**result, "reasons": sorted(set(reasons)), "accepted_for_review": not reasons,
            "recent_results": len(recent), "eligible_ids": sorted(eligible) if not reasons else []}
