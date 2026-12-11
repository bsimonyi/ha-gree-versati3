"""Sensor platform for Gree Versati."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .constants import (
    CONF_DEVICE_ID,
    DATA_COORDINATOR,
    DATA_ENTRIES,
    PARAM_ALL_ERR,
    PARAM_ALL_IN_WAT_TEM_HI,
    PARAM_ALL_IN_WAT_TEM_LO,
    PARAM_ALL_OUT_WAT_TEM_HI,
    PARAM_ALL_OUT_WAT_TEM_LO,
    PARAM_CO_WAT_OUT_TEM_SET,
    PARAM_HE_WAT_OUT_TEM_SET,
    PARAM_MOD,
    PARAM_POW,
    PARAM_TEM_UN,
    PARAM_WAT_BOX_TEM_HI,
    PARAM_WAT_BOX_TEM_LO,
    PARAM_WAT_BOX_TEM_SET,
)
from .coordinator import GreeVersatiCoordinator
from .entity import GreeVersatiEntity


@dataclass(frozen=True, kw_only=True)
class GreeVersatiSensorDescription(SensorEntityDescription):
    """Description of a Gree Versati sensor."""

    param_key: str


@dataclass(frozen=True, kw_only=True)
class GreeVersatiHiLoTemperatureDescription(SensorEntityDescription):
    """Description of a temperature encoded as a Hi/Lo parameter pair."""

    hi_key: str
    lo_key: str
    device_class: SensorDeviceClass | None = SensorDeviceClass.TEMPERATURE
    native_unit_of_measurement: str | None = UnitOfTemperature.CELSIUS
    state_class: SensorStateClass | str | None = SensorStateClass.MEASUREMENT
    suggested_display_precision: int | None = 1


SENSOR_DESCRIPTIONS: tuple[GreeVersatiSensorDescription, ...] = (
    GreeVersatiSensorDescription(
        key="he_wat_out_tem_set",
        translation_key="he_wat_out_tem_set",
        param_key=PARAM_HE_WAT_OUT_TEM_SET,
    ),
    GreeVersatiSensorDescription(
        key="co_wat_out_tem_set",
        translation_key="co_wat_out_tem_set",
        param_key=PARAM_CO_WAT_OUT_TEM_SET,
    ),
    GreeVersatiSensorDescription(
        key="wat_box_tem_set",
        translation_key="wat_box_tem_set",
        param_key=PARAM_WAT_BOX_TEM_SET,
    ),
    GreeVersatiSensorDescription(
        key="tem_un",
        translation_key="tem_un",
        param_key=PARAM_TEM_UN,
    ),
    GreeVersatiSensorDescription(
        key="all_err",
        translation_key="all_err",
        param_key=PARAM_ALL_ERR,
    ),
    GreeVersatiSensorDescription(
        key="mod",
        translation_key="mod",
        param_key=PARAM_MOD,
    ),
    GreeVersatiSensorDescription(
        key="pow",
        translation_key="pow",
        param_key=PARAM_POW,
    ),
)

# The unique ID of these sensors is "<device_id>_<key>", so the key of the
# water tank sensor must stay "water_tank_temperature" to keep its history.
HILO_TEMPERATURE_DESCRIPTIONS: tuple[GreeVersatiHiLoTemperatureDescription, ...] = (
    GreeVersatiHiLoTemperatureDescription(
        key="water_tank_temperature",
        translation_key="water_tank_temperature",
        hi_key=PARAM_WAT_BOX_TEM_HI,
        lo_key=PARAM_WAT_BOX_TEM_LO,
    ),
    GreeVersatiHiLoTemperatureDescription(
        key="water_inlet_pe_temperature",
        translation_key="water_inlet_pe_temperature",
        hi_key=PARAM_ALL_IN_WAT_TEM_HI,
        lo_key=PARAM_ALL_IN_WAT_TEM_LO,
    ),
    GreeVersatiHiLoTemperatureDescription(
        key="water_outlet_pe_temperature",
        translation_key="water_outlet_pe_temperature",
        hi_key=PARAM_ALL_OUT_WAT_TEM_HI,
        lo_key=PARAM_ALL_OUT_WAT_TEM_LO,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors from a config entry."""
    runtime_data = hass.data[entry.domain][DATA_ENTRIES][entry.entry_id]
    coordinator = runtime_data[DATA_COORDINATOR]
    device_id = entry.data[CONF_DEVICE_ID]

    entities: list[SensorEntity] = [
        GreeVersatiSensor(coordinator, device_id, description)
        for description in SENSOR_DESCRIPTIONS
    ]
    entities.extend(
        GreeVersatiHiLoTemperatureSensor(coordinator, device_id, description)
        for description in HILO_TEMPERATURE_DESCRIPTIONS
    )
    async_add_entities(entities)


class GreeVersatiSensor(GreeVersatiEntity, SensorEntity):
    """Represents a generic value sensor from device parameters."""

    entity_description: GreeVersatiSensorDescription

    def __init__(
        self,
        coordinator: GreeVersatiCoordinator,
        device_id: str,
        description: GreeVersatiSensorDescription,
    ) -> None:
        super().__init__(coordinator, device_id, description.param_key)
        self.entity_description = description

    @property
    def native_value(self) -> str | int | float | bool | None:
        """Return raw protocol value."""
        return (self.coordinator.data or {}).get(self.entity_description.param_key)


class GreeVersatiHiLoTemperatureSensor(GreeVersatiEntity, SensorEntity):
    """Temperature sensor decoded from a Hi/Lo pair: (Hi - 100) + Lo / 10."""

    entity_description: GreeVersatiHiLoTemperatureDescription

    def __init__(
        self,
        coordinator: GreeVersatiCoordinator,
        device_id: str,
        description: GreeVersatiHiLoTemperatureDescription,
    ) -> None:
        super().__init__(
            coordinator, device_id, description.hi_key, unique_id_key=description.key
        )
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the decoded temperature."""
        data = self.coordinator.data or {}
        tem_hi = data.get(self.entity_description.hi_key)
        tem_lo = data.get(self.entity_description.lo_key)
        if tem_hi is None or tem_lo is None:
            return None
        return round((int(tem_hi) - 100) + int(tem_lo) / 10, 1)

    @property
    def available(self) -> bool:
        """Return if both halves of the value are present."""
        data = self.coordinator.data or {}
        return (
            super().available
            and self.entity_description.lo_key in data
        )
