import copy
import unittest

from intelligence.rolling_quality import validate


URL = "https://api.openligadb.de/getmatchdata/pl/2026"
OF = "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/pt.1.json"
PDF = "https://www.ligaportugal.pt/backoffice/assets/comunicado.pdf"


def edition():
    # 23:30 UTC is already the following calendar day in mainland Portugal.
    result = {
        "version": 1, "timezone": "Europe/Lisbon", "generated_at": "2026-07-18T23:30:00Z",
        "sources": [{"label": "Premier League · OpenLigaDB", "url": URL,
                     "licence": "https://www.openligadb.de/en/license", "state": "ok",
                     "fetched_at": "2026-07-18T23:00:00+00:00"}],
        "scorecard": {"resolved": 0, "accuracy": None, "brier": None},
        "days": [{"date": f"2026-07-{d}", "games": []} for d in range(19, 23)],
    }
    game = {"id": "en.1/ol/800", "competition": "Premier League", "home": "Tigers", "away": "United",
            "source_label": "OpenLigaDB", "source_url": URL, "status": "scheduled", "result": None,
            "kickoff": "2026-07-19T13:00:00+00:00", "issued_at": "2026-07-18T23:30:00+00:00",
            "probabilities": {"1x2": [490, 260, 250], "over_2_5": 450, "btts": 505},
            "details": {
                "over_1_5_milli": 758, "over_3_5_milli": 245,
                "double_chance_milli": [750, 740, 510], "alternative_outcome_milli": 510,
                "top_scores": [{"home": 1, "away": 1, "probability_milli": 125},
                               {"home": 1, "away": 0, "probability_milli": 110},
                               {"home": 2, "away": 1, "probability_milli": 85}],
            }}
    result["days"][0]["games"].append(game)
    result["days"][1]["games"].append({**game, "id": "pt.1/official/1", "competition": "Liga Portugal",
        "home": "Clube A", "away": "Clube B", "kickoff": "2026-07-20T19:00:00Z",
        "source_label": "Liga Portugal · comunicado da jornada", "source_url": PDF, "details": None})
    return result


class RollingQualityTests(unittest.TestCase):
    def bad(self, path, value):
        data = edition()
        target = data
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        with self.assertRaises(ValueError):
            validate(data)

    def test_valid_lisbon_dates_in_summer_and_frozen_fixture(self):
        self.assertIsNone(validate(edition()))

    def test_date_timezone_and_strict_utc(self):
        for value in ("2026-07-18T23:30:00", "2026-07-19T00:30:00+01:00", "2026-02-31T23:30:00Z"):
            self.bad(("generated_at",), value)
        self.bad(("timezone",), "UTC")
        self.bad(("days", 0, "date"), "2026-07-18")
        self.bad(("days", 2, "date"), "2026-07-23")
        self.bad(("days",), edition()["days"][:2])

    def test_unique_and_capped_games(self):
        self.bad(("days", 1, "games", 0, "id"), "en.1/ol/800")
        self.bad(("days", 2, "games"), [None] * 51)
        d = edition()
        g = copy.deepcopy(d["days"][0]["games"][0])
        g["id"] = "different source id"
        d["days"][0]["games"].append(g)
        with self.assertRaisesRegex(ValueError, "same teams"):
            validate(d)

    def test_exact_time_and_no_future_result(self):
        p = ("days", 0, "games", 0)
        self.bad(p + ("issued_at",), "2026-07-19T13:00:00Z")
        self.bad(p + ("issued_at",), "2026-07-18T23:30:01Z")
        self.bad(p + ("kickoff",), "2026-07-19T23:30:00Z")
        self.bad(p + ("result",), [1, 0])
        d = edition()
        d["days"][0]["games"][0].update(result=[1, 0], status="finished")
        with self.assertRaisesRegex(ValueError, "future"):
            validate(d)

    def test_post_kickoff_valid_result_uses_original_issuance(self):
        d = edition()
        d.update(generated_at="2026-07-19T15:00:00Z")
        d["days"][0]["games"][0].update(result=[1, 0], status="finished")
        validate(d)
        d["days"][0]["games"][0]["result"] = [True, 0]
        with self.assertRaises(ValueError):
            validate(d)

    def test_unknown_kickoff_may_list_a_fixture_without_forecast(self):
        d = edition()
        d["days"][0]["games"][0].update(kickoff=None, probabilities=None, details=None, issued_at=None)
        validate(d)
        d["days"][0]["games"][0]["issued_at"] = d["generated_at"]
        with self.assertRaises(ValueError):
            validate(d)

    def test_all_markets_and_archive_validated(self):
        p = ("days", 0, "games", 0)
        self.bad(p + ("probabilities", "1x2"), [490, 260, 249])
        self.bad(p + ("probabilities", "1x2"), [True, 0, 999])
        self.bad(p + ("probabilities", "over_2_5"), 1001)
        self.bad(p + ("details", "over_3_5_milli"), 451)
        self.bad(p + ("details", "over_1_5_milli"), 504)
        self.bad(p + ("details", "double_chance_milli"), [750, 740, 509])
        self.bad(p + ("details", "top_scores", 0, "probability_milli"), 410)
        self.bad(("days", 1, "games", 0, "probabilities", "btts"), -1)

    def test_source_links(self):
        p = ("days", 0, "games", 0, "source_url")
        for value in ("http://api.openligadb.de/getmatchdata/pl/2026",
                      "https://api.openligadb.de@untrusted.org/getmatchdata/pl/2026",
                      "https://raw.githubusercontent.com/untrusted/repo/main/2026-27/a.json",
                      "https://api.openligadb.de/getmatchdata/pl/2026?not=canonical",
                      "https://api.openligadb.de:443/getmatchdata/pl/2026",
                      "https://api.openligadb.de/getmatchdata/fr/2026"):
            self.bad(p, value)
        d = edition()
        d["days"][0]["games"][0]["source_url"] = OF
        d["sources"].append({"label": "OpenFootball", "url": OF, "state": "unavailable"})
        validate(d)
        self.bad(("sources", 0, "fetched_at"), "2026-07-18T23:31:00Z")

    def test_metrics_require_observations(self):
        self.bad(("scorecard", "accuracy"), .99)
        self.bad(("scorecard",), {"resolved": 10, "log_loss": float("nan")})
        self.bad(("scorecard",), {"resolved": 10, "brier": 2.01})
