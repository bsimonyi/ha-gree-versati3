"""Binary sensor platform for Gree Versati (run states)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .constants import (
    CONF_DEVICE_ID,
    DATA_COORDINATOR,
    DATA_ENTRIES,
    PARAM_AN_FRZZ_RUN_STA,
    PARAM_ELC_HE1_RUN_STA,
    PARAM_ELC_HE2_RUN_STA,
    PARAM_FAST_HT_WTER,
    PARAM_QUIET,
    PARAM_SY_AN_FRO_RUN_STA,
    PARAM_WAT_BOX_ELC_HE_RUN_STA,
)
from .coordinator import GreeVersatiCoordinator
from .entity import GreeVersatiEntity


@dataclass(frozen=True, kw_only=True)
class GreeVersatiBinarySensorDescription(BinarySensorEntityDescription):
    """Description of a Gree Versati binary sensor."""

    param_key: str


BINARY_SENSOR_DESCRIPTIONS: tuple[GreeVersatiBinarySensorDescription, ...] = (
    GreeVersatiBinarySensorDescription(
        key="tank_heater",
        translation_key="tank_heater",
        param_key=PARAM_WAT_BOX_ELC_HE_RUN_STA,
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    GreeVersatiBinarySensorDescription(
        key="system_defrosting",
        translation_key="system_defrosting",
        param_key=PARAM_SY_AN_FRO_RUN_STA,
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    GreeVersatiBinarySensorDescription(
        key="backup_heater_1",
        translation_key="backup_heater_1",
        param_key=PARAM_ELC_HE1_RUN_STA,
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    GreeVersatiBinarySensorDescription(
        key="backup_heater_2",
        translation_key="backup_heater_2",
        param_key=PARAM_ELC_HE2_RUN_STA,
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    GreeVersatiBinarySensorDescription(
        key="antifreeze",
        translation_key="antifreeze",
        param_key=PARAM_AN_FRZZ_RUN_STA,
        device_class=BinarySensorDeviceClass.RUNNING,
    ),
    GreeVersatiBinarySensorDescription(
        key="fast_hot_water",
        translation_key="fast_hot_water",
        param_key=PARAM_FAST_HT_WTER,
    ),
    GreeVersatiBinarySensorDescription(
        key="quiet_mode",
        translation_key="quiet_mode",
        param_key=PARAM_QUIET,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors from a config entry."""
    runtime_data = hass.data[entry.domain][DATA_ENTRIES][entry.entry_id]
    coordinator = runtime_data[DATA_COORDINATOR]
    device_id = entry.data[CONF_DEVICE_ID]

    async_add_entities(
        GreeVersatiBinarySensor(coordinator, device_id, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class GreeVersatiBinarySensor(GreeVersatiEntity, BinarySensorEntity):
    """On when the protocol value is non-zero."""

    entity_description: GreeVersatiBinarySensorDescription

    def __init__(
        self,
        coordinator: GreeVersatiCoordinator,
        device_id: str,
        description: GreeVersatiBinarySensorDescription,
    ) -> None:
        super().__init__(
            coordinator, device_id, description.param_key, unique_id_key=description.key
        )
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return true if the run state is active."""
        value = (self.coordinator.data or {}).get(self.entity_description.param_key)
        if value is None:
            return None
        try:
            return int(value) != 0
        except (TypeError, ValueError):
            return bool(value)
