# Combustion (Passive BLE) for Home Assistant

Reads Combustion Inc. Predictive Thermometers and the Giant Grill Gauge
**passively**, from their BLE advertisements only. Built for setups where the
Bluetooth path is a passive-only ESPHome proxy (`bluetooth_proxy: active: false`).

- No GATT connections, ever — the MeatNet mesh is untouched and no
  connection slots are consumed.
- Uses Home Assistant's native Bluetooth API, so advertisements from
  passive proxies are received (integrations built on the bleak shim only
  hear connectable sources).
- Direct (type 1) and repeater-relayed (type 2) probe advertisements are
  merged by serial; the Gauge's 0.1 °C encoding is handled separately from
  the probes' 0.05 °C.
- Instant Read mode exposes T1 as "Instant read" and leaves the cooking
  sensors untouched, as only T1 is valid in that mode.
- Not provided (they are not advertised): prediction/ETA, food-safety, and
  alarm state.

## Entities

Per probe: core / surface / ambient temperature, instant read, low battery,
overheating, and T1–T8 (disabled by default). Per Gauge: temperature, low
battery, overheating, mounted.

## Install

HACS → Custom repositories → add this repo (type: Integration) → download →
restart HA. Devices are discovered automatically once Combustion
advertisements reach any HA Bluetooth source.
