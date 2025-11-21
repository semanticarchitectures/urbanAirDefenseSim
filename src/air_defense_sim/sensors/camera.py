"""Camera sensor implementation with pan/tilt/zoom capabilities.

This module implements electro-optical (EO) and infrared (IR) camera sensors
with field-of-view calculations, orientation control, and target detection.
"""

from dataclasses import dataclass
from typing import Optional
from .sensor_base import SensorBase, SensorConfig, DetectionResult
from ..core.geometry import Point3D, ViewFrustum, calculate_azimuth, calculate_elevation
from ..core.types import SensorType
from ..targets.target import Target
from ..atmosphere.atmosphere import AtmosphereState
from ..terrain.terrain_manager import TerrainManager


@dataclass
class CameraConfig(SensorConfig):
    """Camera-specific configuration extending base sensor config.

    Args:
        azimuth_deg: Camera heading in degrees (0 = North, 90 = East)
        elevation_deg: Camera elevation angle in degrees (0 = horizontal, + = up)
        fov_horizontal_deg: Horizontal field of view in degrees
        fov_vertical_deg: Vertical field of view in degrees
        min_elevation_deg: Minimum elevation angle (mechanical limit)
        max_elevation_deg: Maximum elevation angle (mechanical limit)
        pan_speed_deg_s: Maximum pan speed in degrees per second
        tilt_speed_deg_s: Maximum tilt speed in degrees per second
    """
    # Orientation
    azimuth_deg: float = 0.0
    elevation_deg: float = 0.0

    # Field of view
    fov_horizontal_deg: float = 60.0
    fov_vertical_deg: float = 45.0

    # Mechanical limits
    min_elevation_deg: float = -10.0
    max_elevation_deg: float = 90.0

    # Movement capabilities
    pan_speed_deg_s: float = 30.0
    tilt_speed_deg_s: float = 20.0

    def __post_init__(self):
        """Validate camera configuration."""
        super().__post_init__()

        # Validate angles
        if not -180 <= self.azimuth_deg <= 360:
            # Allow some flexibility in azimuth specification
            self.azimuth_deg = self.azimuth_deg % 360

        if not -90 <= self.elevation_deg <= 90:
            raise ValueError("Elevation must be between -90 and 90 degrees")

        # Validate FOV
        if not 0 < self.fov_horizontal_deg <= 180:
            raise ValueError("Horizontal FOV must be between 0 and 180 degrees")
        if not 0 < self.fov_vertical_deg <= 180:
            raise ValueError("Vertical FOV must be between 0 and 180 degrees")

        # Validate mechanical limits
        if self.min_elevation_deg >= self.max_elevation_deg:
            raise ValueError("Min elevation must be less than max elevation")

        # Clamp current elevation to limits
        self.elevation_deg = max(self.min_elevation_deg,
                               min(self.max_elevation_deg, self.elevation_deg))

        # Validate speeds
        if self.pan_speed_deg_s <= 0 or self.tilt_speed_deg_s <= 0:
            raise ValueError("Pan/tilt speeds must be positive")


