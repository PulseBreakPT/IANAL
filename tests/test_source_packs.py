from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

from intelligence.source_packs import PackObservation, audit_pack, portuguese_club_aliases, resolve_club

AS_OF = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]
def audit(rows, repo="openfootball/europe", **kw):
    return audit_pack(repo, "a"*40, b"pinned fixture bytes", AS_OF, AS_OF, rows, **kw)


class SourcePackTests(unittest.TestCase):
    def test_pinned_portuguese_dictionary(self):
        aliases = portuguese_club_aliases((ROOT/"data/openfootball-pt-clubs.txt").read_text())
        self.assertEqual(resolve_club("Sport Lisboa e Benfica", aliases), "SL Benfica")
        self.assertEqual(resolve_club("Benfica B", aliases), "SL Benfica B")
        self.assertEqual(resolve_club("Futebol Clube do Porto", aliases), "FC Porto")
        self.assertIsNone(resolve_club("Belenenses SAD", aliases))
        self.assertIsNone(resolve_club("Manchester City", aliases))

    def test_collisions_are_abstentions(self):
        aliases = portuguese_club_aliases("Clube A\n| Clube Comum\nClube B\n| Clúbe Comum\n")
        self.assertIsNone(resolve_club("clube comum", aliases))

    def test_requires_result_and_independent_future_confirmation(self):
        rows = [PackObservation("completed", AS_OF-timedelta(days=2), AS_OF-timedelta(days=1)),
                PackObservation("next", AS_OF+timedelta(days=1)), PackObservation("no-time", None)]
        self.assertFalse(audit(rows)["accepted_for_review"])
        result = audit(rows, verified_ids={"next", "no-time"})
        self.assertTrue(result["accepted_for_review"])
        self.assertEqual(result["eligible_ids"], ["next"])
        self.assertTrue(result["review_only"])

    def test_rejects_restricted_stale_duplicate_and_future_results(self):
        rows = [PackObservation("previous", AS_OF-timedelta(days=20), AS_OF-timedelta(days=19)),
                PackObservation("next", AS_OF+timedelta(days=1)),
                PackObservation("next", AS_OF+timedelta(days=2), AS_OF+timedelta(days=2,hours=2))]
        result = audit(rows, repo="oladeeayo/open-matchday", verified_ids={"next"})
        self.assertFalse(result["accepted_for_review"])
        self.assertEqual(result["eligible_ids"], [])
        self.assertEqual(len(result["reasons"]), 4)
