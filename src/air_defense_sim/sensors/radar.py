"""Radar sensor implementation with omnidirectional coverage.

This module implements radar sensors with 360-degree azimuth coverage,
elevation limits, and weather-resistant detection capabilities.
"""

from dataclasses import dataclass
from .sensor_base import SensorBase, SensorConfig, DetectionResult
from ..core.geometry import Point3D, calculate_azimuth, calculate_elevation
from ..core.types import SensorType
from ..targets.target import Target
from ..atmosphere.atmosphere import AtmosphereState
from ..terrain.terrain_manager import TerrainManager


@dataclass
class RadarConfig(SensorConfig):
    """Radar-specific configuration extending base sensor config.

    Args:
        azimuth_coverage_deg: Azimuth coverage in degrees (typically 360)
        elevation_coverage_deg: Maximum elevation coverage in degrees
        min_elevation_deg: Minimum elevation angle (radar horizon)
        max_elevation_deg: Maximum elevation angle
        beam_width_deg: Radar beam width in degrees (affects resolution)
        pulse_repetition_freq: PRF in Hz (affects range and velocity measurement)
        update_rate_hz: Radar update/scan rate in Hz
    """
    # Coverage parameters
    azimuth_coverage_deg: float = 360.0
    elevation_coverage_deg: float = 90.0

    # Elevation limits
    min_elevation_deg: float = 0.0  # Radar horizon
    max_elevation_deg: float = 90.0

    # Technical parameters
    beam_width_deg: float = 2.0
    pulse_repetition_freq: float = 1000.0
    update_rate_hz: float = 1.0

    def __post_init__(self):
        """Validate radar configuration."""
        super().__post_init__()

        # Validate coverage
        if not 0 < self.azimuth_coverage_deg <= 360:
            raise ValueError("Azimuth coverage must be between 0 and 360 degrees")
        if not 0 < self.elevation_coverage_deg <= 90:
            raise ValueError("Elevation coverage must be between 0 and 90 degrees")

        # Validate elevation limits
        if self.min_elevation_deg < -10 or self.min_elevation_deg > 45:
            raise ValueError("Minimum elevation should be between -10 and 45 degrees")
        if self.max_elevation_deg < self.min_elevation_deg:
            raise ValueError("Maximum elevation must be greater than minimum")

        # Validate technical parameters
        if self.beam_width_deg <= 0 or self.beam_width_deg > 45:
            raise ValueError("Beam width must be between 0 and 45 degrees")
        if self.pulse_repetition_freq <= 0:
            raise ValueError("PRF must be positive")
        if self.update_rate_hz <= 0 or self.update_rate_hz > 100:
            raise ValueError("Update rate must be between 0 and 100 Hz")


