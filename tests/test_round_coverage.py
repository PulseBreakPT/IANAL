import json
from collections import Counter
from datetime import datetime
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
def data(file):
    return json.loads((ROOT/'data'/file).read_text())

class RoundCoverageTests(unittest.TestCase):
    def test_forecast_identity_and_scope(self):
        round_=data('previsoes-30-ligas.json')
        archive={g['id']:g for f in ('previsoes-299.json','previsoes-500.json') for g in data(f)['games']}
        scope={c['name']:c for c in round_['competitions']}
        ids={g['catalog_id'] for g in round_['games']}
        self.assertEqual(len(scope),30)
        self.assertEqual(len(ids),len(round_['games']))
        self.assertEqual(len(ids),81)
        self.assertEqual(len(ids.intersection(archive)),35)
        self.assertEqual(len(ids.union(archive)),845)
        counts=Counter(g['league'] for g in round_['games'])
        self.assertEqual(len(counts),8)
        self.assertTrue(all(c['forecasts']==counts[c['name']] for c in scope.values()))
        for g in round_['games']:
            self.assertGreater(datetime.fromisoformat(g['kickoff']),datetime.fromisoformat(g['issued_at']))
            self.assertEqual(sum(g['p']['1x2']),1000)
            if g['catalog_id'] in archive:
                self.assertEqual(archive[g['catalog_id']]['teams'],[g['home'],g['away']])
