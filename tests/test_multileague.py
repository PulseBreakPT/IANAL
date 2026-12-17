from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import unittest

from intelligence.lab import canonical
from intelligence.openligadb import parse, _normalised_percent


class MultileagueTests(unittest.TestCase):
    def test_rounding_preserves_probability_mass_and_ties(self):
        self.assertEqual(_normalised_percent({"casa":1/3,"empate":1/3,"fora":1/3}),[334,333,333])

    def test_regulation_only_and_safety_of_unknown_status(self):
        example={"matchID":1,"matchDateTimeUTC":"2026-07-01T10:00:00Z",
                 "team1":{"teamId":1,"teamName":"Home"},"team2":{"teamId":2,"teamName":"Away"},
                 "matchIsFinished":True,"matchResults":[
                    {"resultTypeKind":"After90Minutes","pointsTeam1":1,"pointsTeam2":1},
                    {"resultTypeKind":"AfterPenalties","pointsTeam1":5,"pointsTeam2":3}]}
        _,_,r,finished=list(parse([example],"pl",2026))[0]
        self.assertEqual((r.outcome,finished),("empate",True))
        with self.assertRaises(ValueError):
            list(parse([example,example],"pl",2026))

    def test_release_integrity_scope_and_no_after_kickoff_editions(self):
        root=Path(__file__).resolve().parents[1]
        d=json.loads((root/"data/previsoes-299.json").read_bytes())
        games=d["games"]; issue=datetime.fromisoformat(d["issued_at"])
        self.assertEqual(299,len({g["id"] for g in games}))
        self.assertEqual(Counter(g["league"] for g in games),{"pl":100,"bl1":72,"bl3":64,"bl2":54,"pt.1":9})
        self.assertEqual(27,sum(g["selection"] is not None for g in games))
        dates=[datetime.fromisoformat(g["kickoff_source_utc"]) for g in games]
        self.assertEqual(dates,sorted(dates))
        for g, date in zip(games,dates):
            self.assertGreater(date,issue)
            self.assertEqual(sum(g["1x2_milli"]),1000)
            for p in [*g["1x2_milli"],g["over_2_5_milli"],g["btts_milli"]]:
                self.assertTrue(0<=p<=1000)
            if (date-issue).total_seconds()>21*86400:
                self.assertIsNone(g["selection"])
        digest=d.pop("digest")
        self.assertEqual(sha256(canonical(d)).hexdigest(),digest)


if __name__=="__main__":
    unittest.main()
