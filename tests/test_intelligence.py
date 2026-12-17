from datetime import datetime, timedelta, timezone
import math
import unittest
from intelligence.core import Match, expected_value, metrics, openfootball_day_records, poisson_masses, proportional_devig, replay, score_markets

T = datetime(2026, 9, 1, tzinfo=timezone.utc)

def match(id, t, hg=2, ag=1, delay=1, teams=("A", "B")):
    return Match(id, *teams, T+timedelta(days=t), T+timedelta(days=t+delay), hg, ag)

class IntelligenceTests(unittest.TestCase):
    def test_goal_coherence(self):
        self.assertAlmostEqual(sum(poisson_masses(12)),1)
        p=score_markets(1.65,1.12)
        self.assertAlmostEqual(sum(p["1x2"].values()),1)
        self.assertAlmostEqual(p["over_2_5"], 1-math.exp(-2.77)*(1+2.77+2.77**2/2),places=10)
        self.assertAlmostEqual(p["btts"],(1-math.exp(-1.65))*(1-math.exp(-1.12)),places=10)
        self.assertEqual(score_markets(0,0)["1x2"]["empate"],1)
    def test_market(self):
        self.assertAlmostEqual(sum(proportional_devig([2.15,3.36,3.08])["probabilities"]),1)
        self.assertAlmostEqual(expected_value(.52,2.1),.092)
        for args in ([2,1], [float("nan"),2], [2]):
            with self.assertRaises(ValueError): proportional_devig(args)
    def test_delayed_and_simultaneous(self):
        rows=replay([match("first",0,delay=2),match("a",2),match("b",2,hg=0,ag=4),match("after",3)],T)
        self.assertEqual([r["training_matches"] for r in rows],[0,0,0,1])
        self.assertEqual(rows[1]["prediction"],rows[2]["prediction"])
    def test_future_outcome_cannot_affect_prior_prediction(self):
        a=replay([match("a",1),match("b",3)],T)
        b=replay([match("a",1),match("b",3,hg=4,ag=0)],T)
        self.assertEqual([r["prediction"] for r in a],[r["prediction"] for r in b])
    def test_import_date_proxy(self):
        rows,n=openfootball_day_records({"matches":[
            {"date":"2026-09-10","team1":"A","team2":"B","score":{"ft":[2,1]}},
            {"date":"2026-09-11","team1":"A","team2":"C","score":{}}
        ]},competition="demo",season="demo",timezone_local="Europe/Lisbon")
        self.assertEqual(n,1)
        self.assertEqual(rows[0].cutoff.isoformat(),"2026-09-09T23:00:00+00:00")
        self.assertEqual(rows[0].available_at-rows[0].cutoff,timedelta(days=2))
    def test_duplicate_and_invalid_date(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"): replay([match("a",1),match("a",2)],T)
        with self.assertRaises(ValueError): match("bad",2,delay=0)
        with self.assertRaises(ValueError): replay([],datetime(2026,9,1))
    def test_metrics_and_split(self):
        rows=replay([match("a",0),match("b",3),match("c",4)],T+timedelta(days=2))
        m=metrics(rows)
        self.assertEqual(m["frequencia"]["n"],2)
        self.assertGreater(m["elo_davidson"]["log_loss"],0)
        self.assertIn("btts",m["poisson_independente"])
        with self.assertRaises(ValueError): metrics([])
