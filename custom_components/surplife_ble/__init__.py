"""SURPLIFE BLE light chain integration."""

from __future__ import annotations

import logging

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady

from .device import SurplifeDevice

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.LIGHT, Platform.NUMBER]

type SurplifeConfigEntry = ConfigEntry[SurplifeDevice]


async def async_setup_entry(hass: HomeAssistant, entry: SurplifeConfigEntry) -> bool:
    address: str = entry.unique_id
    ble_device = bluetooth.async_ble_device_from_address(
        hass, address.upper(), connectable=True
    )
    if ble_device is None:
        raise ConfigEntryNotReady(f"Lichterkette {address} nicht in Reichweite")

    device = SurplifeDevice(ble_device)
    entry.runtime_data = device

    @callback
    def _on_adv(
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        device.update_from_advertisement(service_info.device, service_info.advertisement)

    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            _on_adv,
            bluetooth.BluetoothCallbackMatcher(address=address.upper()),
            bluetooth.BluetoothScanningMode.PASSIVE,
        )
    )

    try:
        await device.update()
    except Exception as err:  # noqa: BLE001 - state will come from adverts later
        _LOGGER.debug("Initial state query failed: %s", err)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SurplifeConfigEntry) -> bool:
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.stop()
    return unload_ok
