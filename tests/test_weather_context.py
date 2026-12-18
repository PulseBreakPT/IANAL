from datetime import datetime, timedelta, timezone
import json
import unittest

from intelligence.weather_context import WeatherContext

class WeatherTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)
        self.kickoff = self.now + timedelta(hours=4, minutes=30)
        self.calls = []
        self.data = dict(utc_offset_seconds=0,
            hourly_units={"temperature_2m":"°C", "precipitation_probability":"%", "wind_speed_10m":"km/h"},
            hourly=dict(time=[int(self.kickoff.replace(minute=0).timestamp())],
                        temperature_2m=[12], precipitation_probability=[30], wind_speed_10m=[20]))
    def get(self, url):
        self.calls.append(url)
        return json.dumps(self.data).encode()
    def adapter(self, declaration=True):
        return WeatherContext(noncommercial=declaration, get=self.get, clock=lambda:self.now)
    def test_explicit_opt_in(self):
        for opt in (False, None, "true", 1):
            self.assertIsNone(self.adapter(opt).at_venue(37, -8, self.kickoff))
        self.assertEqual(self.calls, [])
    def test_evidence_cache_and_expiry(self):
        adapter = self.adapter()
        first = adapter.at_venue(37, -8, self.kickoff)
        self.assertEqual(first["model_run_at_utc"], None)
        self.assertEqual(first["forecast_vintage_utc"], self.now.isoformat())
        self.assertEqual(first["valid_at_utc"], self.kickoff.replace(minute=0).isoformat())
        self.assertEqual(first["precipitation_probability"], 30)
        first["temperature_2m"] = 25
        self.assertEqual(adapter.at_venue(37, -8, self.kickoff)["temperature_2m"], 12)
        self.assertEqual(len(self.calls), 1)
        self.now += timedelta(hours=1)
        self.assertNotEqual(first["forecast_vintage_utc"], adapter.at_venue(37, -8, self.kickoff)["forecast_vintage_utc"])
        self.assertEqual(len(self.calls), 2)
    def test_outside_window(self):
        adapter = self.adapter()
        for when in (self.now, self.now + timedelta(hours=73)):
            self.assertIsNone(adapter.at_venue(37, -8, when))
        self.assertEqual(self.calls, [])
    def test_bad_provider_data_caches_miss(self):
        self.data["hourly"]["precipitation_probability"] = [101]
        adapter = self.adapter()
        self.assertIsNone(adapter.at_venue(37, -8, self.kickoff))
        self.assertIsNone(adapter.at_venue(37, -8, self.kickoff))
        self.assertEqual(len(self.calls), 1)
