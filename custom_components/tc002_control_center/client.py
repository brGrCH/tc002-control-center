"""Small asynchronous client for the documented AWTRIX NG local API."""

from ipaddress import ip_address
import re

from aiohttp import BasicAuth, ClientError, ClientSession, ClientTimeout
from yarl import URL

from .const import MIN_FIRMWARE

HOSTNAME = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9.-]{0,251}[a-zA-Z0-9])?")
PREFIX = re.compile(r"[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*")
UID = re.compile(r"[a-f0-9]{12}")


class AwtrixError(Exception):
    """An AWTRIX connection, capability or command error."""

    def __init__(self, code: str, message: str, *, status: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


def clean_host(value: str) -> str:
    """Accept only an IP address or hostname, without a URL, path or port."""
    host = value.strip().removesuffix(".")
    try:
        return str(ip_address(host))
    except ValueError:
        if HOSTNAME.fullmatch(host):
            return host.lower()
    raise ValueError("invalid host")


class AwtrixClient:
    """Use the Home Assistant HTTP session without owning its lifecycle."""

    def __init__(self, session: ClientSession, host: str, username: str = "", password: str = "") -> None:
        self._session = session
        self._base = URL.build(scheme="http", host=clean_host(host))
        self._auth = BasicAuth(username, password, encoding="utf-8") if username else None

    @property
    def base_url(self) -> str:
        return str(self._base)

    async def request(self, method: str, path: str, payload: dict | bool | None = None) -> dict | list:
        """Return JSON or raise a classified exception."""
        try:
            async with self._session.request(
                method, self._base.with_path(f"/api/v1/{path}"), json=payload, auth=self._auth,
                timeout=ClientTimeout(total=4), allow_redirects=False,
            ) as reply:
                if reply.status in (401, 403):
                    raise AwtrixError("auth", "Die Uhr hat den Zugriff verweigert.", status=reply.status)
                try:
                    data = await reply.json()
                except (ValueError, ClientError) as err:
                    raise AwtrixError("protocol", "Die Uhr hat keine gültige JSON-Antwort gesendet.",
                                      status=reply.status) from err
                if reply.status >= 300 or (isinstance(data, dict) and data.get("ok") is False):
                    error = data.get("error", {}) if isinstance(data, dict) else {}
                    detail = error.get("message") if isinstance(error, dict) else None
                    raise AwtrixError("rejected", f"Befehl abgelehnt. {detail or f'HTTP {reply.status}'}",
                                      status=reply.status)
                if not isinstance(data, (dict, list)):
                    raise AwtrixError("protocol", "Unerwartete Antwort von der Uhr.", status=reply.status)
                if method != "GET":
                    acknowledged = isinstance(data, dict) and data.get("ok") is True
                    settings_echo = (method == "PATCH" and path == "settings" and isinstance(data, dict)
                                     and isinstance(payload, dict)
                                     and all(data.get(key) == value for key, value in payload.items()))
                    if not acknowledged and not settings_echo:
                        raise AwtrixError("protocol", "Die Uhr hat die Änderung nicht eindeutig bestätigt.",
                                          status=reply.status)
                return data
        except (TimeoutError, ClientError) as err:
            raise AwtrixError("offline", "Die Uhr ist über das lokale Netzwerk nicht erreichbar.") from err

    async def verify(self) -> dict:
        """Read identity, firmware and required capabilities without changing the clock."""
        device = await self.request("GET", "device")
        if (not isinstance(device, dict) or device.get("boardType") != "tc002"
                or not UID.fullmatch(str(device.get("uid", "")))):
            raise AwtrixError("wrong_device", "Das Gerät meldet sich nicht als Ulanzi TC002.")
        version = str(device.get("version", ""))
        matches = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:\+[a-zA-Z0-9.-]+)?", version)
        if not matches or tuple(map(int, matches.groups())) < MIN_FIRMWARE:
            raise AwtrixError("firmware", version or "unbekannt")
        capabilities = await self.request("GET", "capabilities")
        if not isinstance(capabilities, dict):
            raise AwtrixError("protocol", "Die Uhr meldet keine Gerätefähigkeiten.")
        display = capabilities.get("display") or {}
        if (not isinstance(display, dict) or (display.get("width"), display.get("height")) != (52, 16)
                or not capabilities.get("layouts")):
            raise AwtrixError("capabilities", "Die Uhr meldet kein 52 × 16-Display mit Layout-Unterstützung.")
        return device
