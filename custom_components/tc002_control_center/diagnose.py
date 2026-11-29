"""Track the independent clock connections and a small local incident history."""

from collections import deque
from datetime import datetime, timezone

from homeassistant.helpers.storage import Store

from .const import DOMAIN

HISTORY_LIMIT = 30
HTTP_ERRORS = {"offline", "auth", "wrong_device", "protocol"}


def _now():
    return datetime.now(timezone.utc).isoformat()


class ClockDiagnostics:
    def __init__(self, hass, entry_id):
        self._store = Store(hass, 1, f"{DOMAIN}.{entry_id}.diagnostics", private=True, atomic_writes=True)
        self._history = deque(maxlen=HISTORY_LIMIT)
        self._states = {"broker": "unknown", "clock_mqtt": "unknown", "http": "unknown"}
        self._recovered = set()
        self._last_sync = None
        self._last_check = None
        self._last_rejection = None
        self._restored_apps = 0
        self._changed = False

    async def async_start(self):
        saved = await self._store.async_load() or {}
        self._history.extend(saved.get("history", []))
        self._last_rejection = next((item for item in self._history if item["kind"] == "rejected"), None)

    def _storage_data(self):
        return {"history": list(self._history)}

    async def async_stop(self):
        if self._changed:
            await self._store.async_save(self._storage_data())

    def add_event(self, kind, **details):
        event = {"kind": kind, **details, "at": _now(), "count": 1}
        if self._history and kind == "rejected":
            previous = self._history[0]
            if all(previous.get(key) == item for key, item in {"kind": kind, **details}.items()):
                event["count"] += previous["count"]
                self._history.popleft()
        self._history.appendleft(event)
        if kind == "rejected":
            self._last_rejection = event
        self._changed = True
        self._store.async_delay_save(self._storage_data, 2)

    def observe(self, channel, status):
        previous = self._states[channel]
        self._states[channel] = status
        if channel == "http" and status != "unknown":
            self._last_check = _now()
        if previous == status or status == "unknown":
            return
        if status == "connected":
            if previous != "unknown":
                self.add_event("connected", channel=channel)
                self._recovered.add(channel)
        else:
            self._recovered.discard(channel)
            self.add_event("connection_issue", channel=channel, code=status)

    def command_error(self, operation, error):
        if error.code in HTTP_ERRORS:
            self.observe("http", error.code)
        if error.code in ("rejected", "auth", "partial"):
            self.add_event("rejected", operation=operation, code=error.code, detail=str(error)[:220], http_status=error.status)

    @property
    def recovery_pending(self):
        return bool(self._recovered)

    def record_restored(self, count):
        self._restored_apps += count

    def finish_sync(self, *, manual=False):
        self._last_sync = _now()
        if self._recovered or self._restored_apps or manual:
            self.add_event("reconciled", channels=sorted(self._recovered), restored=self._restored_apps, manual=manual)
            self._recovered.clear()
            self._restored_apps = 0

    def state(self):
        return {"connections": dict(self._states), "last_check": self._last_check, "last_sync": self._last_sync,
                "last_rejection": self._last_rejection, "history": list(self._history)}
