"""Structured readings that use Home Assistant actions."""
import asyncio
from datetime import datetime, timedelta, timezone
import math
import re
from time import monotonic

from homeassistant.util import dt as dt_util

_FORECAST = re.compile(r"tc002_forecast_(time|temperature|rain)_([0-2])")
_CALENDAR = {"tc002_calendar_summary", "tc002_calendar_remaining"}


def supports(entity, attribute):
    return (bool(_FORECAST.fullmatch(attribute)) and entity.startswith("weather.")
            or attribute in _CALENDAR and entity.startswith("calendar."))


class AppData:
    """Read hourly forecasts and calendar events once per source per update period."""

    def __init__(self, hass):
        self.hass = hass
        self._cache = {}
        self._lock = asyncio.Lock()

    async def async_values(self, keys):
        result = {}
        if not keys:
            return result
        entities = sorted({entity for entity, _ in keys})
        async with self._lock:
            values = await asyncio.gather(*(self._get_source(entity) for entity in entities))
        sources = dict(zip(entities, values, strict=True))
        for entity, attribute in keys:
            result[entity, attribute] = sources[entity].get(attribute)
        return result

    async def _get_source(self, entity):
        now = monotonic()
        if (cached := self._cache.get(entity)) and cached[0] > now:
            return cached[1]
        value = {}
        if self.hass.states.get(entity) is not None:
            try:
                async with asyncio.timeout(4):
                    value = await self._fetch(entity)
            except Exception:
                # Providers can fail independently; an unavailable source renders a dash.
                pass
        if len(self._cache) >= 64:
            self._cache = {key: entry for key, entry in self._cache.items() if entry[0] > now}
            if len(self._cache) >= 64:
                self._cache.pop(next(iter(self._cache)))
        self._cache[entity] = (now + (180 if value and entity.startswith("weather.") else 60), value)
        return value

    async def _fetch(self, entity):
        if entity.startswith("weather."):
            response = await self.hass.services.async_call(
                "weather", "get_forecasts", {"entity_id": entity, "type": "hourly"}, blocking=True, return_response=True,
            )
            state = self.hass.states.get(entity)
            forecasts = response.get(entity, {}).get("forecast", [])
            unit = str(state.attributes.get("temperature_unit", "")) if state else ""
            values = {}
            for index, forecast in enumerate(forecasts[:3]):
                when = _as_local(forecast.get("datetime"))
                if when:
                    values[f"tc002_forecast_time_{index}"] = (when.strftime("%H:%M"), "")
                for key, field, suffix in (("temperature", "temperature", unit), ("rain", "precipitation_probability", "%")):
                    if isinstance(reading := forecast.get(field), (int, float)) and math.isfinite(reading):
                        values[f"tc002_forecast_{key}_{index}"] = (str(reading), suffix)
            return values
        now = dt_util.as_local(datetime.now(timezone.utc))
        response = await self.hass.services.async_call(
            "calendar", "get_events", {"entity_id": entity, "duration": {"days": 60}}, blocking=True, return_response=True,
        )
        candidates = []
        for event in response.get(entity, {}).get("events", []):
            raw = event.get("start")
            start = _as_local(raw)
            all_day = isinstance(raw, str) and len(raw) == 10
            if start and (start.date() >= now.date() if all_day else start.timestamp() >= now.timestamp()):
                candidates.append((start, all_day, str(event.get("summary") or "")[:240]))
        if not candidates:
            return {}
        start, all_day, title = min(candidates, key=lambda item: item[0].timestamp())
        if all_day:
            days = (start.date() - now.date()).days
            language = getattr(getattr(self.hass, "config", None), "language", "en") or "en"
            labels = ("HEUTE", "MORGEN") if language.split("-")[0] == "de" else ("TODAY", "TOMORROW")
            remaining, unit = (labels[days], "") if days < 2 else (days, "d")
        else:
            hours = math.ceil((start.timestamp() - now.timestamp()) / 3600)
            remaining, unit = (hours, "h") if hours < 48 else (math.ceil(hours / 24), "d")
        return {"tc002_calendar_summary": (title, ""), "tc002_calendar_remaining": (str(remaining), unit)}


def _as_local(raw):
    if not isinstance(raw, str):
        return None
    try:
        date = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if date.tzinfo is None:
        return date.replace(tzinfo=dt_util.as_local(datetime.now(timezone.utc)).tzinfo)
    return dt_util.as_local(date)
