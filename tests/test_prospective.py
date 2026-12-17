from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import unittest

from intelligence.core import Match
from intelligence.prospective import Fixture, predict, evaluate
from intelligence.integrity import holm, wilson, sample_gate

AT = datetime(2026, 12, 17, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


class ProspectiveTests(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixture("future","A","B",AT+timedelta(days=2))
        self.known = Match("known","A","B",AT-timedelta(days=2),AT-timedelta(days=1),0,1)

    def test_future_and_exact_timestamp_outcomes_excluded(self):
        blocked = Match("not-yet","A","B",AT-timedelta(days=1),AT,8,0)
        record = predict([self.fixture],[self.known,blocked],AT,AT-timedelta(days=30),{})
        self.assertEqual(record["training_matches"],1)
        self.assertIsNone(record["games"][0]["selection"])
        self.assertEqual(record,predict([self.fixture],[self.known],AT,AT-timedelta(days=30),{}))
        with self.assertRaises(ValueError):
            predict([self.fixture],[self.known],self.fixture.kickoff,AT-timedelta(days=30),{})

    def test_archive_includes_abstentions_and_scores_separately(self):
        forecast = predict([self.fixture],[self.known],AT,AT-timedelta(days=30),{})
        m = Match("future","A","B",self.fixture.kickoff,self.fixture.kickoff+timedelta(hours=2),1,0)
        self.assertEqual(evaluate(forecast,[m],m.cutoff)["resolved"],0)
        score=evaluate(forecast,[m],m.available_at)
        self.assertEqual((score["resolved"],score["coverage"],score["selected_resolved"]),(1,0,0))
        self.assertIsNotNone(score["log_loss_all_resolved"])
        self.assertIsNone(score["selective_accuracy"])
        self.assertFalse(sample_gate(score,min_resolved=100,min_selected=50))
        forecast["games"][0]["selection"]="casa"
        with self.assertRaises(ValueError):
            evaluate(forecast,[m],m.available_at)

    def test_published_snapshot(self):
        d=json.loads((ROOT/"data/forecast-2026-27-j15.json").read_text())
        self.assertEqual((d["current_season_matches"],len(d["games"])),(125,9))
        r=evaluate(d,[],datetime.fromisoformat(d["issued_at"]))
        self.assertEqual(r["coverage"],5/9)
        self.assertEqual(r["resolved"],0)
        for g in d["games"]:
            self.assertAlmostEqual(sum(g["probabilities"]["1x2"].values()),1)


class IntegrityTests(unittest.TestCase):
    def test_holm_unsorted(self):
        self.assertEqual(holm([.03,.01,.04]), [.06,.03,.06])
        with self.assertRaises(ValueError):
            holm([float("nan")])

    def test_wilson_and_sample_gate(self):
        self.assertIsNone(wilson(0,0))
        self.assertLess(wilson(9,9)[0],.72)
        self.assertTrue(sample_gate({"resolved":140,"selected_resolved":70},min_resolved=100,min_selected=50))


if __name__=="__main__":
    unittest.main()
