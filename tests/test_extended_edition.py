import json
from collections import Counter
from datetime import datetime
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class ExtendedEditionTests(unittest.TestCase):
    def test_snapshot_is_prospective_unique_and_disjoint(self):
        original=json.loads((ROOT/'data/previsoes-299.json').read_text())
        edition=json.loads((ROOT/'data/previsoes-500.json').read_text())
        rows=edition['games']
        ids={g['id'] for g in rows}
        self.assertEqual(len(ids),len(rows))
        self.assertEqual(len(ids),500)
        self.assertTrue(ids.isdisjoint(g['id'] for g in original['games']))
        self.assertEqual(Counter(g['league'] for g in rows),{'Premier League':120,'Bundesliga':117,'2. Bundesliga':117,'3. Liga':146})
        issued=datetime.fromisoformat(edition['issued_at'])
        for g in rows:
            self.assertGreater((datetime.fromisoformat(g['kickoff_source_utc'])-issued).days,21)
            self.assertEqual(sum(g['probabilities_milli']['1x2']),1000)
            self.assertTrue(all(0 <= n <= 1000 for n in g['probabilities_milli']['1x2']))
            self.assertIsNone(g['selection'])
            self.assertEqual(g['source_schedule_status'],'provisório')
