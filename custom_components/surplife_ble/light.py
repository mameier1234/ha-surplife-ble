"""Light entity: on/off plus the effects of the SURPLIFE app."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_EFFECT,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SurplifeConfigEntry
from .entity import SurplifeEntity
from .protocol import EFFECT_IDS

EFFECT_STATIC = "Statisch"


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
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = [EFFECT_STATIC, *EFFECT_IDS]

    @property
    def is_on(self) -> bool | None:
        return self._device.state.power

    @property
    def effect(self) -> str | None:
        if self._device.state.power is None:
            return None
        return self._device.state.effect_name or EFFECT_STATIC

    async def async_turn_on(self, **kwargs: Any) -> None:
        effect = kwargs.get(ATTR_EFFECT)
        if effect is None:
            await self._device.turn_on()
        elif effect == EFFECT_STATIC:
            if not self._device.state.power:
                await self._device.turn_on()
            await self._device.set_static()
        else:
            await self._device.set_effect(EFFECT_IDS[effect])

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._device.turn_off()
