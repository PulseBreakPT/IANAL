from hashlib import sha256
import unittest

from intelligence.lab import canonical
from intelligence.market_reference import compare_market


def record(**override):
    doc={"mode":"prospective","issued_at":"2026-12-18T16:00:00+00:00","games":[{
        "id":"bl1/234","home":"Club A","away":"Club B","kickoff":"2026-12-18T20:00:00+00:00",
        "probabilities":{"1x2":{"casa":0.55,"empate":0.24,"fora":0.21}}}], **override}
    return {**doc,"digest":sha256(canonical(doc)).hexdigest()}


def quote(**override):
    return {"event_id":"bl1/234","home":"Club A","away":"Club B","kickoff":"2026-12-18T21:00:00+01:00",
            "observed_at":"2026-12-18T15:40:00+00:00","captured_at":"2026-12-18T15:41:00+00:00",
            "provider":"Example","market_id":"A-123","source_url":"https://example.org/quote",
            "rights_reference":"synthetic test fixture","market":"1x2-90m","format":"decimal",
            "odds":{"casa":2.0,"empate":3.0,"fora":4.0}, **override}


class MarketReferenceTests(unittest.TestCase):
    def compare(self, market):
        return compare_market(record(),market,rights_confirmed=True)

    def test_reference_math_and_signed_delta(self):
        r=self.compare(quote())
        self.assertAlmostEqual(r["market_overround"],1/12)
        self.assertAlmostEqual(sum(r["market_reference_1x2"].values()),1)
        self.assertAlmostEqual(r["market_reference_1x2"]["casa"],6/13)
        self.assertAlmostEqual(r["model_minus_market_percentage_points"]["casa"],55-600/13)
        self.assertTrue(r["offline_only"])
        self.assertNotIn("recommendation",r)

    def test_wrong_fixture_and_rescheduled_kickoff_fail(self):
        for market in (quote(event_id="other"),quote(away="Club C"),quote(kickoff="2026-12-18T23:00:00+00:00")):
            with self.subTest(market=market), self.assertRaises(ValueError):
                self.compare(market)

    def test_rejects_late_source_and_hindsight(self):
        for market in (quote(captured_at="2026-12-18T16:01:00+00:00"),
                       quote(observed_at="2026-12-18T20:01:00+00:00",captured_at="2026-12-18T20:02:00+00:00"),
                       quote(observed_at="2026-12-18T15:42:00+00:00"),
                       quote(observed_at="2026-12-18T15:40:00")):
            with self.subTest(market=market), self.assertRaises(ValueError):
                self.compare(market)

    def test_invalid_unauthorized_tampered(self):
        for market in (quote(odds={"casa":2,"empate":3}),quote(odds={"casa":1,"empate":3,"fora":4}),
                       quote(odds={"casa":True,"empate":3,"fora":4}),quote(market="qualified"),quote(rights_reference="")):
            with self.subTest(market=market), self.assertRaises(ValueError):
                self.compare(market)
        with self.assertRaises(ValueError):
            compare_market(record(),quote())
        r=record()
        r["games"][0]["home"]="Modified"
        with self.assertRaises(ValueError):
            compare_market(r,quote(),rights_confirmed=True)
