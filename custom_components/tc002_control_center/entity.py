"""Common Home Assistant entity metadata for the configured clock."""

from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN
from .localization import localize


def configure_entity(entity, runtime, key, label):
    uid = runtime.entry.data.get("uid") or runtime.entry.entry_id
    entity._attr_unique_id = f"{uid}-{key}"
    entity._attr_has_entity_name = True
    entity._attr_name = localize(label, runtime.hass.config.language)
    entity._attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, uid)}, name="Ulanzi TC002", manufacturer="Ulanzi", model="TC002",
        configuration_url=getattr(runtime.client, "base_url", None),
    )
