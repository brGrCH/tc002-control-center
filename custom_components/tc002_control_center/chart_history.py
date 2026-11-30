"""Read and cache local Recorder data for TC002 charts."""

import asyncio
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
import logging
from time import monotonic

from homeassistant.components.recorder import get_instance, history
from homeassistant.util import dt as dt_util

from .charts import _finite_state, peak_states, sample_states

_CACHE_SECONDS = 60
_CACHE_LIMIT = 128
_LOGGER = logging.getLogger(__name__)


def _read_windows(hass, keys, end):
    maximum = max(key[1] for key in keys)
    midnight = dt_util.as_local(end).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    start = end - timedelta(minutes=maximum)
    if any(key[1] == 0 for key in keys):
        start = min(start, midnight)
    rows = history.get_significant_states(
        hass, start, end,
        list(dict.fromkeys(key[0] for key in keys)), no_attributes=True,
    )
    summaries = {}
    for key in keys:
        entity, window, *columns = key
        recorded = rows.get(entity, ())
        if window:
            values = (list(peak_states(recorded, end.timestamp(), window, columns[0])) if columns
                      else sample_states(recorded, end.timestamp(), window))
            summaries[key] = {"values": values}
            continue
        boundary = midnight.timestamp()
        previous = None
        values = []
        for row in recorded:
            value = _finite_state(row.state)
            if row.last_updated_timestamp < boundary:
                previous = value
            elif value is not None:
                values.append(value)
        if previous is not None:
            values.append(previous)
        summaries[entity, window] = {"min": min(values), "max": max(values)} if values else {}
    return summaries


class ChartHistory:
    """Bound and share Recorder reads between previews and published apps."""

    def __init__(self, hass):
        self._hass = hass
        self._lock = asyncio.Lock()
        self._cache = OrderedDict()

    async def async_series(self, keys):
        if not keys:
            return {}
        async with self._lock:
            now = monotonic()
            missing = [key for key in keys if key not in self._cache or self._cache[key][0] <= now]
            if missing:
                await self._async_populate(missing)
            result = {}
            for key in keys:
                self._cache.move_to_end(key)
                result[key] = self._cache[key][1]
            while len(self._cache) > _CACHE_LIMIT:
                self._cache.popitem(last=False)
            return result

    async def _async_populate(self, keys):
        status = "ready"
        values = {}
        try:
            recorder = get_instance(self._hass)
        except KeyError:
            status = "no_recorder"
        else:
            try:
                async with asyncio.timeout(5):
                    values = await recorder.async_add_executor_job(_read_windows, self._hass, keys, datetime.now(timezone.utc))
            except Exception:
                status = "unavailable"
                _LOGGER.debug("Could not query Recorder for TC002 charts", exc_info=True)
        expiry = monotonic() + (_CACHE_SECONDS if status in ("ready", "no_recorder") else 15)
        for key in keys:
            data = values.get(key, {})
            series = data.get("values", [])
            has_values = "min" in data or any(value is not None for value in series)
            self._cache[key] = (expiry, {
                "status": status if status != "ready" or has_values else "empty",
                **data, "values": series if has_values else [],
            })
