"""Decoders for Combustion Inc. manufacturer-specific advertisement payloads.

Ported from Grill-Tools tools/combustion_scan.py, which was verified against
the live fleet (4 probes, 4 Boosters, Gauge, Display) on 2026-07-27.

Payload offsets assume the 2-byte company ID has already been stripped
(bleak/HA deliver manufacturer data that way), so every offset is 2 lower
than the vendor spec tables. Advertisements are 24 bytes, not the 25 the
spec implies — always length-check before indexing.
"""

from __future__ import annotations

MODES = {0: "Normal", 1: "InstantRead", 2: "Reserved", 3: "Error"}


def _bits(data: bytes, offset: int, width: int) -> int:
    """Extract `width` bits starting at bit `offset`, LSB-first."""
    end_byte = (offset + width + 7) // 8
    chunk = data[offset // 8 : end_byte]
    return (int.from_bytes(chunk, "little") >> (offset % 8)) & ((1 << width) - 1)


def _probe_temps(raw13: bytes) -> list[float]:
    """8 thermistors, 13 bits each, temp_C = raw * 0.05 - 20."""
    return [round(_bits(raw13, i * 13, 13) * 0.05 - 20, 2) for i in range(8)]


def parse_probe(d: bytes) -> dict | None:
    """Product types 1 (direct) and 2 (relayed) share this layout.

    Returns None for the serial-0 placeholder a repeater advertises for an
    empty charger slot.
    """
    serial = int.from_bytes(d[1:5], "little")
    if serial == 0:
        return None

    temps = _probe_temps(d[5:18])

    mode_id = d[18]
    mode = MODES.get(mode_id & 0x03, "?")
    probe_id = ((mode_id >> 5) & 0x07) + 1

    batt_vs = d[19]
    low_battery = bool(batt_vs & 0x01)
    vs = (batt_vs >> 1) & 0x7F
    core_idx = vs & 0x07  # T1-T6
    surface_idx = (vs >> 3) & 0x03  # T4-T7
    ambient_idx = (vs >> 5) & 0x03  # T5-T8

    overheat_mask = d[21] if len(d) > 21 else 0

    return {
        "kind": "probe",
        "serial": f"{serial:08X}",
        "mode": mode,
        "probe_id": probe_id,
        "low_battery": low_battery,
        "temps_c": temps,
        "core_c": temps[core_idx] if core_idx < 6 else None,
        "surface_c": temps[surface_idx + 3] if surface_idx < 4 else None,
        "ambient_c": temps[ambient_idx + 4] if ambient_idx < 4 else None,
        "overheating": bool(overheat_mask),
    }


def parse_gauge(d: bytes) -> dict:
    """Product type 3. 0.1 degC steps — NOT the probe's 0.05 encoding."""
    serial = d[1:11].decode("ascii", "replace").rstrip("\x00").strip()
    raw = int.from_bytes(d[11:13], "little") & 0x1FFF
    flags = d[13]
    present = bool(flags & 0x01)
    return {
        "kind": "gauge",
        "serial": serial,
        # `present` reflects physical mounting; raw 0 with no sensor is -20 C,
        # never a real reading.
        "temp_c": round(raw * 0.1 - 20, 1) if raw and present else None,
        "present": present,
        "overheating": bool(flags & 0x02),
        "low_battery": bool(flags & 0x04),
    }


def parse_advertisement(payload: bytes) -> dict | None:
    """Decode one manufacturer-data payload; None if not usable."""
    if not payload:
        return None
    ptype = payload[0]
    if ptype in (1, 2) and len(payload) >= 20:
        return parse_probe(payload)
    if ptype == 3 and len(payload) >= 14:
        return parse_gauge(payload)
    # Types 4/5 (Display/Booster) carry no temperature data; the Booster's
    # relayed probe data arrives as type 2 and is handled above.
    return None
