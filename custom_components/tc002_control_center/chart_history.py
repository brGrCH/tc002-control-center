"""Read and cache local Recorder data for TC002 charts."""

import asyncio
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
import logging
from time import monotonic

from homeassistant.components.recorder import get_instance, history

from .charts import sample_states

_CACHE_SECONDS = 60
_CACHE_LIMIT = 128
_LOGGER = logging.getLogger(__name__)


def _read_windows(hass, keys, end):
    maximum = max(window for _, window in keys)
    rows = history.get_significant_states(
        hass, end - timedelta(minutes=maximum), end,
        list(dict.fromkeys(entity for entity, _ in keys)), no_attributes=True,
    )
    return {key: sample_states(rows.get(key[0], ()), end.timestamp(), key[1]) for key in keys}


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
            series = values.get(key, [])
            has_values = any(value is not None for value in series)
            self._cache[key] = (expiry, {
                "status": status if status != "ready" or has_values else "empty",
                "values": series if has_values else [],
            })
