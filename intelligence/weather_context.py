"""Opt-in Open-Meteo venue context; no production model integration."""
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from math import isfinite
from urllib.parse import urlencode
from urllib.request import urlopen

TERMS = "https://open-meteo.com/en/terms"
SOURCE = "https://open-meteo.com/"
ENDPOINT = "https://api.open-meteo.com/v1/forecast"
FIELDS = {"temperature_2m": "°C", "precipitation_probability": "%",
          "wind_speed_10m": "km/h"}
TTL = timedelta(minutes=60)
BODY_LIMIT = 128 * 1024


def _get(url):
    with urlopen(url, timeout=8) as response:
        return response.read(BODY_LIMIT + 1)


class WeatherContext:
    """Bounded process-local cache; use one instance, serially, per process."""
    def __init__(self, *, noncommercial=False, get=_get,
                 clock=lambda: datetime.now(timezone.utc)):
        self.enabled = noncommercial is True
        self._get, self._clock = get, clock
        self._cache = OrderedDict()

    def at_venue(self, latitude, longitude, kickoff):
        """Return point-in-time evidence or None, never a forecast of the score."""
        if not self.enabled:
            return None
        if any(type(x) not in (int, float) or not isfinite(x) or abs(x) > limit
               for x, limit in ((latitude, 90), (longitude, 180))):
            raise ValueError("Invalid venue coordinates")
        if not isinstance(kickoff, datetime) or kickoff.utcoffset() is None:
            raise ValueError("Kickoff must be timezone aware")
        kickoff = kickoff.astimezone(timezone.utc)
        now = self._clock().astimezone(timezone.utc)
        if not now < kickoff <= now + timedelta(hours=72):
            return None
        hour = kickoff.replace(minute=0, second=0, microsecond=0)
        coordinates = round(latitude, 3), round(longitude, 3)
        key = (*coordinates, hour)
        if key in self._cache:
            observed, result = self._cache[key]
            if timedelta(0) <= now - observed < TTL:
                self._cache.move_to_end(key)
                return None if result is None else dict(result)
            del self._cache[key]
        day = hour.date().isoformat()
        query = urlencode(dict(latitude=coordinates[0], longitude=coordinates[1],
                              hourly=",".join(FIELDS), timeformat="unixtime",
                              timezone="UTC", start_date=day, end_date=day,
                              temperature_unit="celsius", wind_speed_unit="kmh"))
        url = ENDPOINT + "?" + query
        result = None
        try:
            raw = self._get(url)
            observed = self._clock().astimezone(timezone.utc)
            if len(raw) > BODY_LIMIT or not now <= observed < kickoff:
                raise ValueError("Response too large or received too late")
            obj = json.loads(raw)
            if obj["utc_offset_seconds"] != 0:
                raise ValueError("Unexpected UTC offset")
            hourly = obj["hourly"]
            times = hourly["time"]
            stamp = int(hour.timestamp())
            if times.count(stamp) != 1:
                raise ValueError("Missing or repeated validity hour")
            i = times.index(stamp)
            values = {}
            for field, unit in FIELDS.items():
                series = hourly[field]
                if len(series) != len(times) or obj["hourly_units"][field] != unit:
                    raise ValueError("Unexpected weather schema")
                x = series[i]
                if type(x) not in (float, int) or not isfinite(x):
                    raise ValueError("Weather field is unavailable")
                values[field] = x
            if (not 0 <= values["precipitation_probability"] <= 100
                    or values["wind_speed_10m"] < 0):
                raise ValueError("Invalid weather value")
            result = dict(values, valid_at_utc=hour.isoformat(),
                          forecast_vintage_utc=observed.isoformat(),
                          vintage_basis="retrieval_time_not_model_initialisation",
                          model_run_at_utc=None, source=SOURCE, source_url=url,
                          licence="CC BY 4.0", response_sha256=sha256(raw).hexdigest(),
                          attribution="Weather data: Open-Meteo (CC BY 4.0), selected and rounded location")
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
            observed = now
        self._cache[key] = (observed, result)
        if len(self._cache) > 256:
            self._cache.popitem(last=False)
        return None if result is None else dict(result)
