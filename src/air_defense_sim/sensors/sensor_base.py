"""Base sensor class and detection result structures.

This module provides the foundation for all sensor types in the simulation,
including common detection probability calculations and result structures.
"""

from dataclasses import dataclass
from abc import ABC, abstractmethod
from typing import Optional
from ..core.geometry import Point3D, BoundingBox, calculate_azimuth, calculate_elevation
from ..core.types import SensorType
from ..targets.target import Target
from ..atmosphere.atmosphere import AtmosphereState
from ..terrain.terrain_manager import TerrainManager


@dataclass
class DetectionResult:
    """Result of a sensor detection check.

    Args:
        detected: Whether target was detected (based on probability threshold)
        probability: Detection probability (0.0 to 1.0)
        range_m: Distance to target in meters
        azimuth_deg: Bearing to target in degrees (0 = North)
        elevation_deg: Elevation angle to target in degrees
        target_id: ID of the target being detected
        sensor_id: ID of the sensor performing detection
    """
    detected: bool
    probability: float
    range_m: float
    azimuth_deg: float
    elevation_deg: float
    target_id: str
    sensor_id: str

    def __post_init__(self):
        """Validate detection result parameters."""
        if not 0.0 <= self.probability <= 1.0:
            raise ValueError("Probability must be between 0.0 and 1.0")
        if self.range_m < 0:
            raise ValueError("Range must be non-negative")


@dataclass
class SensorConfig:
    """Base configuration for all sensors.

    Args:
        sensor_id: Unique identifier for this sensor
        sensor_type: Type of sensor (radar, camera, etc.)
        position: Sensor position in 3D space
        max_range_m: Maximum detection range in meters
        min_detectable_size_m2: Minimum detectable target size in square meters
        is_active: Whether sensor is currently operational
        detection_threshold: Probability threshold for positive detection
    """
    sensor_id: str
    sensor_type: SensorType
    position: Point3D
    max_range_m: float
    min_detectable_size_m2: float
    is_active: bool = True
    detection_threshold: float = 0.5

    def __post_init__(self):
        """Validate sensor configuration."""
        if not self.sensor_id:
            raise ValueError("Sensor ID cannot be empty")
        if self.max_range_m <= 0:
            raise ValueError("Maximum range must be positive")
        if self.min_detectable_size_m2 <= 0:
            raise ValueError("Minimum detectable size must be positive")
        if not 0.0 <= self.detection_threshold <= 1.0:
            raise ValueError("Detection threshold must be between 0.0 and 1.0")


