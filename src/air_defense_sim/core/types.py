"""Common data types and enums for the air defense simulation."""

from enum import Enum


class SensorType(Enum):
    """Types of sensors in the simulation."""
    RADAR = "radar"
    EO_CAMERA = "eo_camera"
    IR_CAMERA = "ir_camera"


class TargetType(Enum):
    """Types of targets in the simulation."""
    SMALL_QUADCOPTER = "small_quadcopter"
    COMMERCIAL_DRONE = "commercial_drone"
    FIXED_WING_UAV = "fixed_wing_uav"
    SMALL_AIRCRAFT = "small_aircraft"
    HELICOPTER = "helicopter"


class EventType(Enum):
    """Types of simulation events."""
    WEATHER_CHANGE = "weather_change"
    SENSOR_FAILURE = "sensor_failure"
    SENSOR_REPAIR = "sensor_repair"
    TARGET_SPAWN = "target_spawn"
    CAMERA_POINT = "camera_point"
    CUSTOM = "custom"