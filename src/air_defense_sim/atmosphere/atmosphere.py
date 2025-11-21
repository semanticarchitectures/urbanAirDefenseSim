"""Atmospheric conditions and visibility effects.

This module models atmospheric conditions including time of day, weather,
and their effects on sensor performance and visibility.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional
from ..core.types import SensorType


class TimeOfDay(Enum):
    """Time of day categories affecting visibility."""
    DAY = "day"
    NIGHT = "night"
    DAWN = "dawn"
    DUSK = "dusk"


class Weather(Enum):
    """Weather conditions affecting sensor performance."""
    CLEAR = "clear"
    FOG = "fog"
    RAIN = "rain"
    SNOW = "snow"


@dataclass
class AtmosphereState:
    """Current atmospheric conditions.

    Represents the atmospheric state affecting sensor performance including
    time of day, weather conditions, visibility range, and environmental factors.

    Args:
        time_of_day: Time of day category
        weather: Weather condition
        visibility_km: Visual range in kilometers
        cloud_ceiling_m: Cloud ceiling height in meters AGL (optional)
        temperature_c: Temperature in Celsius
        humidity_percent: Relative humidity percentage
        wind_speed_ms: Wind speed in meters per second
    """
    time_of_day: TimeOfDay
    weather: Weather
    visibility_km: float = 10.0
    cloud_ceiling_m: Optional[float] = None
    temperature_c: float = 15.0
    humidity_percent: float = 50.0
    wind_speed_ms: float = 5.0

    def __post_init__(self):
        """Validate atmospheric parameters."""
        if self.visibility_km <= 0:
            raise ValueError("Visibility must be positive")
        if not 0 <= self.humidity_percent <= 100:
            raise ValueError("Humidity must be between 0 and 100 percent")
        if self.wind_speed_ms < 0:
            raise ValueError("Wind speed must be non-negative")

    def get_visibility_factor(self, sensor_type: SensorType) -> float:
        """Get multiplicative factor for detection probability.

        Returns a value between 0.0 and 1.0 representing how atmospheric
        conditions affect sensor performance. 1.0 = no degradation,
        0.0 = complete inability to detect.

        The lookup table is based on realistic sensor performance:
        - EO cameras: severely degraded at night and in poor weather
        - IR cameras: good at night, moderately affected by weather
        - Radar: mostly unaffected by weather, not affected by light

        Args:
            sensor_type: Type of sensor to get factor for

        Returns:
            Visibility factor between 0.0 and 1.0
        """
        # Comprehensive lookup table for all combinations
        factors = {
            # Clear weather conditions
            (Weather.CLEAR, TimeOfDay.DAY, SensorType.EO_CAMERA): 1.0,
            (Weather.CLEAR, TimeOfDay.NIGHT, SensorType.EO_CAMERA): 0.1,
            (Weather.CLEAR, TimeOfDay.DAWN, SensorType.EO_CAMERA): 0.7,
            (Weather.CLEAR, TimeOfDay.DUSK, SensorType.EO_CAMERA): 0.7,

            (Weather.CLEAR, TimeOfDay.DAY, SensorType.IR_CAMERA): 0.9,
            (Weather.CLEAR, TimeOfDay.NIGHT, SensorType.IR_CAMERA): 1.0,
            (Weather.CLEAR, TimeOfDay.DAWN, SensorType.IR_CAMERA): 0.95,
            (Weather.CLEAR, TimeOfDay.DUSK, SensorType.IR_CAMERA): 0.95,

            (Weather.CLEAR, TimeOfDay.DAY, SensorType.RADAR): 1.0,
            (Weather.CLEAR, TimeOfDay.NIGHT, SensorType.RADAR): 1.0,
            (Weather.CLEAR, TimeOfDay.DAWN, SensorType.RADAR): 1.0,
            (Weather.CLEAR, TimeOfDay.DUSK, SensorType.RADAR): 1.0,

            # Fog conditions
            (Weather.FOG, TimeOfDay.DAY, SensorType.EO_CAMERA): 0.3,
            (Weather.FOG, TimeOfDay.NIGHT, SensorType.EO_CAMERA): 0.05,
            (Weather.FOG, TimeOfDay.DAWN, SensorType.EO_CAMERA): 0.2,
            (Weather.FOG, TimeOfDay.DUSK, SensorType.EO_CAMERA): 0.2,

            (Weather.FOG, TimeOfDay.DAY, SensorType.IR_CAMERA): 0.5,
            (Weather.FOG, TimeOfDay.NIGHT, SensorType.IR_CAMERA): 0.6,
            (Weather.FOG, TimeOfDay.DAWN, SensorType.IR_CAMERA): 0.55,
            (Weather.FOG, TimeOfDay.DUSK, SensorType.IR_CAMERA): 0.55,

            (Weather.FOG, TimeOfDay.DAY, SensorType.RADAR): 0.95,
            (Weather.FOG, TimeOfDay.NIGHT, SensorType.RADAR): 0.95,
            (Weather.FOG, TimeOfDay.DAWN, SensorType.RADAR): 0.95,
            (Weather.FOG, TimeOfDay.DUSK, SensorType.RADAR): 0.95,

            # Rain conditions
            (Weather.RAIN, TimeOfDay.DAY, SensorType.EO_CAMERA): 0.6,
            (Weather.RAIN, TimeOfDay.NIGHT, SensorType.EO_CAMERA): 0.08,
            (Weather.RAIN, TimeOfDay.DAWN, SensorType.EO_CAMERA): 0.4,
            (Weather.RAIN, TimeOfDay.DUSK, SensorType.EO_CAMERA): 0.4,

            (Weather.RAIN, TimeOfDay.DAY, SensorType.IR_CAMERA): 0.7,
            (Weather.RAIN, TimeOfDay.NIGHT, SensorType.IR_CAMERA): 0.75,
            (Weather.RAIN, TimeOfDay.DAWN, SensorType.IR_CAMERA): 0.72,
            (Weather.RAIN, TimeOfDay.DUSK, SensorType.IR_CAMERA): 0.72,

            (Weather.RAIN, TimeOfDay.DAY, SensorType.RADAR): 0.9,
            (Weather.RAIN, TimeOfDay.NIGHT, SensorType.RADAR): 0.9,
            (Weather.RAIN, TimeOfDay.DAWN, SensorType.RADAR): 0.9,
            (Weather.RAIN, TimeOfDay.DUSK, SensorType.RADAR): 0.9,

            # Snow conditions
            (Weather.SNOW, TimeOfDay.DAY, SensorType.EO_CAMERA): 0.4,
            (Weather.SNOW, TimeOfDay.NIGHT, SensorType.EO_CAMERA): 0.06,
            (Weather.SNOW, TimeOfDay.DAWN, SensorType.EO_CAMERA): 0.25,
            (Weather.SNOW, TimeOfDay.DUSK, SensorType.EO_CAMERA): 0.25,

            (Weather.SNOW, TimeOfDay.DAY, SensorType.IR_CAMERA): 0.6,
            (Weather.SNOW, TimeOfDay.NIGHT, SensorType.IR_CAMERA): 0.65,
            (Weather.SNOW, TimeOfDay.DAWN, SensorType.IR_CAMERA): 0.62,
            (Weather.SNOW, TimeOfDay.DUSK, SensorType.IR_CAMERA): 0.62,

            (Weather.SNOW, TimeOfDay.DAY, SensorType.RADAR): 0.85,
            (Weather.SNOW, TimeOfDay.NIGHT, SensorType.RADAR): 0.85,
            (Weather.SNOW, TimeOfDay.DAWN, SensorType.RADAR): 0.85,
            (Weather.SNOW, TimeOfDay.DUSK, SensorType.RADAR): 0.85,
        }

        key = (self.weather, self.time_of_day, sensor_type)
        factor = factors.get(key, 0.5)  # Default to moderate degradation

        # Additional visibility range effect
        visibility_factor = min(1.0, self.visibility_km / 10.0)  # Normalize to 10km baseline

        return factor * visibility_factor

    def get_detection_range_modifier(self, sensor_type: SensorType) -> float:
        """Get range modification factor due to atmospheric conditions.

        This affects the maximum effective range of sensors beyond the
        probability calculations.

        Args:
            sensor_type: Type of sensor

        Returns:
            Range modifier (1.0 = no change, <1.0 = reduced range)
        """
        visibility_factor = self.get_visibility_factor(sensor_type)

        # Heavy atmospheric effects can reduce effective range
        if visibility_factor < 0.3:
            return 0.7  # 30% range reduction in very poor conditions
        elif visibility_factor < 0.6:
            return 0.85  # 15% range reduction in poor conditions
        else:
            return 1.0   # No range reduction in good conditions

    def is_daylight(self) -> bool:
        """Check if current time provides natural daylight.

        Returns:
            True if time of day provides natural illumination
        """
        return self.time_of_day in [TimeOfDay.DAY, TimeOfDay.DAWN, TimeOfDay.DUSK]

    def get_thermal_contrast_factor(self) -> float:
        """Get thermal contrast factor for IR sensors.

        Temperature differences between objects and background affect
        IR sensor performance.

        Returns:
            Thermal contrast factor (1.0 = optimal, lower = reduced contrast)
        """
        # Simplified thermal contrast model
        # Best performance in moderate temperatures with good day/night cycle
        if self.time_of_day == TimeOfDay.NIGHT:
            return 1.0  # Best thermal contrast at night
        elif self.time_of_day in [TimeOfDay.DAWN, TimeOfDay.DUSK]:
            return 0.8  # Good contrast during transitions
        else:  # DAY
            # Temperature affects daytime IR performance
            if 10 <= self.temperature_c <= 25:
                return 0.7  # Moderate contrast in good weather
            else:
                return 0.5  # Reduced contrast in extreme temperatures

    def get_atmospheric_summary(self) -> Dict:
        """Get summary of atmospheric conditions.

        Returns:
            Dictionary with atmospheric state information
        """
        return {
            'time_of_day': self.time_of_day.value,
            'weather': self.weather.value,
            'visibility_km': self.visibility_km,
            'cloud_ceiling_m': self.cloud_ceiling_m,
            'temperature_c': self.temperature_c,
            'humidity_percent': self.humidity_percent,
            'wind_speed_ms': self.wind_speed_ms,
            'is_daylight': self.is_daylight(),
            'sensor_factors': {
                'eo_camera': self.get_visibility_factor(SensorType.EO_CAMERA),
                'ir_camera': self.get_visibility_factor(SensorType.IR_CAMERA),
                'radar': self.get_visibility_factor(SensorType.RADAR),
            }
        }

    def copy(self) -> 'AtmosphereState':
        """Create a copy of the atmosphere state.

        Returns:
            New AtmosphereState instance with same values
        """
        return AtmosphereState(
            time_of_day=self.time_of_day,
            weather=self.weather,
            visibility_km=self.visibility_km,
            cloud_ceiling_m=self.cloud_ceiling_m,
            temperature_c=self.temperature_c,
            humidity_percent=self.humidity_percent,
            wind_speed_ms=self.wind_speed_ms
        )

    def __str__(self) -> str:
        """String representation of atmosphere state."""
        return (f"AtmosphereState({self.time_of_day.value}, {self.weather.value}, "
               f"vis={self.visibility_km}km, temp={self.temperature_c}°C)")

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"AtmosphereState(time_of_day={self.time_of_day}, "
               f"weather={self.weather}, visibility_km={self.visibility_km}, "
               f"cloud_ceiling_m={self.cloud_ceiling_m}, "
               f"temperature_c={self.temperature_c}, "
               f"humidity_percent={self.humidity_percent}, "
               f"wind_speed_ms={self.wind_speed_ms})")


# Pre-defined atmospheric conditions for common scenarios
CLEAR_DAY = AtmosphereState(
    time_of_day=TimeOfDay.DAY,
    weather=Weather.CLEAR,
    visibility_km=15.0,
    temperature_c=20.0,
    humidity_percent=45.0
)

CLEAR_NIGHT = AtmosphereState(
    time_of_day=TimeOfDay.NIGHT,
    weather=Weather.CLEAR,
    visibility_km=12.0,
    temperature_c=10.0,
    humidity_percent=55.0
)

FOGGY_MORNING = AtmosphereState(
    time_of_day=TimeOfDay.DAWN,
    weather=Weather.FOG,
    visibility_km=2.0,
    temperature_c=8.0,
    humidity_percent=90.0
)

RAINY_DAY = AtmosphereState(
    time_of_day=TimeOfDay.DAY,
    weather=Weather.RAIN,
    visibility_km=5.0,
    temperature_c=15.0,
    humidity_percent=85.0,
    wind_speed_ms=8.0
)

SNOWY_NIGHT = AtmosphereState(
    time_of_day=TimeOfDay.NIGHT,
    weather=Weather.SNOW,
    visibility_km=3.0,
    temperature_c=-2.0,
    humidity_percent=80.0,
    wind_speed_ms=6.0
)