class SensorBase(ABC):
    """Abstract base class for all sensors.

    Provides common functionality for detection probability calculation
    and defines the interface that all sensor types must implement.

    Args:
        config: Base sensor configuration
    """

    def __init__(self, config: SensorConfig):
        """Initialize base sensor.

        Args:
            config: Sensor configuration
        """
        self.config = config

    @abstractmethod
    def can_detect(self,
                   target: Target,
                   atmosphere: AtmosphereState,
                   terrain: TerrainManager) -> DetectionResult:
        """Check if sensor can detect target.

        Args:
            target: Target to detect
            atmosphere: Current atmospheric conditions
            terrain: Terrain manager for line-of-sight

        Returns:
            DetectionResult with detection probability and metadata
        """
        pass

    def get_bounding_box(self) -> BoundingBox:
        """Get bounding box for sensor coverage area.

        Used for spatial indexing to optimize detection checks.

        Returns:
            Conservative bounding box around sensor coverage
        """
        # Conservative spherical coverage around sensor position
        margin = self.config.max_range_m
        return BoundingBox(
            self.config.position.x - margin,
            self.config.position.x + margin,
            self.config.position.y - margin,
            self.config.position.y + margin,
            0,
            self.config.position.z + margin
        )

    def _compute_detection_probability(self,
                                     target: Target,
                                     distance: float,
                                     atmosphere: AtmosphereState) -> float:
        """Compute detection probability based on target, range, and atmosphere.

        Uses a simplified detection model combining:
        - Size factor: How detectable the target is based on its size
        - Range factor: Detection degrades with distance (inverse square law)
        - Atmospheric factor: Weather and visibility effects

        Args:
            target: Target being detected
            distance: Distance to target in meters
            atmosphere: Atmospheric conditions

        Returns:
            Detection probability between 0.0 and 1.0
        """
        # Size factor: larger targets are easier to detect
        target_size = target.get_effective_size()
        size_factor = min(1.0, target_size / self.config.min_detectable_size_m2)

        # Range factor: inverse square law with atmospheric range modification
        range_modifier = atmosphere.get_detection_range_modifier(self.config.sensor_type)
        effective_max_range = self.config.max_range_m * range_modifier

        if distance > effective_max_range:
            return 0.0  # Beyond effective range

        # Inverse square law for detection probability
        range_factor = (effective_max_range / max(distance, 1.0)) ** 2
        range_factor = min(1.0, range_factor)

        # Atmospheric visibility factor
        atmos_factor = atmosphere.get_visibility_factor(self.config.sensor_type)

        # Additional thermal contrast factor for IR cameras
        if self.config.sensor_type == SensorType.IR_CAMERA:
            thermal_factor = atmosphere.get_thermal_contrast_factor()
            atmos_factor *= thermal_factor

        # Combined probability
        p_detect = size_factor * range_factor * atmos_factor

        return max(0.0, min(1.0, p_detect))

    def _create_detection_result(self,
                               target: Target,
                               detected: bool,
                               probability: float) -> DetectionResult:
        """Create detection result with calculated geometry.

        Args:
            target: Target being detected
            detected: Whether target was detected
            probability: Detection probability

        Returns:
            Complete detection result
        """
        target_pos = target.get_position()
        distance = self.config.position.distance_to(target_pos)
        azimuth = calculate_azimuth(self.config.position, target_pos)
        elevation = calculate_elevation(self.config.position, target_pos)

        return DetectionResult(
            detected=detected,
            probability=probability,
            range_m=distance,
            azimuth_deg=azimuth,
            elevation_deg=elevation,
            target_id=target.config.target_id,
            sensor_id=self.config.sensor_id
        )

    def is_in_range(self, target: Target, atmosphere: AtmosphereState) -> bool:
        """Check if target is within sensor range.

        Args:
            target: Target to check
            atmosphere: Atmospheric conditions for range modification

        Returns:
            True if target is within effective range
        """
        distance = self.config.position.distance_to(target.get_position())
        range_modifier = atmosphere.get_detection_range_modifier(self.config.sensor_type)
        effective_range = self.config.max_range_m * range_modifier
        return distance <= effective_range

    def get_sensor_info(self) -> dict:
        """Get comprehensive sensor information.

        Returns:
            Dictionary with sensor configuration and status
        """
        return {
            'sensor_id': self.config.sensor_id,
            'sensor_type': self.config.sensor_type.value,
            'position': {
                'x': self.config.position.x,
                'y': self.config.position.y,
                'z': self.config.position.z
            },
            'max_range_m': self.config.max_range_m,
            'min_detectable_size_m2': self.config.min_detectable_size_m2,
            'is_active': self.config.is_active,
            'detection_threshold': self.config.detection_threshold
        }

    def set_active(self, active: bool):
        """Enable or disable sensor.

        Args:
            active: True to enable, False to disable
        """
        self.config.is_active = active

    def set_detection_threshold(self, threshold: float):
        """Set detection probability threshold.

        Args:
            threshold: New threshold between 0.0 and 1.0
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Threshold must be between 0.0 and 1.0")
        self.config.detection_threshold = threshold

    def __str__(self) -> str:
        """String representation of sensor."""
        return (f"{self.__class__.__name__}({self.config.sensor_id}, "
               f"{self.config.sensor_type.value}, "
               f"pos=({self.config.position.x:.1f}, {self.config.position.y:.1f}, "
               f"{self.config.position.z:.1f}), "
               f"range={self.config.max_range_m}m, active={self.config.is_active})")

    def __repr__(self) -> str:
        """Detailed string representation."""
        return f"{self.__class__.__name__}(config={self.config})"