"""Base entity for Combustion passive BLE devices."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, LABELS, signal_update


class CombustionEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, hub, serial: str) -> None:
        self.hub = hub
        self.serial = serial
        kind = hub.devices[serial]["kind"]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            name=LABELS.get(serial, f"Combustion {serial}"),
            manufacturer="Combustion Inc.",
            model="Predictive Thermometer" if kind == "probe" else "Giant Grill Gauge",
            serial_number=serial,
        )

    @property
    def device(self) -> dict:
        return self.hub.devices[self.serial]

    @property
    def available(self) -> bool:
        return self.hub.available(self.serial)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, signal_update(self.serial), self.async_write_ha_state
            )
        )