class Radar(SensorBase):
    """Radar sensor with omnidirectional coverage.

    Implements radar detection with 360-degree azimuth coverage, elevation
    limits, and weather-resistant performance characteristics.

    Args:
        config: Radar configuration
    """

    def __init__(self, config: RadarConfig):
        """Initialize radar sensor.

        Args:
            config: Radar configuration
        """
        super().__init__(config)
        self.radar_config = config

        # Radar state
        self.last_scan_time = 0.0
        self.current_azimuth = 0.0  # For scanning radars

    def can_detect(self,
                   target: Target,
                   atmosphere: AtmosphereState,
                   terrain: TerrainManager) -> DetectionResult:
        """Check if radar can detect target.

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

        # Check elevation coverage
        elevation = calculate_elevation(self.config.position, target_pos)
        if (elevation < self.radar_config.min_elevation_deg or
            elevation > self.radar_config.max_elevation_deg):
            return self._create_detection_result(target, False, 0.0)

        # Check azimuth coverage (for directional radars)
        if self.radar_config.azimuth_coverage_deg < 360:
            azimuth = calculate_azimuth(self.config.position, target_pos)
            # For simplicity, assume radar points North and covers symmetrically
            half_coverage = self.radar_config.azimuth_coverage_deg / 2
            if not (-half_coverage <= azimuth <= half_coverage or
                    360 - half_coverage <= azimuth <= 360):
                return self._create_detection_result(target, False, 0.0)

        # Check line of sight (radar affected by terrain and large obstacles)
        if not terrain.check_line_of_sight(self.config.position, target_pos):
            return self._create_detection_result(target, False, 0.0)

        # Calculate detection probability
        distance = self.config.position.distance_to(target_pos)
        probability = self._compute_detection_probability(target, distance, atmosphere)

        # Apply radar-specific adjustments
        probability = self._apply_radar_specific_factors(probability, target, atmosphere, distance)

        # Determine if detected based on threshold
        detected = probability >= self.config.detection_threshold

        return self._create_detection_result(target, detected, probability)

    def _apply_radar_specific_factors(self,
                                    base_probability: float,
                                    target: Target,
                                    atmosphere: AtmosphereState,
                                    distance: float) -> float:
        """Apply radar-specific detection factors.

        Args:
            base_probability: Base detection probability
            target: Target being detected
            atmosphere: Atmospheric conditions
            distance: Distance to target

        Returns:
            Adjusted probability
        """
        probability = base_probability

        # Radar Cross Section (RCS) factor
        # Different target types have different radar signatures
        rcs_factors = {
            'small_quadcopter': 0.7,    # Small RCS, harder to detect
            'commercial_drone': 0.8,     # Moderate RCS
            'fixed_wing_uav': 0.9,      # Good RCS
            'small_aircraft': 1.0,       # Standard RCS
            'helicopter': 1.1           # Large RCS with rotor modulation
        }

        target_type = target.config.target_type.value
        rcs_factor = rcs_factors.get(target_type, 1.0)
        probability *= rcs_factor

        # Doppler effect: moving targets are easier to detect
        target_velocity = target.get_velocity_vector()
        velocity_magnitude = target_velocity.magnitude()

        if velocity_magnitude > 5:  # Moving target
            # Calculate radial velocity component
            target_pos = target.get_position()
            range_vector = target_pos - self.config.position
            if range_vector.magnitude() > 0:
                range_unit_vector = Vector3D(
                    range_vector.x / range_vector.magnitude(),
                    range_vector.y / range_vector.magnitude(),
                    range_vector.z / range_vector.magnitude()
                )
                radial_velocity = abs(target_velocity.dot(range_unit_vector))

                if radial_velocity > 1:  # Significant radial motion
                    doppler_factor = min(1.2, 1.0 + radial_velocity / 50)
                    probability *= doppler_factor
        else:
            # Stationary or very slow targets are harder for radar to detect
            probability *= 0.8

        # Altitude factor: very low altitude targets suffer from ground clutter
        altitude_agl = target.get_altitude_agl()
        if altitude_agl < 50:  # Very low altitude
            ground_clutter_factor = 0.6 + (altitude_agl / 50) * 0.4
            probability *= ground_clutter_factor

        # Beam width factor: narrower beam = better detection at cost of coverage
        if self.radar_config.beam_width_deg < 5:
            beam_factor = 5.0 / self.radar_config.beam_width_deg
            beam_factor = min(1.5, beam_factor)  # Cap the benefit
            probability *= beam_factor

        # Weather effects (additional to atmospheric factors)
        if atmosphere.weather.value in ['rain', 'snow']:
            # Heavy precipitation can cause radar clutter
            weather_clutter_factor = 0.9
            probability *= weather_clutter_factor

        return min(1.0, probability)

    def get_radar_info(self) -> dict:
        """Get comprehensive radar information.

        Returns:
            Dictionary with radar-specific configuration and status
        """
        base_info = self.get_sensor_info()
        base_info.update({
            'coverage': {
                'azimuth_coverage_deg': self.radar_config.azimuth_coverage_deg,
                'elevation_coverage_deg': self.radar_config.elevation_coverage_deg,
                'min_elevation_deg': self.radar_config.min_elevation_deg,
                'max_elevation_deg': self.radar_config.max_elevation_deg
            },
            'technical_specs': {
                'beam_width_deg': self.radar_config.beam_width_deg,
                'pulse_repetition_freq': self.radar_config.pulse_repetition_freq,
                'update_rate_hz': self.radar_config.update_rate_hz
            },
            'current_state': {
                'last_scan_time': self.last_scan_time,
                'current_azimuth': self.current_azimuth
            }
        })
        return base_info

    def get_coverage_volume(self) -> dict:
        """Get information about radar coverage volume.

        Returns:
            Dictionary with coverage volume information
        """
        return {
            'center_position': {
                'x': self.config.position.x,
                'y': self.config.position.y,
                'z': self.config.position.z
            },
            'coverage_shape': 'cylindrical' if self.radar_config.azimuth_coverage_deg >= 360 else 'sector',
            'dimensions': {
                'max_range_m': self.config.max_range_m,
                'azimuth_coverage_deg': self.radar_config.azimuth_coverage_deg,
                'elevation_coverage_deg': self.radar_config.elevation_coverage_deg,
                'min_elevation_deg': self.radar_config.min_elevation_deg,
                'max_elevation_deg': self.radar_config.max_elevation_deg
            }
        }

    def update_scan(self, dt: float):
        """Update radar scan state for scanning radars.

        Args:
            dt: Time step in seconds
        """
        self.last_scan_time += dt

        # For scanning radars, update azimuth position
        if self.radar_config.azimuth_coverage_deg < 360:
            scan_rate = self.radar_config.update_rate_hz * 360  # degrees per second
            self.current_azimuth = (self.current_azimuth + scan_rate * dt) % 360

    def is_target_in_current_beam(self, target: Target) -> bool:
        """Check if target is in current radar beam (for scanning radars).

        Args:
            target: Target to check

        Returns:
            True if target is in current beam
        """
        if self.radar_config.azimuth_coverage_deg >= 360:
            return True  # Omnidirectional radar

        target_azimuth = calculate_azimuth(self.config.position, target.get_position())
        beam_half_width = self.radar_config.beam_width_deg / 2

        # Check if target azimuth is within current beam
        azimuth_diff = abs(target_azimuth - self.current_azimuth)
        azimuth_diff = min(azimuth_diff, 360 - azimuth_diff)  # Handle wraparound

        return azimuth_diff <= beam_half_width

    def __str__(self) -> str:
        """String representation of radar."""
        coverage = f"{self.radar_config.azimuth_coverage_deg}°" if self.radar_config.azimuth_coverage_deg < 360 else "360°"
        return (f"Radar({self.config.sensor_id}, "
               f"coverage={coverage}, "
               f"el={self.radar_config.min_elevation_deg}°-{self.radar_config.max_elevation_deg}°, "
               f"range={self.config.max_range_m}m, "
               f"beam={self.radar_config.beam_width_deg:.1f}°)")


# Import Vector3D for radar calculations
from ..core.geometry import Vector3D