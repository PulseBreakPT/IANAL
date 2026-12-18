from copy import deepcopy
import json
from pathlib import Path
import unittest

from intelligence.core import CLASSES, score_markets
from intelligence.insights import (adjusted, build, confidence, fit_rates, hit, horizon_factor,
                                   market_probabilities, safest, tier)
from intelligence.lab import canonical

ROOT = Path(__file__).resolve().parents[1]
read = lambda name: json.loads((ROOT / "data" / name).read_bytes())


class InsightTests(unittest.TestCase):
    def test_rates_reproduce_published_markets(self):
        for home, away in [(1.7, .9), (.6, 2.4), (1.2, 1.2)]:
            m = score_markets(home, away)
            h, a, residual = fit_rates([m["1x2"][k] for k in CLASSES], m["over_2_5"], m["btts"])
            self.assertAlmostEqual(h, home, places=3)
            self.assertAlmostEqual(a, away, places=3)
            self.assertLess(residual, 1e-5)

    def test_markets_are_coherent(self):
        p = market_probabilities([.5, .3, .2], .55, .5, 1.6, 1.)
        for a, b in [("1X", "2"), ("X2", "1"), ("12", "X"), ("+1.5", "-1.5"),
                     ("+2.5", "-2.5"), ("+3.5", "-3.5"), ("btts", "no_btts")]:
            self.assertAlmostEqual(p[a] + p[b], 1)
        self.assertGreater(p["+1.5"], p["+3.5"])
        self.assertTrue(hit("1X", [1, 1]) and hit("-3.5", [2, 1]) and not hit("btts", [3, 0]))

    def test_shrinkage_never_adds_confidence(self):
        self.assertEqual(horizon_factor(3), 1)
        self.assertAlmostEqual(horizon_factor(21), .8)
        self.assertEqual(horizon_factor(400), .6)
        self.assertGreaterEqual(horizon_factor(10), horizon_factor(30))
        self.assertAlmostEqual(adjusted(.8, 1/3, 0), 1/3)
        full = {"horizonte": 1, "modelos": 1, "historico": 1}
        weak = {"horizonte": .7, "modelos": .8, "historico": .85}
        self.assertEqual(confidence([.7, .2, .1], full), ("casa", .7))
        self.assertLess(confidence([.7, .2, .1], weak)[1], .7)
        self.assertEqual([tier(.61), tier(.5), tier(.4)], ["alta", "media", "baixa"])
        markets = market_probabilities([.7, .2, .1], .5, .45, 2., .6)
        self.assertEqual(safest(markets, full)[0], "1X")

    def test_committed_layer_matches_frozen_edition(self):
        edition, portugal, lab = read("previsoes-299.json"), read("forecast-2026-27-j15.json"), read("lab-pt.json")
        layer = build(edition, portugal, lab)
        self.assertEqual(canonical(layer) + b"\n", (ROOT / "data/inteligencia-299.json").read_bytes())
        self.assertEqual(layer["source_digest"], edition["digest"])
        self.assertEqual(set(layer["games"]), {g["id"] for g in edition["games"]})
        chances = [layer["games"][i]["safest"]["p"] for i in layer["ranking"]]
        self.assertEqual(chances, sorted(chances, reverse=True))
        self.assertTrue(all(layer["games"][i]["days"] <= 21 for i in layer["ranking"]))
        for game in layer["games"].values():
            self.assertLess(game["fit_rms"], .002)
            self.assertLessEqual(game["confidence"]["p"], max(game["markets_milli"][k] for k in "1X2") / 1000 + 1e-3)
        v = layer["validation"]
        self.assertEqual(v["sample"], 121)
        self.assertEqual(sum(t["n"] for t in v["tiers"].values()), 121)
        self.assertGreater(v["tiers"]["alta"]["rate"], v["tiers"]["media"]["rate"])
        self.assertGreater(v["tiers"]["media"]["rate"], v["tiers"]["baixa"]["rate"])
        self.assertLess(v["models"]["consenso"]["log_loss"], v["models"]["poisson"]["log_loss"])
        for curve in v["coverage"].values():
            self.assertEqual([c["share"] for c in curve], [.1, .2, .3, .5, 1.])
            self.assertEqual(curve[-1]["n"], 121)
            self.assertGreaterEqual(curve[0]["rate"], curve[-1]["rate"])
        self.assertGreaterEqual(v["elite"]["rate"], v["safest"]["rate"])
        for game in layer["games"].values():
            self.assertEqual(game["safest"]["elite"], game["safest"]["p"] >= .9)
        for g in portugal["games"]:
            self.assertEqual(sum(layer["games"]["pt.1/" + g["id"]]["consensus"]["1x2_milli"]), 1000)

    def test_altered_edition_is_rejected(self):
        edition = deepcopy(read("previsoes-299.json"))
        edition["games"][0]["1x2_milli"] = [1000, 0, 0]
        with self.assertRaises(ValueError):
            build(edition, read("forecast-2026-27-j15.json"), read("lab-pt.json"))


if __name__ == "__main__":
    unittest.main()
