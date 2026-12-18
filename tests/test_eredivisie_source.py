from datetime import datetime, timedelta, timezone
from unittest import TestCase

from intelligence import rolling as r
from test_rolling import fixture, history


class EredivisieSourceTests(TestCase):
    def test_namespace_replacement_and_no_duplicate_render(self):
        now=datetime(2026,12,18,12,tzinfo=timezone.utc)
        kickoff=now+timedelta(hours=7)
        league=next(x for x in r.LEAGUES if x[0]=="nl.1")
        self.assertEqual(league, ("nl.1","Eredivisie","Europe/Amsterdam","ERE"))
        def old_fetch(url):
            return {"matches":[{"date":"2026-12-18","time":"20:00","round":"Matchday 17","team1":"Home","team2":"Away"}]}
        old_edition, old=r.generate(now-timedelta(hours=1),leagues=(league[:3]+(None,),),fetch=old_fetch)
        self.assertEqual(len(old_edition["days"][0]["games"]),1)
        self.assertIsNone(old_edition["days"][0]["games"][0]["probabilities"])
        def fresh(url):
            self.assertEqual(url,f"{r.OL}/ERE/2026")
            return history()+[fixture(101,kickoff)]
        edition, ledger=r.generate(now,old,leagues=(league,),fetch=fresh)
        r.validate(edition)
        games=edition["days"][0]["games"]
        self.assertEqual(len(games),1)
        self.assertEqual(games[0]["id"],"nl.1/ol/101")
        self.assertEqual(sum(games[0]["probabilities"]["1x2"]),1000)
        self.assertEqual(ledger["entries"][games[0]["id"]]["first"]["issued_at"],r.timestamp(now))
        self.assertEqual(edition["sources"][0]["licence"],"https://www.openligadb.de/en/license")