class Camera(SensorBase):
    """Camera sensor with pan/tilt/zoom control.

    Implements electro-optical (EO) or infrared (IR) camera with field-of-view
    detection, orientation control, and zoom capabilities.

    Args:
        config: Camera configuration
    """

    def __init__(self, config: CameraConfig):
        """Initialize camera sensor.

        Args:
            config: Camera configuration
        """
        super().__init__(config)
        self.camera_config = config
        self._update_frustum()

    def _update_frustum(self):
        """Update view frustum based on current orientation and FOV."""
        self._frustum = ViewFrustum(
            position=self.config.position,
            azimuth=self.camera_config.azimuth_deg,
            elevation=self.camera_config.elevation_deg,
            fov_horizontal=self.camera_config.fov_horizontal_deg,
            fov_vertical=self.camera_config.fov_vertical_deg,
            max_range=self.config.max_range_m
        )

    def point_at(self, target_position: Point3D) -> bool:
        """Point camera at specific location.

        Args:
            target_position: Position to point camera at

        Returns:
            True if camera could be pointed at target (within mechanical limits)
        """
        # Calculate required azimuth and elevation
        required_azimuth = calculate_azimuth(self.config.position, target_position)
        required_elevation = calculate_elevation(self.config.position, target_position)

        # Check elevation limits
        if (required_elevation < self.camera_config.min_elevation_deg or
            required_elevation > self.camera_config.max_elevation_deg):
            # Clamp to nearest limit
            required_elevation = max(self.camera_config.min_elevation_deg,
                                   min(self.camera_config.max_elevation_deg, required_elevation))

        # Set new orientation
        self.camera_config.azimuth_deg = required_azimuth
        self.camera_config.elevation_deg = required_elevation

        # Update frustum
        self._update_frustum()

        return True

    def set_orientation(self, azimuth_deg: float, elevation_deg: float) -> bool:
        """Set camera orientation directly.

        Args:
            azimuth_deg: Desired azimuth in degrees
            elevation_deg: Desired elevation in degrees

        Returns:
            True if orientation was set (within mechanical limits)
        """
        # Normalize azimuth to [0, 360) range
        azimuth_deg = azimuth_deg % 360

        # Check elevation limits
        if (elevation_deg < self.camera_config.min_elevation_deg or
            elevation_deg > self.camera_config.max_elevation_deg):
            # Clamp to limits
            elevation_deg = max(self.camera_config.min_elevation_deg,
                              min(self.camera_config.max_elevation_deg, elevation_deg))

        # Set orientation
        self.camera_config.azimuth_deg = azimuth_deg
        self.camera_config.elevation_deg = elevation_deg

        # Update frustum
        self._update_frustum()

        return True

    def set_fov(self, fov_horizontal_deg: float) -> bool:
        """Set field of view (simulates zoom).

        Args:
            fov_horizontal_deg: Horizontal FOV in degrees (smaller = zoomed in)

        Returns:
            True if FOV was set successfully
        """
        if not 0 < fov_horizontal_deg <= 180:
            return False

        # Maintain 4:3 aspect ratio
        fov_vertical_deg = fov_horizontal_deg * 0.75

        self.camera_config.fov_horizontal_deg = fov_horizontal_deg
        self.camera_config.fov_vertical_deg = fov_vertical_deg

        # Update frustum
        self._update_frustum()

        return True

    def zoom_in(self, factor: float = 2.0) -> bool:
        """Zoom in by specified factor.

        Args:
            factor: Zoom factor (2.0 = half the FOV)

        Returns:
            True if zoom was successful
        """
        new_fov = self.camera_config.fov_horizontal_deg / factor
        return self.set_fov(new_fov)

    def zoom_out(self, factor: float = 2.0) -> bool:
        """Zoom out by specified factor.

        Args:
            factor: Zoom factor (2.0 = double the FOV)

        Returns:
            True if zoom was successful
        """
        new_fov = self.camera_config.fov_horizontal_deg * factor
        return self.set_fov(new_fov)

    def can_detect(self,
                   target: Target,
                   atmosphere: AtmosphereState,
                   terrain: TerrainManager) -> DetectionResult:
        """Check if camera can detect target.

        Args:
            target: Target to detect
            atmosphere: Current atmospheric conditions
            terrain: Terrain manager for line-of-sight checks

        Returns:
            Detection result with probability and metadata
        """
        target_pos = target.get_position()

        # Quick range check first
        if not self.is_in_range(target, atmosphere):
            return self._create_detection_result(target, False, 0.0)

        # Check if target is within field of view
        if not self._frustum.contains(target_pos):
            return self._create_detection_result(target, False, 0.0)

        # Check line of sight
        if not terrain.check_line_of_sight(self.config.position, target_pos):
            return self._create_detection_result(target, False, 0.0)

        # Calculate detection probability
        distance = self.config.position.distance_to(target_pos)
        probability = self._compute_detection_probability(target, distance, atmosphere)

        # Apply camera-specific adjustments
        probability = self._apply_camera_specific_factors(probability, target, atmosphere, distance)

        # Determine if detected based on threshold
        detected = probability >= self.config.detection_threshold

        return self._create_detection_result(target, detected, probability)

    def _apply_camera_specific_factors(self,
                                     base_probability: float,
                                     target: Target,
                                     atmosphere: AtmosphereState,
                                     distance: float) -> float:
        """Apply camera-specific detection factors.

        Args:
            base_probability: Base detection probability
            target: Target being detected
            atmosphere: Atmospheric conditions
            distance: Distance to target

        Returns:
            Adjusted probability
        """
        probability = base_probability

        # FOV factor: narrower FOV (more zoomed) = better detection
        # Baseline FOV is 60 degrees
        fov_factor = 60.0 / self.camera_config.fov_horizontal_deg
        fov_factor = min(2.0, fov_factor)  # Cap the benefit
        probability *= fov_factor

        # Angular resolution factor: closer to center of FOV = better detection
        # This would require more complex angular calculations for full implementation
        # For Phase 1, we'll use a simplified approach
        center_bias = 0.95  # Slight bias toward center detection
        probability *= center_bias

        # Stabilization factor: for moving targets
        target_velocity = target.get_velocity_vector()
        if target_velocity.magnitude() > 20:  # Fast-moving target
            probability *= 0.9  # Slight penalty for fast motion

        return min(1.0, probability)

    def get_camera_info(self) -> dict:
        """Get comprehensive camera information.

        Returns:
            Dictionary with camera-specific configuration and status
        """
        base_info = self.get_sensor_info()
        base_info.update({
            'orientation': {
                'azimuth_deg': self.camera_config.azimuth_deg,
                'elevation_deg': self.camera_config.elevation_deg
            },
            'field_of_view': {
                'horizontal_deg': self.camera_config.fov_horizontal_deg,
                'vertical_deg': self.camera_config.fov_vertical_deg
            },
            'mechanical_limits': {
                'min_elevation_deg': self.camera_config.min_elevation_deg,
                'max_elevation_deg': self.camera_config.max_elevation_deg
            },
            'movement_speeds': {
                'pan_speed_deg_s': self.camera_config.pan_speed_deg_s,
                'tilt_speed_deg_s': self.camera_config.tilt_speed_deg_s
            }
        })
        return base_info

    def get_coverage_info(self) -> dict:
        """Get information about camera coverage area.

        Returns:
            Dictionary with coverage area information
        """
        return {
            'center_position': {
                'x': self.config.position.x,
                'y': self.config.position.y,
                'z': self.config.position.z
            },
            'pointing_direction': {
                'azimuth_deg': self.camera_config.azimuth_deg,
                'elevation_deg': self.camera_config.elevation_deg
            },
            'coverage_area': {
                'max_range_m': self.config.max_range_m,
                'fov_horizontal_deg': self.camera_config.fov_horizontal_deg,
                'fov_vertical_deg': self.camera_config.fov_vertical_deg
            },
            'frustum_bounds': self._frustum.get_bounding_box().__dict__
        }

    def __str__(self) -> str:
        """String representation of camera."""
        return (f"Camera({self.config.sensor_id}, {self.config.sensor_type.value}, "
               f"az={self.camera_config.azimuth_deg:.1f}°, "
               f"el={self.camera_config.elevation_deg:.1f}°, "
               f"fov={self.camera_config.fov_horizontal_deg:.1f}°x"
               f"{self.camera_config.fov_vertical_deg:.1f}°, "
               f"range={self.config.max_range_m}m)")