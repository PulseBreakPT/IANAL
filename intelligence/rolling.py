"""Generate an auditable two-day football feed without changing frozen editions."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
import json
from math import fsum, log
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from .core import Baselines, CLASSES, MODEL_VERSION, Match, poisson_masses
from .dixon_coles import DixonColes, markets as score_markets
from .lab import canonical
from .openligadb import _normalised_percent, _unit
from .prospective import Fixture, LISBON
from .rolling_diagnostics import model_audit, score_details
from .rolling_quality import validate

UTC = timezone.utc
LIMIT = 50
WINDOW = 4
VERSION = MODEL_VERSION + "/rolling-5.0.2"
OF = 'https://raw.githubusercontent.com/openfootball/football.json/master'
OL = 'https://api.openligadb.de/getmatchdata'
# Order is explicit; lower-priority leagues only fill genuinely available slots.
# The same competition never appears twice from different providers.
LEAGUES = (
    ('pt.1', 'Liga Portugal', 'Europe/Lisbon', None),
    ('en.1', 'Premier League', 'Europe/London', 'pl'),
    ('es.1', 'La Liga', 'Europe/Madrid', None),
    ('it.1', 'Serie A', 'Europe/Rome', None),
    ('de.1', 'Bundesliga', 'Europe/Berlin', 'bl1'),
    ('fr.1', 'Ligue 1', 'Europe/Paris', None),
    ('nl.1', 'Eredivisie', 'Europe/Amsterdam', 'ERE'),
    ('en.2', 'Championship', 'Europe/London', None),
    ('br.1', 'Brasileirão', 'America/Sao_Paulo', None),
    ('de.2', '2. Bundesliga', 'Europe/Berlin', 'bl2'),
    ('de.3', '3. Liga', 'Europe/Berlin', 'bl3'),
)


@dataclass(frozen=True)
class Game:
    id: str
    home: str
    away: str
    kickoff: datetime | None
    local_day: date
    result: tuple | None = None
    round: int | None = None

    def __post_init__(self):
        if not self.home.strip() or not self.away.strip() or self.home == self.away:
            raise ValueError('invalid teams')
        if self.kickoff is not None and self.kickoff.utcoffset() is None:
            raise ValueError('kickoff must include timezone')
        if self.result is not None and (len(self.result) != 2 or any(
                type(g) is not int or not 0 <= g <= 50 for g in self.result)):
            raise ValueError('invalid result')

    def day(self):
        return self.kickoff.astimezone(LISBON).date() if self.kickoff else self.local_day


def timestamp(d):
    return d.astimezone(UTC).isoformat(timespec='seconds') if d else None


def read_url(url):
    with urlopen(Request(url, headers={'User-Agent': 'IANAL-rolling/1 (+https://github.com/PulseBreakPT/IANAL)'}), timeout=12) as r:
        raw = r.read(8_000_001)
    if len(raw) > 8_000_000:
        raise ValueError('feed too large')
    return json.loads(raw)


def season_for(now, code):
    y = now.astimezone(LISBON).year
    return y if code == 'br.1' or now.astimezone(LISBON).month >= 7 else y - 1


def openfootball_rows(doc, code, year, zone):
    rows = doc['matches']
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1500:
        raise ValueError('invalid season')
    seen = set()
    for r in rows:
        day = date.fromisoformat(r['date'])
        home, away = r['team1'].strip(), r['team2'].strip()
        round_ = r.get('round')
        if not isinstance(round_, str) or not round_.strip():
            raise ValueError('missing round')
        identity = f'{code}/{year}/of/' + sha256(canonical([round_, home, away])).hexdigest()[:20]
        if identity in seen:
            raise ValueError('duplicate fixture')
        seen.add(identity)
        kickoff = None
        kickoff_time = r.get('time')
        if kickoff_time and kickoff_time != '00:00':
            local = datetime.combine(day, time.fromisoformat(kickoff_time), zone)
            # Refuse the ambiguous autumn hour rather than guess a match instant.
            if local.replace(fold=0).utcoffset() == local.replace(fold=1).utcoffset():
                kickoff = local.astimezone(UTC)
        score = r.get('score')
        ft = score.get('ft') if isinstance(score, dict) else None
        yield Game(identity, home, away, kickoff, day, tuple(ft) if ft is not None else None)


def openliga_rows(rows, code, zone):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1500:
        raise ValueError('invalid season')
    seen = set()
    for r in rows:
        mid = r['matchID']
        if type(mid) is not int or mid <= 0 or mid in seen:
            raise ValueError('invalid match ID')
        seen.add(mid)
        kickoff = datetime.fromisoformat(r['matchDateTimeUTC'].replace('Z', '+00:00'))
        if kickoff.utcoffset() != timedelta(0):
            raise ValueError('expected UTC')
        local = kickoff.astimezone(zone)
        # A midnight placeholder must not be used to issue a prediction.
        at = None if local.time() == time.min else kickoff
        result = None
        if r['matchIsFinished'] is True:
            ft = [x for x in r['matchResults'] if x.get('resultTypeKind') == 'After90Minutes']
            if len(ft) == 1:
                result = ft[0]['pointsTeam1'], ft[0]['pointsTeam2']
        elif r['matchIsFinished'] is not False:
            raise ValueError('invalid status')
        yield Game(f'{code}/ol/{mid}', r['team1']['teamName'].strip(), r['team2']['teamName'].strip(),
                   at, local.date(), result, (r.get('group') or {}).get('groupOrderID'))


def _encode(g):
    return [g.id, g.home, g.away, timestamp(g.kickoff), g.local_day.isoformat(), g.result, g.round]


def _decode(r):
    return Game(r[0], r[1], r[2], datetime.fromisoformat(r[3]) if r[3] else None,
                date.fromisoformat(r[4]), tuple(r[5]) if r[5] is not None else None, r[6])


def _change_url(ol, year, round_):
    return f'https://api.openligadb.de/getlastchangedate/{ol}/{year}/{round_}'


def fetch_league(league, now, fetch=read_url, cache=None):
    code, name, tz, ol = league
    zone, year = ZoneInfo(tz), season_for(now, code)
    if ol:
        label, url = 'OpenLigaDB', f'{OL}/{ol}/{year}'
        parse = lambda value: openliga_rows(value, code, zone)
    else:
        folder = str(year) if code == 'br.1' else f'{year}-{(year + 1) % 100:02}'
        label, url = 'OpenFootball', f'{OF}/{folder}/{code}.json'
        parse = lambda value: openfootball_rows(value, code, year, zone)
    cache = cache if cache and cache.get('url') == url else {}
    sig = dict(cache.get('signals', {}))
    fetched = cache.get('fetched_at')
    stored = [_decode(r) for r in cache.get('games', [])]
    try:
        if fetched and stored:
            last = datetime.fromisoformat(fetched)
            if ol:
                rounds = sorted({g.round for g in stored if type(g.round) is int and g.kickoff
                                 and now - timedelta(hours=4) <= g.kickoff <= now + timedelta(hours=1)})
                needs_full = now - last >= timedelta(hours=6)
                if rounds and not needs_full:
                    for round_ in rounds:
                        value = fetch(_change_url(ol, year, round_))
                        if not isinstance(value, str):
                            raise ValueError('invalid matchday change stamp')
                        if sig.get(str(round_)) != value:
                            needs_full = True
                            sig[str(round_)] = value
                if not needs_full:
                    return code, name, zone, label, url, stored, cache
            else:
                # The upstream publishes only once daily at 05:00 UTC; wait
                # until 06:00 UTC for its build rather than polling every round.
                def cycle(v):
                    return (v.astimezone(UTC) - timedelta(hours=6)).date()
                if cycle(last) == cycle(now):
                    return code, name, zone, label, url, stored, cache
        games = list(parse(fetch(url)))
    except (OSError, KeyError, TypeError, ValueError):
        return code, name, zone, label, url, None, cache
    return code, name, zone, label, url, games, {
        'url': url, 'fetched_at': timestamp(now), 'games': [_encode(g) for g in games],
        'signals': sig,
    }


def games_history(games, now, zone):
    history = []
    for g in games:
        # Without a verified historical score timestamp, wait until two native
        # calendar days after the fixture, independent of the time on the feed.
        day = datetime.combine(g.local_day, time.min, zone)
        available = (day + timedelta(days=2)).astimezone(UTC)
        if g.result is not None and available < now:
            history.append(Match(g.id, g.home, g.away, g.kickoff or day.astimezone(UTC),
                                 available, *g.result))
    return sorted(history, key=lambda x: (x.available_at, x.id))


def probabilities(model, challenger, g, counts):
    event = Fixture(g.id, g.home, g.away, g.kickoff)
    h_rate, a_rate = model.score_rates(event)
    cells = [(h, a, x*y) for h, x in enumerate(poisson_masses(h_rate))
             for a, y in enumerate(poisson_masses(a_rate))]
    p = score_markets(cells)
    primary = p['1x2']
    key = max(CLASSES, key=primary.get)
    elo = model.ratings(event)
    dc = challenger.predict(g.home, g.away)['1x2']
    compare = [primary[key], elo[key], dc[key]]
    milli = _normalised_percent(primary)
    diagnostics = score_details(cells, primary, (h_rate, a_rate))
    return ({
        '1x2': milli, 'over_2_5': _unit(p['over_2_5']), 'btts': _unit(p['btts']),
    }, {
        **diagnostics,
        'expected_goals': [round(h_rate, 4), round(a_rate, 4)],
        'top_scores': diagnostics['top5_scores'][:3],
        'over_1_5_milli': _unit(fsum(q for h, a, q in cells if h + a >= 2)),
        'over_3_5_milli': _unit(fsum(q for h, a, q in cells if h + a >= 4)),
        'double_chance_milli': [1000-milli[2], 1000-milli[1], 1000-milli[0]],
        'outcome_disagreement_milli': _unit(max(compare)-min(compare)),
        'alternative_outcome_milli': 1000-max(milli),
        'comparators_1x2_milli': {'elo': _normalised_percent(elo), 'dixon_coles': _normalised_percent(dc)},
        'data_quality': 'Apenas resultados; sem onzes, lesões ou odds',
        'matches_per_team': [counts[g.home], counts[g.away]],
        'confidence_tier': None,
    })


def scorecard(entries):
    settled = [e for e in entries.values() if e.get('result') is not None and e.get('latest')
               and e['latest']['kickoff'] == e.get('observed_kickoff')]
    count = len(settled)
    if not count:
        return {**model_audit([]), 'resolved': 0, 'accuracy': None, 'log_loss': None, 'brier': None, 'rps': None,
                'exact_score_accuracy': None, 'top_3_score_accuracy': None, 'total_goals_mae': None}
    outcomes = [0 if h > a else 2 if h < a else 1 for h, a in (e['result'] for e in settled)]
    ps = [[x / 1000 for x in e['latest']['probabilities']['1x2']] for e in settled]
    with_details = [e for e in settled if e['latest'].get('details')]
    stats = {'exact_score_accuracy': None, 'top_3_score_accuracy': None, 'total_goals_mae': None}
    if with_details:
        choices = [[(s['home'], s['away']) for s in e['latest']['details']['top_scores']] for e in with_details]
        realised = [tuple(e['result']) for e in with_details]
        stats = {
            'exact_score_accuracy': round(sum(v == s[0] for v, s in zip(realised, choices)) / len(choices), 6),
            'top_3_score_accuracy': round(sum(v in s for v, s in zip(realised, choices)) / len(choices), 6),
            'total_goals_mae': round(fsum(abs(sum(e['latest']['details']['expected_goals']) -
                                             sum(e['result'])) for e in with_details) / len(choices), 6),
        }
    return {
        **stats, **model_audit(settled), 'resolved': count, 'score_detail_resolved': len(with_details),
        'accuracy': round(sum(max(range(3), key=p.__getitem__) == y for p, y in zip(ps, outcomes)) / count, 6),
        'log_loss': round(fsum(-log(max(1e-15, p[y])) for p, y in zip(ps, outcomes)) / count, 6),
        'brier': round(fsum((p[i] - (i == y)) ** 2 for p, y in zip(ps, outcomes) for i in range(3)) / count, 6),
        'rps': round(fsum((sum(p[:i+1]) - (y <= i)) ** 2 for p, y in zip(ps, outcomes)
                          for i in range(2)) / (2 * count), 6),
    }


def portugal_archive(record, days, now):
    if not record:
        return [], set()
    body = {k: v for k, v in record.items() if k != 'digest'}
    if sha256(canonical(body)).hexdigest() != record['digest']:
        raise ValueError('Frozen Portugal forecast altered')
    issued = datetime.fromisoformat(record['issued_at'])
    source = record['provenance']['official_fixture_notice']
    rows, controlled = [], set()
    for g in record['games']:
        kickoff = datetime.fromisoformat(g['kickoff'])
        day = kickoff.astimezone(LISBON).date()
        if issued >= kickoff or issued >= now:
            raise ValueError('Invalid frozen Portugal forecast timestamp')
        controlled.add(day)
        if day not in days:
            continue
        p = g['probabilities']
        rows.append((day, {'id': 'pt.1/official/' + g['id'], 'competition': 'Liga Portugal',
                     'home': g['home'], 'away': g['away'], 'kickoff': timestamp(kickoff),
                     'status': 'scheduled' if kickoff > now else 'started',
                     'probabilities': {'1x2': _normalised_percent(p['1x2']),
                                       'over_2_5': _unit(p['over_2_5']), 'btts': _unit(p['btts'])},
                     'issued_at': timestamp(issued), 'details': None, 'result': None,
                     'reason': 'Edição congelada da jornada 15; hora do comunicado publicado. Sem nova validação de resultado.',
                     'source_label': 'Liga Portugal · comunicado da jornada', 'source_url': source}))
    return rows, controlled


def generate(now, previous=None, leagues=LEAGUES, fetch=read_url, official_pt=None):
    if now.utcoffset() is None:
        raise ValueError('UTC-aware clock required')
    today = now.astimezone(LISBON).date()
    days = tuple(today + timedelta(days=i) for i in range(WINDOW))
    oldest = today - timedelta(days=60)
    old = previous or {}
    if old and old.get('version') != 1:
        raise ValueError('unknown ledger version')
    if old.get('generated_at') and datetime.fromisoformat(old['generated_at']) >= now:
        raise ValueError('refusing an older or duplicate issuance time')
    entries = {k: dict(v) for k, v in old.get('entries', {}).items()
               if date.fromisoformat(v['day']) >= oldest}
    group = {d: [] for d in days}
    official, controlled_days = portugal_archive(official_pt, days, now)
    sources = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        feeds = list(pool.map(lambda lg: fetch_league(lg, now, fetch, old.get('feed_cache', {}).get(lg[0])), leagues))
    if not any(row[-2] is not None for row in feeds):
        raise RuntimeError('No valid source; previous feed retained')
    feed_cache = {}
    for priority, (code, name, zone, label, url, games, cache) in enumerate(feeds):
        if code == 'pt.1':
            for day, row in official:
                group[day].append((priority, row))
        if cache:
            feed_cache[code] = cache
        licence = ('https://www.openligadb.de/en/license' if label == 'OpenLigaDB'
                   else 'https://github.com/openfootball/football.json')
        sources.append({'label': f'{name} · {label}', 'url': url, 'licence': licence,
                        'state': 'unavailable' if games is None else 'ok', 'fetched_at': cache.get('fetched_at')})
        if games is None:
            for d in days:
                for prior in old.get('panels', {}).get(d.isoformat(), []):
                    if prior.get('competition') != name or (code == 'pt.1' and d in controlled_days):
                        continue
                    row = {**prior, 'reason': 'Fonte temporariamente indisponível; último registo verificado.'}
                    if row['status'] == 'scheduled' and row.get('kickoff') and datetime.fromisoformat(row['kickoff']) <= now:
                        row['status'] = 'started'
                    group[d].append((priority, row))
            continue
        history = games_history(games, now, zone)
        enough = bool(history and now - max(h.cutoff for h in history) <= timedelta(days=16))
        counts = Counter(t for h in history for t in (h.home, h.away))
        fingerprint = sha256(canonical([VERSION, *[(h.id, h.home, h.away, h.goals_home,
                                   h.goals_away, timestamp(h.available_at)) for h in history]])).hexdigest()
        model = challenger = None
        ordered = sorted(games, key=lambda x: (x.day(), x.kickoff is None,
                                               x.kickoff or datetime.max.replace(tzinfo=UTC), x.id))
        for g in ordered:
            day = g.day()
            if code == 'pt.1' and day in controlled_days:
                continue
            entry = entries.get(g.id)
            visible = day in group and len(group[day]) < LIMIT
            if not visible and entry is None:
                continue
            at = timestamp(g.kickoff)
            entry = entry or {'day': day.isoformat()}
            # A change in the provider's team labels must not pair another game
            # with a forecast. Keep the prior ledger entry for audit, not scoring.
            if entry.get('teams') and entry['teams'] != [g.home, g.away]:
                continue
            entry.update(day=day.isoformat(), teams=[g.home, g.away], observed_kickoff=at, competition=name)
            first_seen = entry.get('earliest_observed_kickoff')
            if at and (first_seen is None or at < first_seen):
                entry['earliest_observed_kickoff'] = at
            locked = bool(entry.get('earliest_observed_kickoff') and
                          datetime.fromisoformat(entry['earliest_observed_kickoff']) <= now)
            if g.result is not None and (g.kickoff is None or g.kickoff <= now):
                entry['result'] = list(g.result)
            latest = entry.get('latest')
            status = ('finished' if entry.get('result') is not None else 'started'
                      if at and g.kickoff <= now else 'scheduled')
            reason = None
            if status == 'scheduled' and g.kickoff and not locked and visible:
                if not enough or min(counts[g.home], counts[g.away]) < 5:
                    reason = 'Histórico recente insuficiente; sem previsão.'
                else:
                    if not latest or latest.get('fingerprint') != fingerprint or latest.get('kickoff') != at:
                        if model is None:
                            model = Baselines()
                            for h in history:
                                model.observe(h)
                            challenger = DixonColes().fit(history, now)
                        p, details = probabilities(model, challenger, g, counts)
                        latest = {'model': VERSION, 'issued_at': timestamp(now), 'kickoff': at, 'fingerprint': fingerprint,
                                  'probabilities': p, 'details': details, 'model': VERSION}
                        entry.setdefault('first', latest)
                        entry['latest'] = latest
            elif not at:
                reason = 'Data indicativa; hora por confirmar. Sem previsão.'
            elif locked and status == 'scheduled':
                reason = 'Horário alterado após a hora inicialmente indicada; sem nova previsão.'
            appeared = latest if latest and latest['kickoff'] == at and (
                status != 'scheduled' or (not locked and reason is None)) else None
            if not appeared and reason is None:
                reason = 'Sem previsão registada antes do início.'
            entries[g.id] = entry
            if visible:
                group[day].append((priority, {
                    'id': g.id, 'competition': name, 'home': g.home, 'away': g.away,
                    'kickoff': at, 'status': status, 'probabilities': appeared['probabilities'] if appeared else None,
                    'issued_at': appeared['issued_at'] if appeared else None, 'reason': reason,
                    'details': appeared.get('details') if appeared else None,
                    'model': appeared.get('model') if appeared else None,
                    'result': entry.get('result'), 'source_label': label, 'source_url': url,
                }))
    panels = {d.isoformat(): [r for _, r in sorted(group[d], key=lambda it: (
              it[0], it[1]['kickoff'] is None, it[1]['kickoff'] or '', it[1]['id']))[:LIMIT]] for d in days}
    stamp = timestamp(now)
    doc = {'version': 1, 'generated_at': stamp, 'timezone': 'Europe/Lisbon',
           'model': VERSION, 'sources': sources, 'scorecard': scorecard(entries),
           'days': [{'date': day, 'games': rows} for day, rows in panels.items()]}
    ledger = {'version': 1, 'generated_at': stamp, 'entries': entries, 'panels': panels, 'feed_cache': feed_cache}
    return doc, ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--previous-ledger', type=Path)
    args = parser.parse_args()
    prior = json.loads(args.previous_ledger.read_bytes()) if args.previous_ledger else None
    archive = Path(__file__).resolve().parents[1] / 'data/forecast-2026-27-j15.json'
    doc, ledger = generate(datetime.now(UTC), prior, official_pt=json.loads(archive.read_bytes()))
    validate(doc)
    for path, obj in ((args.output, doc), (args.ledger, ledger)):
        path.write_bytes(canonical(obj) + b'\n')
    print(', '.join(f"{d['date']}: {len(d['games'])} fixtures" for d in doc['days']))
    print(f"{sum(s['state'] == 'ok' for s in doc['sources'])}/{len(doc['sources'])} feeds successful")


if __name__ == '__main__':
    main()
