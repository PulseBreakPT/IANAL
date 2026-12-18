from datetime import datetime, timedelta, timezone
import unittest

from intelligence.analogues import Analogues, MAX_SAMPLE
from intelligence.core import Match


START = datetime(2026, 1, 1, 13, tzinfo=timezone.utc)
QUERY = START + timedelta(days=210)
TEAMS = ("t-01", "t-02", "t-03", "t-04")
PAIRS = ((0, 1), (2, 3), (0, 2), (1, 3), (0, 3), (1, 2),
         (1, 0), (3, 2), (2, 0), (3, 1), (3, 0), (2, 1))
SCORES = ((1, 1), (2, 0), (0, 1), (3, 1), (2, 2), (1, 0), (0, 0))


def history(n=192):
    matches = []
    for i in range(n):
        hi, ai = PAIRS[i % len(PAIRS)]
        h, a = SCORES[i % len(SCORES)]
        start = START + timedelta(days=i)
        matches.append(Match(f"fixture-{i:03d}", TEAMS[hi], TEAMS[ai],
                             start, start + timedelta(hours=2), h, a))
    return matches


class AnaloguesTests(unittest.TestCase):
    def test_sufficient_sample_is_coherent_and_order_independent(self):
        rows = history()
        one = Analogues.from_history(rows).query(*TEAMS[:2], QUERY)
        two = Analogues.from_history(reversed(rows)).query(*TEAMS[:2], QUERY)
        self.assertEqual(one, two)
        self.assertIsNone(one["reason"])
        self.assertGreaterEqual(one["sample_count"], 30)
        self.assertLessEqual(one["sample_count"], MAX_SAMPLE)
        self.assertEqual(one["sample_count"], len(one["neighbours"]))
        self.assertAlmostEqual(sum(one["frequencies"]["1x2"].values()), 1)
        self.assertTrue(0 <= one["frequencies"]["over_2_5"] <= 1)
        self.assertTrue(0 <= one["frequencies"]["btts"] <= 1)
        distances = [r["distance"] for r in one["neighbours"]]
        self.assertEqual(distances, sorted(distances))

    def test_delayed_exact_and_future_labels_cannot_change_forecast(self):
        rows = history()
        cutoff = QUERY - timedelta(hours=4)
        one = Analogues.from_history(rows).query(*TEAMS[:2], QUERY, as_of=cutoff)
        late = [
            Match("unavailable-exact", *TEAMS[:2], cutoff - timedelta(days=20), cutoff, 41, 0),
            Match("delayed", *TEAMS[:2], cutoff - timedelta(days=10), cutoff + timedelta(seconds=1), 0, 49),
            Match("after-issuance", *TEAMS[:2], cutoff + timedelta(minutes=1), cutoff + timedelta(hours=2), 50, 0),
            Match("after-kickoff", *TEAMS[:2], QUERY + timedelta(minutes=1), QUERY + timedelta(hours=2), 0, 50),
        ]
        two = Analogues.from_history(rows + late).query(*TEAMS[:2], QUERY, as_of=cutoff)
        self.assertEqual(one, two)
        self.assertIsNone(two["reason"])

    def test_reference_features_do_not_use_a_prior_match_at_exact_availability(self):
        rows = history()
        sample = rows[40]
        blocker = Match("delayed-a", *TEAMS[:2], sample.cutoff - timedelta(hours=1),
                        sample.cutoff, 0, 40)
        plain = Analogues.from_history(rows)
        changed = Analogues.from_history([*rows, blocker])
        def reference(index, id_):
            return next(r.features for r in index._references if r.match.id == id_)
        self.assertEqual(reference(plain, sample.id), reference(changed, sample.id))
        self.assertNotEqual(reference(plain, rows[41].id), reference(changed, rows[41].id))

    def test_unseen_team_and_small_samples_abstain(self):
        index = Analogues.from_history(history(19))
        for teams, reason in [(TEAMS[:2], "insufficient_reference_history"),
                              (TEAMS[0], "insufficient_team_history")]:
            pair = teams if isinstance(teams, tuple) else (teams, "new-team")
            report = index.query(*pair, QUERY)
            self.assertEqual(report["reason"], reason)
            self.assertIsNone(report["frequencies"])

    def test_features_far_outside_history_abstain(self):
        rows = history()
        rows += [Match(f"outlier-{i}", "other-id-1", "other-id-2",
                       QUERY - timedelta(minutes=60 - 5 * i),
                       QUERY - timedelta(minutes=59 - 5 * i), 50, 0)
                 for i in range(3)]
        report = Analogues.from_history(rows).query("other-id-1", "other-id-2", QUERY)
        self.assertEqual(report["reason"], "insufficient_nearby_matches")

    def test_invalid_queries_and_duplicate_match_ids_fail(self):
        rows = history(4)
        with self.assertRaises(ValueError):
            Analogues.from_history(rows + rows[:1])
        index = Analogues.from_history(rows)
        with self.assertRaises(ValueError):
            index.query(*TEAMS[:2], QUERY, as_of=QUERY + timedelta(seconds=1))
        with self.assertRaises(ValueError):
            index.query(*TEAMS[:2], QUERY.replace(tzinfo=None))
        with self.assertRaises(ValueError):
            index.query(TEAMS[0], TEAMS[0], QUERY)


if __name__ == "__main__":
    unittest.main()
