"""Switch platform for Gree Versati."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .client import GreeVersatiProtocolClient
from .constants import (
    CONF_DEVICE_ID,
    DATA_CLIENT,
    DATA_COORDINATOR,
    DATA_ENTRIES,
    PARAM_FAST_HT_WTER,
    PARAM_POW,
    PARAM_QUIET,
)
from .coordinator import GreeVersatiCoordinator
from .entity import GreeVersatiEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switch entities."""
    runtime_data = hass.data[entry.domain][DATA_ENTRIES][entry.entry_id]
    coordinator = runtime_data[DATA_COORDINATOR]
    device_id = entry.data[CONF_DEVICE_ID]
    client = runtime_data[DATA_CLIENT]
    async_add_entities(
        [
            GreeVersatiPowerSwitch(coordinator, device_id, client),
            GreeVersatiParamSwitch(
                coordinator,
                device_id,
                client,
                param_key=PARAM_QUIET,
                translation_key="quiet_mode_control",
                unique_id_key="quiet_mode_switch",
            ),
            GreeVersatiParamSwitch(
                coordinator,
                device_id,
                client,
                param_key=PARAM_FAST_HT_WTER,
                translation_key="fast_hot_water_control",
                unique_id_key="fast_hot_water_switch",
            ),
        ]
    )


async def _async_set_and_update(
    entity: GreeVersatiPowerSwitch | GreeVersatiParamSwitch, key: str, value: int
) -> None:
    """Write a parameter, then show the new value right away.

    The device accepts the write immediately, but a coordinator refresh right
    after it is debounced and the UI would flip back to the old state until the
    next poll. Updating the coordinator data locally avoids that; the regular
    poll keeps it in sync with the device.
    """
    await entity._client.async_set({key: value})
    data = dict(entity.coordinator.data or {})
    data[key] = value
    entity.coordinator.async_set_updated_data(data)


class GreeVersatiPowerSwitch(GreeVersatiEntity, SwitchEntity):
    """Power control switch."""

    _attr_translation_key = "power_control"

    def __init__(
        self,
        coordinator: GreeVersatiCoordinator,
        device_id: str,
        client: GreeVersatiProtocolClient,
    ) -> None:
        super().__init__(
            coordinator,
            device_id,
            PARAM_POW,
            unique_id_key="power_switch",
        )
        self._client = client

    @property
    def is_on(self) -> bool | None:
        """Return switch state."""
        value = (self.coordinator.data or {}).get(PARAM_POW)
        if value is None:
            return None
        try:
            return bool(int(value))
        except (TypeError, ValueError):
            return bool(value)

    async def async_turn_on(self, **kwargs: object) -> None:
        """Turn on power."""
        await _async_set_and_update(self, PARAM_POW, 1)

    async def async_turn_off(self, **kwargs: object) -> None:
        """Turn off power."""
        await _async_set_and_update(self, PARAM_POW, 0)


class GreeVersatiParamSwitch(GreeVersatiEntity, SwitchEntity):
    """On/off switch for a 0/1 protocol parameter."""

    def __init__(
        self,
        coordinator: GreeVersatiCoordinator,
        device_id: str,
        client: GreeVersatiProtocolClient,
        *,
        param_key: str,
        translation_key: str,
        unique_id_key: str,
    ) -> None:
        super().__init__(
            coordinator,
            device_id,
            param_key,
            unique_id_key=unique_id_key,
        )
        self._client = client
        self._attr_translation_key = translation_key

    @property
    def is_on(self) -> bool | None:
        """Return switch state."""
        value = (self.coordinator.data or {}).get(self._param_key)
        if value is None:
            return None
        try:
            return bool(int(value))
        except (TypeError, ValueError):
            return bool(value)

    async def async_turn_on(self, **kwargs: object) -> None:
        """Set the parameter to 1."""
        await _async_set_and_update(self, self._param_key, 1)

    async def async_turn_off(self, **kwargs: object) -> None:
        """Set the parameter to 0."""
        await _async_set_and_update(self, self._param_key, 0)
