"""Reads in.clear through the Gecko integration, and changes it on request."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    GECKO_DOMAIN,
    REFRESH_SECONDS,
    SCAN_SECONDS,
    SETTLE_SECONDS,
    STALE_AFTER_SECONDS,
)
from .decode import (
    INCLEAR_CONFIG_LIB,
    INCLEAR_LENGTH,
    INCLEAR_START,
    INCLEAR_STATUS_LIB,
    PACK_INCLEAR,
    SpaValues,
    UnsupportedSpaError,
    decode,
)
from .schedule import (
    Place,
    Times,
    assign,
    default_places,
    fill_places,
    get_passes,
    next_times,
    overlap,
    times,
)

_LOGGER = logging.getLogger(__name__)

type InClearConfigEntry = ConfigEntry[InClearCoordinator]


@dataclass(frozen=True)
class SaltReading:
    """The latest measurement of the salt level."""

    level: float
    measured: datetime


@dataclass(frozen=True)
class PassPlace:
    """One numbered filtration pass."""

    item: Any | None
    next_times: Times | None


@dataclass(frozen=True)
class InClearData:
    """Everything the entities show."""

    spa: SpaValues
    spa_id: str
    filtration: list[str] | None
    economy: list[str] | None
    passes: tuple[Any, ...] | None
    places: tuple[PassPlace, ...]
    stale: bool
    salt: SaltReading | None


class InClearCoordinator(DataUpdateCoordinator[InClearData]):
    """Poll the Gecko integration's in-memory copy of the spa data."""

    config_entry: InClearConfigEntry

    def __init__(self, hass: HomeAssistant, entry: InClearConfigEntry) -> None:
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_SECONDS),
        )
        self._mismatch_since: float | None = None
        self._refreshed_at: float | None = None
        self._write_lock = asyncio.Lock()
        self._store: Store[dict[str, list[list[Any]]]] = Store(
            hass, 1, f"{DOMAIN}.{entry.entry_id}"
        )
        self._salt_store: Store[dict[str, Any]] = Store(
            hass, 1, f"{DOMAIN}.{entry.entry_id}.salt"
        )
        self._salt: SaltReading | None = None
        self._measuring_since: float | None = None
        # The passes of each Water Care mode
        self._places: dict[str, list[Place]] = {}
        self._saved: dict[str, list[list[Any]]] = {}

    async def _async_setup(self) -> None:
        """Load which pass is which."""
        for mode, places in (await self._store.async_load() or {}).items():
            self._places[mode] = fill_places(
                [Place(tuple(item), used) for item, used in places]
            )
        self._saved = self._stored()
        if (stored := await self._salt_store.async_load()) and (
            measured := dt_util.parse_datetime(stored["measured"])
        ):
            self._salt = SaltReading(stored["level"], measured)

    async def _async_follow_salt(self, spa: SpaValues) -> None:
        """Keep the latest salt level.

        The value only fits the gauge of the keypad while in.clear measures. The
        first one seen may be left over from before, so it is not used.
        """
        if not spa.measuring:
            self._measuring_since = None
            return
        now = time.monotonic()
        if self._measuring_since is None:
            self._measuring_since = now
            self.config_entry.async_on_unload(
                async_call_later(self.hass, SETTLE_SECONDS, self._async_look_again)
            )
        # The spa has been seen to report 65535 (0xFFFF) before the first real value
        if (
            now - self._measuring_since < SETTLE_SECONDS - 1
            or spa.salt_raw in (0, 0xFFFF)
        ):
            return
        self._salt = SaltReading(spa.salt_raw / 10, dt_util.utcnow())
        await self._salt_store.async_save(
            {
                "level": self._salt.level,
                "measured": self._salt.measured.isoformat(),
            }
        )

    async def _async_look_again(self, _now: datetime) -> None:
        await self.async_refresh()

    def _mode_places(self, water_care: Any) -> list[Place]:
        return self._places.setdefault(str(water_care.mode), default_places())

    def _place_passes(
        self, water_care: Any, passes: tuple[Any, ...] | None
    ) -> tuple[PassPlace, ...]:
        """Find out which pass is which."""
        if passes is None:
            return ()
        places = self._mode_places(water_care)
        found = assign(passes, places)
        return tuple(
            PassPlace(
                item, None if item is not None else next_times(index, places, passes)
            )
            for index, item in enumerate(found)
        )

    async def _async_save_places(self) -> None:
        """Save which pass is which, if that is news."""
        if (stored := self._stored()) != self._saved:
            await self._store.async_save(stored)
            self._saved = stored

    def _stored(self) -> dict[str, list[list[Any]]]:
        return {
            mode: [[list(place.times), place.used] for place in places]
            for mode, places in self._places.items()
        }

    def _manager(self) -> Any:
        """Get the Gecko spa manager with a ready spa."""
        for manager in self.hass.data.get(GECKO_DOMAIN, {}).values():
            facade = getattr(manager, "facade", None)
            if facade is not None and getattr(manager, "can_use_facade", False):
                return manager
        raise UpdateFailed("The Gecko integration has no spa connected")

    async def _async_update_data(self) -> InClearData:
        """Decode the current data."""
        manager = self._manager()
        try:
            facade = manager.facade
            if not facade.spa.is_responding_to_pings:
                raise UpdateFailed("The spa is not responding")
            if (
                self._refreshed_at is None
                or time.monotonic() - self._refreshed_at >= REFRESH_SECONDS
            ):
                await self._async_read_inclear(facade.spa)
                await facade.water_care.async_refresh_schedules()
            spa = decode(facade.spa.struct.status_block)
            await self._async_follow_salt(spa)
            filtration, economy = self._schedules(facade)
            passes = get_passes(facade.water_care)
            places = self._place_passes(facade.water_care, passes)
            await self._async_save_places()
            spa_id = str(manager.unique_id)
        except UnsupportedSpaError as err:
            raise UpdateFailed(f"Unknown spa data layout: {err}") from err
        except (AttributeError, TypeError) as err:
            raise UpdateFailed(f"Gecko integration has changed: {err}") from err

        return InClearData(
            spa=spa,
            spa_id=spa_id,
            filtration=filtration,
            economy=economy,
            passes=passes,
            places=places,
            stale=self._is_stale(spa.water_temp),
            salt=self._salt,
        )

    async def _async_read_inclear(self, spa: Any) -> bool:
        """Read the in.clear block again.

        The Gecko integration only re-reads the main spa pack, and otherwise
        relies on the spa pushing every in.clear change.
        """
        # Comes with the Gecko integration, which is loaded by now
        from geckolib.driver import GeckoStatusBlockProtocolHandler  # noqa: PLC0415

        protocol = spa._protocol  # noqa: SLF001
        if protocol is None:
            return False
        done = await spa.struct.get(
            protocol,
            lambda: GeckoStatusBlockProtocolHandler.request(
                protocol.get_and_increment_sequence_counter(),
                INCLEAR_START,
                INCLEAR_LENGTH,
                parms=spa.sendparms,
            ),
            5,
        )
        if done:
            self._refreshed_at = time.monotonic()
        return done

    async def async_write(
        self,
        pos: int,
        value: int,
        taken: Callable[[SpaValues], bool] | None = None,
    ) -> None:
        """Send one value to in.clear, and check that the spa took it."""
        from geckolib.driver import GeckoPackCommandProtocolHandler  # noqa: PLC0415

        async with self._write_lock:
            try:
                spa = self._manager().facade.spa
                # Never write to a layout this integration does not know
                decode(spa.struct.status_block)
                protocol = spa._protocol  # noqa: SLF001
                if protocol is None or not spa.is_responding_to_pings:
                    raise UpdateFailed("The spa is not responding")
                # in.clear is a pack of its own. A write that quotes the main
                # spa pack is acknowledged, but then thrown away.
                reply = await protocol.get(
                    lambda: GeckoPackCommandProtocolHandler.set_value(
                        protocol.get_and_increment_sequence_counter(command=True),
                        PACK_INCLEAR,
                        INCLEAR_CONFIG_LIB,
                        INCLEAR_STATUS_LIB,
                        pos,
                        1,
                        value,
                        parms=spa.sendparms,
                    ),
                    None,
                    1,
                )
                if reply is None:
                    raise HomeAssistantError(
                        translation_domain=DOMAIN, translation_key="no_answer"
                    )
                confirmed = False
                for _ in range(4):
                    await asyncio.sleep(2)
                    if not await self._async_read_inclear(spa):
                        continue
                    if taken is None or taken(decode(spa.struct.status_block)):
                        confirmed = True
                        break
            except (UpdateFailed, UnsupportedSpaError, AttributeError, TypeError) as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="no_answer"
                ) from err
        await self.async_refresh()
        if not confirmed:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="not_taken"
            )

    async def async_change_filtration(
        self,
        slot: int,
        change: Callable[[Any], Any],
    ) -> None:
        """Add, move or remove one filtration pass, and check that it took.

        change gets the present pass, or None, and returns the new one, or None.
        """
        async with self._write_lock:
            try:
                facade = self._manager().facade
                care = facade.water_care
                # Passes are numbered by position, so work from a fresh list
                await care.async_refresh_schedules()
                before = get_passes(care)
                if before is None or not facade.spa.is_responding_to_pings:
                    raise UpdateFailed("The spa did not send its schedules")
                shown = self.data.passes
                if shown is None or [times(item) for item in shown] != [
                    times(item) for item in before
                ]:
                    self.config_entry.async_create_background_task(
                        self.hass, self.async_refresh(), "refresh filtration"
                    )
                    raise HomeAssistantError(
                        translation_domain=DOMAIN, translation_key="pass_changed"
                    )
                places = self._mode_places(care)
                old = assign(before, places)[slot]
                new = change(old)
                wanted = [times(item) for item in before if item is not old]
                if new is not None:
                    if any(overlap(times(new), item) for item in wanted):
                        raise ServiceValidationError(
                            translation_domain=DOMAIN, translation_key="overlap"
                        )
                    wanted.append(times(new))
                if old is None and new is None:
                    return
                if None not in (old, new) and times(old) == times(new):
                    # The spa has it already, as it just told
                    return
                # Settle which place the pass belongs to before the spa changes
                remembered = places[slot].times
                places[slot].used = new is not None
                if new is not None:
                    places[slot].times = times(new)
                if new is None:
                    await care.async_delete_schedule(old)
                elif old is None:
                    await care.async_add_schedule(
                        care.mode,
                        new.schedule_type,
                        new.start_day,
                        new.start_hour,
                        new.start_minute,
                        new.stop_hour,
                        new.stop_minute,
                        new.stop_day,
                    )
                else:
                    await care.async_modify_schedule(new)
                confirmed = False
                for attempt in range(3):
                    if attempt:
                        await asyncio.sleep(2)
                        await care.async_refresh_schedules()
                    after = get_passes(care)
                    if (
                        after is not None
                        and sorted(times(item) for item in after)
                        == sorted(wanted)
                    ):
                        confirmed = True
                        break
            except (UpdateFailed, UnsupportedSpaError, AttributeError, TypeError) as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="no_answer"
                ) from err
        if not confirmed and old is not None:
            # A new pass may still turn up, and is then known by its new times
            places[slot].times = remembered
        await self.async_refresh()
        if not confirmed:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="not_taken"
            )

    @staticmethod
    def _schedules(facade: Any) -> tuple[list[str] | None, list[str] | None]:
        """Get the filtration and economy times of the active Water Care mode."""
        water_care = facade.water_care
        if not water_care.schedules:
            # Not every in.touch2 answers the schedule request
            return None, None
        found: dict[int, list[str]] = {1: [], 2: []}
        if water_care.mode is not None:
            for item in water_care.schedules_for_mode(water_care.mode):
                if int(item.schedule_type) in found:
                    found[int(item.schedule_type)].append(
                        f"{_days(int(item.start_day), int(item.stop_day))}"
                        f"{item.start_time}–{item.stop_time}"
                    )
        return found[2], found[1]

    def _is_stale(self, water_temp: float) -> bool:
        """Tell if the Gecko integration's own sensor has stopped following the spa."""
        shown = self._shown_temperature()
        if shown is None or abs(shown - water_temp) < 0.3:
            self._mismatch_since = None
            return False
        now = time.monotonic()
        if self._mismatch_since is None:
            self._mismatch_since = now
        return now - self._mismatch_since >= STALE_AFTER_SECONDS

    def _shown_temperature(self) -> float | None:
        registry = er.async_get(self.hass)
        for entry in self.hass.config_entries.async_entries(GECKO_DOMAIN):
            for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
                if entity.domain != "sensor" or not entity.entity_id.endswith(
                    "_current_temperature"
                ):
                    continue
                state = self.hass.states.get(entity.entity_id)
                if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                    return None
                try:
                    return float(state.state)
                except ValueError:
                    return None
        return None


_DAY_NAMES = ("sön", "mån", "tis", "ons", "tor", "fre", "lör")


def _days(start: int, stop: int) -> str:
    if (start, stop) == (0, 6):
        return ""
    if start == stop:
        return f"{_DAY_NAMES[start]} "
    return f"{_DAY_NAMES[start]}–{_DAY_NAMES[stop]} "
