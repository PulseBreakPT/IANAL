from datetime import datetime, timedelta, timezone
from unittest import TestCase

from intelligence import rolling as r

UTC = timezone.utc
EN = ('en.1', 'Premier League', 'Europe/London', 'pl')
NOW = datetime(2026, 12, 18, 12, tzinfo=UTC)


def fixture(id_, at, home='Home', away='Away', score=None, group=12):
    doc = {'matchID': id_, 'matchDateTimeUTC': at.isoformat(),
           'team1': {'teamName': home}, 'team2': {'teamName': away},
           'group': {'groupOrderID': group}, 'matchIsFinished': score is not None, 'matchResults': []}
    if score is not None:
        doc['matchResults'] = [{'resultTypeKind': 'After90Minutes', 'pointsTeam1': score[0],
                                'pointsTeam2': score[1]}]
    return doc


def history():
    return [fixture(i + 1, NOW - timedelta(days=i+3), score=(i % 3, 0), group=2) for i in range(8)]


class RollingTests(TestCase):
    def generate(self, rows, at=NOW, prior=None):
        def fetch(url):
            return '2026-12-18T12:30:00' if 'getlastchangedate' in url else rows
        return r.generate(at, prior, leagues=(EN,), fetch=fetch)

    def test_limit_two_days_and_probabilities(self):
        rows = history() + [fixture(i + 100, NOW + timedelta(hours=5)) for i in range(55)]
        rows += [fixture(200, NOW + timedelta(days=1, hours=3)), fixture(300, NOW + timedelta(days=2))]
        doc, ledger = self.generate(rows)
        self.assertEqual([len(d['games']) for d in doc['days']], [50, 1, 1, 0])
        self.assertEqual(len([s for s in ledger['entries'].values() if 'latest' in s]), 52)
        self.assertEqual([d['date'] for d in doc['days']], ['2026-12-18', '2026-12-19', '2026-12-20', '2026-12-21'])
        p = doc['days'][0]['games'][0]['probabilities']
        self.assertEqual(sum(p['1x2']), 1000)
        details = doc['days'][0]['games'][0]['details']
        self.assertEqual(len(details['top_scores']), 3)
        self.assertEqual(sum(details['double_chance_milli']), 2000)
        self.assertGreaterEqual(details['over_1_5_milli'], p['over_2_5'])
        self.assertGreaterEqual(p['over_2_5'], details['over_3_5_milli'])
        self.assertIsNone(details['confidence_tier'])
        self.assertTrue(all(0 <= x <= 1000 for x in [*p['1x2'], p['btts'], p['over_2_5']]))

    def test_freeze_and_score_after_start(self):
        kickoff = NOW + timedelta(minutes=30)
        rows = history() + [fixture(101, kickoff)]
        first, a = self.generate(rows)
        second, b = self.generate(history() + [fixture(101, kickoff, score=(3, 1))],
                                  NOW + timedelta(hours=2), a)
        x, y = first['days'][0]['games'][0], second['days'][0]['games'][0]
        self.assertEqual(x['probabilities'], y['probabilities'])
        self.assertEqual(x['issued_at'], y['issued_at'])
        self.assertEqual(y['result'], [3, 1])
        self.assertEqual(second['scorecard']['resolved'], 1)
        self.assertEqual(a['entries'][x['id']]['first'], b['entries'][x['id']]['first'])

    def test_never_predict_after_start_or_on_stale_history(self):
        doc, _ = self.generate(history() + [fixture(101, NOW), fixture(102, NOW + timedelta(hours=1),
                                                                    home='No results')])
        self.assertEqual([x['probabilities'] for x in doc['days'][0]['games']], [None, None])
        self.assertEqual(doc['days'][0]['games'][0]['status'], 'started')
        doc, _ = self.generate([fixture(201, NOW + timedelta(hours=1))])
        self.assertIsNone(doc['days'][0]['games'][0]['probabilities'])

    def test_keep_first_after_fixture_reschedule(self):
        first, a = self.generate(history() + [fixture(101, NOW + timedelta(minutes=20))])
        second, _ = self.generate(history() + [fixture(101, NOW + timedelta(days=1))],
                                  NOW + timedelta(hours=9), a)
        self.assertIsNotNone(first['days'][0]['games'][0]['probabilities'])
        self.assertIsNone(second['days'][1]['games'][0]['probabilities'])

    def test_lisbon_boundaries_and_placeholder_score(self):
        ns = r.ZoneInfo('Europe/Madrid')
        at = datetime(2026, 7, 18, 23, 30, tzinfo=UTC)
        self.assertEqual(r.Game('A', 'Home', 'Away', at, at.astimezone(ns).date()).day().isoformat(),
                         '2026-07-19')
        doc = {'matches': [{'date': '2026-12-19', 'round': 'Round 1', 'team1': 'H', 'team2': 'A',
                            'score': [0, 0]}]}
        game = list(r.openfootball_rows(doc, 'x', 2026, ns))[0]
        self.assertIsNone(game.result)
        self.assertIsNone(game.kickoff)

    def test_off_peak_uses_cached_payload(self):
        _, old = self.generate(history() + [fixture(101, NOW + timedelta(hours=6))])
        def forbidden(url):
            self.fail(f'unnecessary off-peak fetch for {url}')
        doc, _ = r.generate(NOW + timedelta(minutes=30), old, leagues=(EN,), fetch=forbidden)
        self.assertEqual(len(doc['days'][0]['games']), 1)

    def test_total_provider_failure_does_not_replace_snapshot(self):
        def offline(_):
            raise OSError('offline')
        with self.assertRaises(RuntimeError):
            r.generate(NOW, leagues=(EN,), fetch=offline)
