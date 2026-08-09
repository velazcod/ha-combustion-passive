"""Binary sensors: low battery, overheating, and Gauge mounting."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, SIGNAL_NEW_DEVICE
from .entity import CombustionEntity

PROBE_BINARY = [
    ("low_battery", "Low battery", BinarySensorDeviceClass.BATTERY, "low_battery"),
    ("overheating", "Overheating", BinarySensorDeviceClass.HEAT, "overheating"),
]

GAUGE_BINARY = [
    *PROBE_BINARY,
    # `present` reflects physical mounting — off its mount the Gauge is
    # healthy but has no reading.
    ("mounted", "Mounted", None, "present"),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hub = hass.data[DOMAIN][entry.entry_id]

    @callback
    def _async_add_device(serial: str) -> None:
        descriptions = (
            PROBE_BINARY if hub.devices[serial]["kind"] == "probe" else GAUGE_BINARY
        )
        async_add_entities(
            CombustionBinarySensor(hub, serial, key, name, device_class, field)
            for key, name, device_class, field in descriptions
        )

    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_NEW_DEVICE, _async_add_device)
    )


class CombustionBinarySensor(CombustionEntity, BinarySensorEntity):
    def __init__(self, hub, serial, key, name, device_class, field) -> None:
        super().__init__(hub, serial)
        self._attr_unique_id = f"{serial}_{key}"
        self._attr_name = name
        self._attr_device_class = device_class
        self._field = field

    @property
    def is_on(self) -> bool | None:
        return self.device.get(self._field)
