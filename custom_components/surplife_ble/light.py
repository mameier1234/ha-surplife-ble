"""On/off light for the chain."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SurplifeConfigEntry
from .entity import SurplifeEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SurplifeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([SurplifeLight(entry.runtime_data, "light")])


class SurplifeLight(SurplifeEntity, LightEntity):
    _attr_name = None
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    @property
    def is_on(self) -> bool | None:
        return self._device.state.power

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._device.turn_on()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._device.turn_off()
