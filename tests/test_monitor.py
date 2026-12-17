from datetime import datetime, timedelta, timezone
from hashlib import sha256
import unittest
from intelligence.lab import canonical
from intelligence.monitor import monitor

class MonitorTests(unittest.TestCase):
    def test_resolved_only_after_available_and_reschedule_is_not_scored(self):
        at=datetime(2026,12,19,15,tzinfo=timezone.utc)
        record={"issued_at":(at-timedelta(days=2)).isoformat(),"games":[
            {"id":"pl/1","league":"pl","kickoff_source_utc":at.isoformat(),"teams":["Home","Away"],
             "selection":None,"1x2_milli":[400,400,200]}]}
        record["digest"]=sha256(canonical(record)).hexdigest()
        result={"matchID":1,"matchDateTimeUTC":at.isoformat(),"team1":{"teamId":1,"teamName":"Home"},
                "team2":{"teamId":2,"teamName":"Away"},"matchIsFinished":True,
                "matchResults":[{"resultTypeKind":"After90Minutes","pointsTeam1":1,"pointsTeam2":1}]}
        self.assertEqual(monitor(record,{"pl":[result]},at+timedelta(days=1))["resolved"],0)
        checked=monitor(record,{"pl":[result]},at+timedelta(days=3))
        self.assertEqual((checked["resolved"],checked["selected_resolved"]),(1,0))
        self.assertIsNone(checked["selective_accuracy"])
        self.assertIsNotNone(checked["log_loss"])
        result["matchDateTimeUTC"]=(at+timedelta(hours=1)).isoformat()
        changed=monitor(record,{"pl":[result]},at+timedelta(days=3))
        self.assertEqual(changed["games"][0]["status"],"changed_identity_or_kickoff")
        self.assertEqual(changed["resolved"],0)
