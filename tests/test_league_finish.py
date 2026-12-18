from collections import Counter
import json
import unittest

from intelligence.league_finish import simulate

CAPTURE = "2026-12-18T10:35:00+00:00"


def fixtures():
    rows = []
    for h in range(1,19):
        for a in range(1,19):
            if h == a:
                continue
            done = (h + a) % 4 != 0
            rows.append({"matchID":len(rows)+1,
                         "matchIsFinished":done,
                         "matchDateTimeUTC":("2026-12-15T17:00:00Z" if done else "2027-01-15T17:00:00Z"),
                         "team1":{"teamId":h,"teamName":str(h)},
                         "team2":{"teamId":a,"teamName":str(a)},
                         "matchResults":[{"resultTypeKind":"After90Minutes","pointsTeam1":h%4,"pointsTeam2":a%3}] if done else []})
    return rows


def run(rows, capture=CAPTURE, seed=13):
    return simulate(json.dumps(rows).encode(), "bl1", 2026, capture, CAPTURE, trials=100, seed=seed)


class LeagueFinishTests(unittest.TestCase):
    def test_seed_and_conservation(self):
        rows = fixtures()
        out = run(rows)
        self.assertEqual(out,run(rows))
        self.assertNotEqual(out["teams"],run(rows,seed=17)["teams"])
        self.assertEqual(out["mode"],"research_only")
        self.assertEqual(out["completed"]+out["remaining"],306)
        table = [t["position_counts"] for t in out["teams"]]
        self.assertTrue(all(sum(r)==100 for r in table))
        self.assertTrue(all(sum(c)==100 for c in zip(*table)))

    def test_incomplete_or_duplicate_pairs_refused(self):
        rows = fixtures()
        with self.assertRaises(ValueError):
            run(rows[:-1])
        rows[-1]["team1"] = rows[0]["team1"]
        rows[-1]["team2"] = rows[0]["team2"]
        with self.assertRaises(ValueError):
            run(rows)

    def test_point_in_time_guard(self):
        rows = fixtures()
        with self.assertRaises(ValueError):
            run(rows,capture="2026-12-18T11:35:00+00:00")
        next(r for r in rows if r["matchIsFinished"])["matchDateTimeUTC"] = "2026-12-18T10:33:00Z"
        with self.assertRaises(ValueError):
            run(rows)

    def test_missing_regulation_score_and_stale_fixture_refused(self):
        rows = fixtures()
        next(r for r in rows if r["matchIsFinished"])["matchResults"] = []
        with self.assertRaises(ValueError):
            run(rows)
        rows = fixtures()
        next(r for r in rows if not r["matchIsFinished"])["matchDateTimeUTC"] = "2026-12-16T17:00:00Z"
        with self.assertRaises(ValueError):
            run(rows)
