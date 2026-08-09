"""Temperature sensors for Combustion probes and the Gauge."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, SIGNAL_NEW_DEVICE
from .entity import CombustionEntity

# (key, name, value getter). Getters return degC or None.
PROBE_SENSORS = [
    ("core", "Core temperature", lambda d: d.get("core_c")),
    ("surface", "Surface temperature", lambda d: d.get("surface_c")),
    ("ambient", "Ambient temperature", lambda d: d.get("ambient_c")),
    ("instant", "Instant read", lambda d: d.get("instant_c")),
    *[
        (
            f"t{i + 1}",
            f"T{i + 1}",
            lambda d, i=i: d["temps_c"][i] if "temps_c" in d else None,
        )
        for i in range(8)
    ],
]

GAUGE_SENSORS = [
    ("temperature", "Temperature", lambda d: d.get("temp_c")),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hub = hass.data[DOMAIN][entry.entry_id]

    @callback
    def _async_add_device(serial: str) -> None:
        descriptions = (
            PROBE_SENSORS if hub.devices[serial]["kind"] == "probe" else GAUGE_SENSORS
        )
        async_add_entities(
            CombustionTemperature(hub, serial, key, name, getter)
            for key, name, getter in descriptions
        )

    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_NEW_DEVICE, _async_add_device)
    )


class CombustionTemperature(CombustionEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    def __init__(self, hub, serial, key, name, getter) -> None:
        super().__init__(hub, serial)
        self._attr_unique_id = f"{serial}_{key}"
        self._attr_name = name
        self._getter = getter
        # The 8 raw thermistors are detail most dashboards don't need.
        self._attr_entity_registry_enabled_default = key not in {
            f"t{i + 1}" for i in range(8)
        }

    @property
    def native_value(self) -> float | None:
        return self._getter(self.device)
