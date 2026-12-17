from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import unittest

from intelligence.core import Match, score_markets
from intelligence.dixon_coles import DixonColes, adjustment, markets, score_distribution
from intelligence.lab import build, verify_archive

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


def fixture(id_, day, h=1, a=1, delay=1, teams=("A", "B")):
    kickoff = START + timedelta(days=day)
    return Match(id_, *teams, kickoff, kickoff + timedelta(days=delay), h, a)


class DixonColesTests(unittest.TestCase):
    def test_rho_zero_matches_independent_poisson(self):
        actual = markets(score_distribution(1.7, .8, 0))
        expected = score_markets(1.7, .8)
        for key in actual["1x2"]:
            self.assertAlmostEqual(actual["1x2"][key], expected["1x2"][key], places=12)
        for key in ("over_2_5", "btts"):
            self.assertAlmostEqual(actual[key], expected[key], places=12)

    def test_tau_normalisation_and_market_coherence(self):
        d = score_distribution(1.4, .9, -.1)
        self.assertAlmostEqual(sum(p for _, _, p in d), 1)
        self.assertTrue(all(p >= 0 for _, _, p in d))
        self.assertGreater(markets(d)["1x2"]["empate"], score_markets(1.4, .9)["1x2"]["empate"])
        with self.assertRaises(ValueError):
            score_distribution(6, 6, .04)

    def test_gradient_tau(self):
        from math import exp
        eps = 1e-6
        for h, a in [(0, 0), (0, 1), (1, 0), (1, 1), (3, 2)]:
            v, dh, da, dr = adjustment(1.4, .9, h, a, -.1)
            for d, lam, mu, rho in [(dh, 1.4*exp(eps), .9, -.1),
                                    (da, 1.4, .9*exp(eps), -.1), (dr, 1.4, .9, -.1+eps)]:
                self.assertAlmostEqual((adjustment(lam, mu, h, a, rho)[0]-v)/eps, d, places=5)

    def test_fit_deterministic_with_unseen_team(self):
        history = [fixture(str(i), -i-2, 4, 0) for i in range(10)]
        m = DixonColes().fit(history, START)
        p = m.predict("A", "B")
        self.assertGreater(p["1x2"]["casa"], p["1x2"]["fora"])
        self.assertEqual(p, DixonColes().fit(reversed(history), START).predict("A", "B"))
        self.assertAlmostEqual(sum(m.predict("C", "D")["1x2"].values()), 1)
        with self.assertRaises(ValueError):
            DixonColes().fit([fixture("late", -1, delay=1)], START)


class ArchiveTests(unittest.TestCase):
    def test_late_result_excluded_and_outcome_does_not_change_snapshot(self):
        rows = [fixture("known", -2), fixture("equal-time", -1), fixture("predicted", 0)]
        a = build(rows, START, [])
        changed = build([*rows[:-1], fixture("predicted", 0, 4, 2)], START, [])
        s = a["archive"][0]["snapshot"]
        self.assertEqual(s["dixon_coles_training_matches"], 1)
        self.assertEqual(s["training_matches"], 1)
        self.assertEqual(a["root_digest"], changed["root_digest"])
        self.assertNotEqual(a["archive"][0]["result"], changed["archive"][0]["result"])
        s["away"] = "tampered"
        self.assertFalse(verify_archive(a["archive"], a["root_digest"]))

    def test_weekly_fits_and_complete_committed_archive(self):
        d = json.loads((ROOT / "data/lab-pt.json").read_text())
        self.assertEqual(d["mode"], "retrospective")
        self.assertTrue(verify_archive(d["archive"], d["root_digest"]))
        self.assertEqual(len(d["archive"]), 121)
        self.assertEqual(len({r["snapshot"]["event_id"] for r in d["archive"]}), 121)
        self.assertGreater(d["comparison"]["blocks"], 8)
        for model in d["reliability"].values():
            for bins in model.values():
                self.assertEqual(sum(b["n"] for b in bins), 121)
        weeks = {}
        for r in d["archive"]:
            s = r["snapshot"]
            self.assertEqual(weeks.setdefault(tuple(s["week"]), s["fit_at"]), s["fit_at"])
            self.assertLessEqual(s["fit_at"], s["cutoff"])


if __name__ == "__main__":
    unittest.main()
