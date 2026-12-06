"""Brightness sliders for the two channels (C1 warm white, C2 colour)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SurplifeConfigEntry
from .entity import SurplifeEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SurplifeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    device = entry.runtime_data
    async_add_entities(
        [
            SurplifeChannel(device, "c1", "warmweiss", 1),
            SurplifeChannel(device, "c2", "farbe", 2),
            SurplifeEffectValue(device, "effect_speed", "effekt_tempo", "speed"),
            SurplifeEffectValue(
                device, "effect_brightness", "effekt_helligkeit", "brightness"
            ),
        ]
    )


class SurplifeChannel(SurplifeEntity, NumberEntity):
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:brightness-percent"

    def __init__(self, device, key: str, translation_key: str, channel: int) -> None:
        super().__init__(device, key)
        self._attr_translation_key = translation_key
        self._channel = channel

    @property
    def native_value(self) -> float | None:
        state = self._device.state
        return state.c1 if self._channel == 1 else state.c2

    async def async_set_native_value(self, value: float) -> None:
        if self._channel == 1:
            await self._device.set_channels(c1=int(value))
        else:
            await self._device.set_channels(c2=int(value))


class SurplifeEffectValue(SurplifeEntity, NumberEntity):
    """Speed or brightness of the running effect (0..100)."""

    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, device, key: str, translation_key: str, kind: str) -> None:
        super().__init__(device, key)
        self._attr_translation_key = translation_key
        self._kind = kind
        self._attr_icon = "mdi:speedometer" if kind == "speed" else "mdi:brightness-6"

    @property
    def native_value(self) -> float | None:
        if self._kind == "speed":
            return self._device.state.speed
        return self._device.effect_brightness

    async def async_set_native_value(self, value: float) -> None:
        if self._kind == "speed":
            await self._device.set_effect_speed(int(value))
        else:
            await self._device.set_effect_brightness(int(value))
