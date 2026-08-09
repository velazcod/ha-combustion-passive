"""Constants for the Combustion passive BLE integration."""

DOMAIN = "combustion_passive"

VENDOR_ID = 0x09C7  # Combustion Inc. (2503)

# A probe advertises several times per second (direct + relayed); the Gauge is
# direct-only at ~1/s. Well past this silence, the device is off or docked.
AVAILABILITY_TIMEOUT = 60  # seconds
AVAILABILITY_TICK = 30  # seconds between forced availability re-checks

SIGNAL_NEW_DEVICE = f"{DOMAIN}_new_device"


def signal_update(key: str) -> str:
    """Per-device dispatcher signal."""
    return f"{DOMAIN}_update_{key}"


# Our physical labels (docs/products/combustion-device-inventory.md). The
# Probe/Booster numbering is organisational, not protocol — labels only.
LABELS = {
    "1000CC77": "Probe 1",
    "1000CC79": "Probe 2",
    "1000CC7A": "Probe 3",
    "1000CC9D": "Probe 4",
    "G000000701": "Giant Grill Gauge",
}
