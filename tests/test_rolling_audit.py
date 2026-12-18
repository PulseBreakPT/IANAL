import copy
import unittest
from intelligence.rolling_audit import export


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.id = 'en.1/ol/42'
        self.kickoff = '2026-12-18T12:00:00+00:00'
        recorded = {'issued_at': '2026-12-18T11:00:00+00:00', 'kickoff': self.kickoff,
                    'probabilities': {'1x2': [500, 300, 200]}, 'model': 'rolling/1', 'fingerprint': 'hidden'}
        self.ledger = {'version': 1, 'generated_at': '2026-12-18T14:00:00+00:00', 'feed_cache': {'hidden': True},
                       'entries': {self.id: {'first': copy.deepcopy(recorded), 'latest': copy.deepcopy(recorded),
                         'competition': 'Premier League', 'teams': ['Home', 'Away'], 'result': [1, 0],
                         'observed_kickoff': self.kickoff, 'earliest_observed_kickoff': self.kickoff}}}
        self.entry = self.ledger['entries'][self.id]

    def test_only_public_columns_and_settled_score(self):
        out = export(self.ledger)
        self.assertNotIn('hidden', repr(out))
        self.assertEqual(out['games'][0]['result'], [1, 0])
        self.assertEqual(out['games'][0]['latest']['probabilities']['1x2'], [500, 300, 200])

    def test_refuse_nonprospective_or_edited_original(self):
        original = copy.deepcopy(self.ledger)
        self.entry['first']['model'] = 'another'
        with self.assertRaisesRegex(ValueError, 'rewritten'):
            export(self.ledger, original)
        self.entry['latest']['issued_at'] = self.kickoff
        with self.assertRaisesRegex(ValueError, 'Non-prospective'):
            export(self.ledger)

    def test_do_not_match_rescheduled_score_to_old_prediction(self):
        self.entry['observed_kickoff'] = '2026-12-18T13:00:00+00:00'
        self.assertIsNone(export(self.ledger)['games'][0]['result'])
