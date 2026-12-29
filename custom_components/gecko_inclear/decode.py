"""Decode in.clear and heater values from the spa's raw status block.

Offsets come from geckolib 1.0.20: inclear-32k-cfg-2,
inclear-32k-log-3 and inyt-log-61.
"""

from __future__ import annotations

from dataclasses import dataclass

BLOCK_SIZE = 1024
PACK_INYT = 10
SPA_LOG_VERSION = 61
PACK_INCLEAR = 5
INCLEAR_CONFIG_LIB = 2
INCLEAR_STATUS_LIB = 3

# The part of the status block that belongs to in.clear
INCLEAR_START = 512
INCLEAR_LENGTH = 80

# Writable positions, and the values that POS_ACTION takes
POS_MAINTENANCE_LEVEL = 513
POS_BOOST_LEVEL = 514
POS_ACTION = 573
ACTION_BOOST_OFF = 3
ACTION_BOOST_ON = 4
ACTION_MEASURE_ON = 6

# The menu that in.clear shows while it measures the salt
MENU_DIAGNOSTIC = 12

SALT_OK = "ok"
SALT_LOW_WARNING = "low_warning"
SALT_LOW = "low"
SALT_HIGH_WARNING = "high_warning"
SALT_HIGH = "high"
SALT_STATES = [SALT_OK, SALT_LOW_WARNING, SALT_LOW, SALT_HIGH_WARNING, SALT_HIGH]


class UnsupportedSpaError(Exception):
    """The status block does not match the layout this decoder knows."""


@dataclass(frozen=True)
class SpaValues:
    """Values read from one status block."""

    inclear_on: bool
    salt: str
    maintenance_level: int
    boost_level: int
    boost_hours: float | None
    boost_remaining: int
    measuring: bool
    salt_raw: int
    cell_current: int
    inclear_flow: bool
    inclear_flow_error: bool
    supply_error: bool
    compatibility_error: bool
    heater_temp: float
    circulating: bool
    heater_flow: bool | None
    water_temp: float


def _word(block: bytes, pos: int) -> int:
    return block[pos] << 8 | block[pos + 1]


def _salt(errors: int) -> str:
    if errors & 0x02:
        return SALT_LOW
    if errors & 0x20:
        return SALT_HIGH
    if errors & 0x04:
        return SALT_LOW_WARNING
    if errors & 0x08:
        return SALT_HIGH_WARNING
    return SALT_OK


def decode(block: bytes) -> SpaValues:
    """Decode a status block, or raise UnsupportedSpaError."""
    if len(block) < BLOCK_SIZE:
        raise UnsupportedSpaError(f"status block is {len(block)} bytes")
    if block[289] != PACK_INYT or block[296] != SPA_LOG_VERSION:
        raise UnsupportedSpaError(
            f"spa pack type {block[289]}, log version {block[296]}"
        )
    if (block[579], block[585], block[586]) != (
        PACK_INCLEAR,
        INCLEAR_CONFIG_LIB,
        INCLEAR_STATUS_LIB,
    ):
        raise UnsupportedSpaError(
            f"in.clear type {block[579]}, config {block[585]}, status {block[586]}"
        )

    boost_level = block[514]
    circulating = bool(block[260] & 0x04)
    return SpaValues(
        inclear_on=block[512] == 1,
        salt=_salt(block[570]),
        maintenance_level=block[513],
        boost_level=boost_level,
        boost_hours=(
            _word(block, 519 + 2 * boost_level) * 6 / 60
            if 1 <= boost_level <= 8
            else None
        ),
        boost_remaining=_word(block, 550) << 16 | _word(block, 552),
        measuring=block[574] == MENU_DIAGNOSTIC,
        salt_raw=_word(block, 568),
        cell_current=_word(block, 564),
        inclear_flow=bool(block[545] & 0x01),
        inclear_flow_error=bool(block[570] & 0x40),
        supply_error=bool(block[570] & 0x01),
        compatibility_error=bool(block[570] & 0x80),
        heater_temp=round(_word(block, 317) / 18, 1),
        circulating=circulating,
        # The spa only detects flow while the heater is on
        heater_flow=bool(block[280] & 0x01) if block[260] & 0x20 else None,
        water_temp=round(_word(block, 277) / 18, 1),
    )
