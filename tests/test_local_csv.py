from datetime import datetime, timezone
from hashlib import sha256
import unittest

from intelligence.local_csv import load_snapshot, predict

ASOF = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)
HEADER = b"event_id,home_id,away_id,kickoff_utc,observed_utc,status,home_goals_90,away_goals_90\n"
RESULT = b"m1,Club-A,Club-B,2026-12-11T18:00+00:00,2026-12-11T21:00+00:00,played,2,1\n"
FUTURE = b"m2,Club-B,Club-A,2026-12-20T18:00+00:00,2026-12-18T10:00+00:00,scheduled,,\n"


def manifest(content, **override):
    rev = "a"*40
    return {"provider":"openfootball","source_url":f"https://raw.githubusercontent.com/openfootball/football.json/{rev}/2026-27/pt.1.json",
            "source_revision":rev,"licence":"CC0-1.0","competition":"pt.1", "season":"2026-27",
            "captured_at":"2026-12-18T11:00+00:00","csv_sha256":sha256(content).hexdigest(), **override}


class LicensedLocalCSVTests(unittest.TestCase):
    def test_namespace_and_pre_kickoff_snapshot(self):
        content = HEADER + RESULT + FUTURE
        snap = load_snapshot(content,manifest(content),ASOF)
        self.assertEqual(snap.history[0].id,"openfootball/pt.1/2026-27/m1")
        self.assertEqual(snap.history[0].outcome,"casa")
        self.assertEqual(snap.fixtures[0].id,"openfootball/pt.1/2026-27/m2")

    def test_openligadb_valid_api_and_raw_digest_declaration(self):
        content = HEADER + RESULT + FUTURE
        m = manifest(content,provider="openligadb",source_url="https://api.openligadb.de/getmatchdata/pl/2026",
                     source_revision="b"*64,licence="ODbL-1.0",competition="en.1")
        self.assertEqual(load_snapshot(content,m,ASOF).manifest,m)

    def test_reject_unapproved_source_mutated_bytes_and_future_capture(self):
        content = HEADER + RESULT + FUTURE
        for changes in ({"provider":"espn"},{"source_url":"https://evil.example/football.json"},
                        {"csv_sha256":"a"*64},{"captured_at":"2026-12-18T12:01+00:00"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                load_snapshot(content,manifest(content,**changes),ASOF)

    def test_reject_temporal_leakage_and_duplicate_identity(self):
        for content in (HEADER + RESULT + FUTURE + RESULT,
                        HEADER + RESULT + FUTURE.replace(b"18T10",b"18T13"),
                        HEADER + RESULT.replace(b"11T21",b"11T17") + FUTURE,
                        HEADER + RESULT + FUTURE.replace(b"20T18",b"17T18"),
                        HEADER + RESULT + FUTURE.replace(b",,",b",1,1")):
            with self.subTest(content=content), self.assertRaises(ValueError):
                load_snapshot(content,manifest(content),ASOF)

    def test_import_passes_to_real_offline_evaluator(self):
        rows = [f"h{day},Club-A,Club-B,2026-12-{day:02d}T18:00+00:00,2026-12-{day:02d}T22:00+00:00,played,2,1\n".encode() for day in range(10,17)]
        content = HEADER + b"".join(rows) + FUTURE
        s = load_snapshot(content,manifest(content),ASOF)
        p = predict(s.fixtures,s.history,ASOF,datetime(2026,8,1,tzinfo=timezone.utc),s.manifest)
        self.assertEqual(p["training_matches"],7)
        self.assertEqual(len(p["games"]),1)
        self.assertAlmostEqual(sum(p["games"][0]["probabilities"]["1x2"].values()),1)
