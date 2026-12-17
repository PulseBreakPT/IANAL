"""Publish pre-kickoff probability snapshots and evaluate outcomes separately."""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from math import fsum, log
from zoneinfo import ZoneInfo
from .core import Baselines, CLASSES, Match
from .dixon_coles import DixonColes
from .lab import canonical

VERSION = "ianal-prospective-3.0.0"
LISBON = ZoneInfo("Europe/Lisbon")


@dataclass(frozen=True)
class Fixture:
    id: str
    home: str
    away: str
    kickoff: datetime

    def __post_init__(self):
        if not self.id or not self.home or not self.away or self.home == self.away or self.kickoff.utcoffset() is None:
            raise ValueError("Invalid fixture")


def abstain(primary, alternatives, recent_counts):
    """Fixed editorial rule; not a calibrated measure of predictive confidence."""
    key, second, _ = sorted(CLASSES, key=primary.get, reverse=True)
    spread = max([primary[key], *(p[key] for p in alternatives)]) - min([primary[key], *(p[key] for p in alternatives)])
    reasons = []
    if min(recent_counts) < 5:
        reasons.append("Histórico recente insuficiente")
    if primary[key] < .45 or primary[key] - primary[second] < .10:
        reasons.append("Probabilidades demasiado próximas")
    if spread > .12:
        reasons.append("Modelos divergem no desfecho mais provável")
    return (None if reasons else key), reasons, spread


def predict(fixtures, completed, issued_at, season_start, provenance):
    if any(d.utcoffset() is None for d in (issued_at, season_start)) or season_start >= issued_at:
        raise ValueError("Invalid forecast timestamps")
    fixtures = sorted(fixtures, key=lambda x: (x.kickoff, x.id))
    if not fixtures or len({f.id for f in fixtures}) != len(fixtures) or any(f.kickoff <= issued_at for f in fixtures):
        raise ValueError("Forecasts must be issued strictly before unique fixtures")
    history = sorted((m for m in completed if m.available_at < issued_at and m.cutoff < issued_at),
                     key=lambda m: (m.available_at, m.id))
    if len({m.id for m in history}) != len(history) or set(m.id for m in history).intersection(f.id for f in fixtures):
        raise ValueError("Overlapping or duplicate event IDs")
    if not history:
        raise ValueError("No results known before issuance")
    current = [m for m in history if m.cutoff >= season_start]
    if not current or (issued_at - max(m.cutoff for m in current)).days > 10:
        raise ValueError("Current competition data are stale")
    counts = Counter(t for m in current for t in (m.home, m.away))
    baselines = Baselines()
    for m in history:
        baselines.observe(m)
    challenger = DixonColes().fit(history, issued_at)
    games = []
    for f in fixtures:
        p = baselines.predict(f)
        dc = challenger.predict(f.home, f.away)
        primary = p["poisson_independente"]
        alt = [p["elo_davidson"]["1x2"], dc["1x2"]]
        counts_pair = [counts[f.home], counts[f.away]]
        selection, reasons, disagreement = abstain(primary["1x2"], alt, counts_pair)
        games.append({"id": f.id, "home": f.home, "away": f.away,
                      "kickoff": f.kickoff.isoformat(), "selection": selection, "abstention_reasons": reasons,
                      "current_season_matches": counts_pair, "primary_outcome_spread": disagreement,
                      "probabilities": primary, "comparators_1x2": {"elo_davidson": alt[0], "dixon_coles": alt[1]}})
    record = {"version": VERSION, "mode": "prospective", "issued_at": issued_at.isoformat(),
              "model": "poisson_independente", "training_matches": len(history),
              "current_season_matches": len(current), "last_result_day": max(m.cutoff for m in current).astimezone(LISBON).date().isoformat(),
              "provenance": provenance, "games": games}
    return {**record, "digest": sha256(canonical(record)).hexdigest()}


def evaluate(record, official_results, as_of):
    """Score all resolved distributions; separately report selective accuracy and coverage."""
    if as_of.utcoffset() is None:
        raise ValueError("Timezone-aware evaluation time required")
    payload = {k: v for k, v in record.items() if k != "digest"}
    if sha256(canonical(payload)).hexdigest() != record["digest"]:
        raise ValueError("Forecast snapshot altered")
    issue = datetime.fromisoformat(record["issued_at"])
    indexed = {}
    for match in official_results:
        if match.id in indexed:
            raise ValueError("Duplicate result")
        indexed[match.id] = match
    finished = []
    for f in record["games"]:
        kickoff = datetime.fromisoformat(f["kickoff"])
        if issue >= kickoff:
            raise ValueError("Not a prospective snapshot")
        match = indexed.get(f["id"])
        if not match or match.available_at > as_of:
            continue
        if (match.home, match.away, match.cutoff) != (f["home"], f["away"], kickoff):
            raise ValueError("Result identity or kickoff mismatch")
        finished.append((f, match))
    chosen = [(f,m) for f,m in finished if f["selection"] is not None]
    loss = fsum(-log(max(1e-15, f["probabilities"]["1x2"][m.outcome])) for f,m in finished)
    brier = fsum((f["probabilities"]["1x2"][k] - (k == m.outcome))**2 for f,m in finished for k in CLASSES)
    return {"snapshot_digest":record["digest"], "fixtures":len(record["games"]),
            "resolved":len(finished), "selected_resolved":len(chosen),
            "coverage":sum(f["selection"] is not None for f in record["games"])/len(record["games"]),
            "selective_accuracy":sum(f["selection"] == m.outcome for f,m in chosen)/len(chosen) if chosen else None,
            "log_loss_all_resolved":loss/len(finished) if finished else None,
            "brier_all_resolved":brier/len(finished) if finished else None}
