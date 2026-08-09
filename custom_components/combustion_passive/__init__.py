"""Combustion Inc. passive BLE integration.

Listens to advertisements through Home Assistant's native bluetooth API
(connectable=False), so a passive-only ESP32 proxy is sufficient. Never
connects, never writes — the mesh is untouched.
"""

from __future__ import annotations

import time
from datetime import timedelta

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval

from .const import (
    AVAILABILITY_TICK,
    AVAILABILITY_TIMEOUT,
    DOMAIN,
    SIGNAL_NEW_DEVICE,
    VENDOR_ID,
    signal_update,
)
from .parser import parse_advertisement

PLATFORMS = ["sensor", "binary_sensor"]


class CombustionHub:
    """Holds the latest decoded state per device serial."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.devices: dict[str, dict] = {}

    def age(self, serial: str) -> float:
        dev = self.devices.get(serial)
        if dev is None:
            return float("inf")
        return time.monotonic() - dev["last_seen"]

    def available(self, serial: str) -> bool:
        return self.age(serial) < AVAILABILITY_TIMEOUT

    @callback
    def async_on_advertisement(
        self,
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        payload = service_info.manufacturer_data.get(VENDOR_ID)
        if payload is None:
            return
        parsed = parse_advertisement(bytes(payload))
        if parsed is None:
            return

        serial = parsed.pop("serial")
        dev = self.devices.get(serial)
        is_new = dev is None
        if is_new:
            dev = self.devices[serial] = {"kind": parsed["kind"]}

        if parsed["kind"] == "probe" and parsed["mode"] == "InstantRead":
            # Instant Read invalidates T2-T8 and the virtual sensors; only
            # T1 is real. Keep the last Normal-mode values out of it.
            dev["mode"] = parsed["mode"]
            dev["low_battery"] = parsed["low_battery"]
            dev["overheating"] = parsed["overheating"]
            dev["instant_c"] = parsed["temps_c"][0]
        else:
            dev.update(parsed)
            if parsed["kind"] == "probe":
                dev["instant_c"] = None
        dev["last_seen"] = time.monotonic()

        if is_new:
            async_dispatcher_send(self.hass, SIGNAL_NEW_DEVICE, serial)
        else:
            async_dispatcher_send(self.hass, signal_update(serial))

    @callback
    def async_check_availability(self, _now) -> None:
        """Push a re-render so entities flip to unavailable when quiet."""
        for serial in self.devices:
            if AVAILABILITY_TIMEOUT <= self.age(serial) < (
                AVAILABILITY_TIMEOUT + 2 * AVAILABILITY_TICK
            ):
                async_dispatcher_send(self.hass, signal_update(serial))


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hub = CombustionHub(hass)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = hub

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Register the listener after platforms are ready so SIGNAL_NEW_DEVICE
    # always has a subscriber.
    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            hub.async_on_advertisement,
            {"manufacturer_id": VENDOR_ID, "connectable": False},
            bluetooth.BluetoothScanningMode.PASSIVE,
        )
    )
    entry.async_on_unload(
        async_track_time_interval(
            hass, hub.async_check_availability, timedelta(seconds=AVAILABILITY_TICK)
        )
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
