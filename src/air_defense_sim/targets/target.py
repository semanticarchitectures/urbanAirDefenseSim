"""Target models and movement systems.

This module implements moving targets (aircraft, drones) with waypoint-based
navigation, speed control, and altitude management for the simulation.
"""

from dataclasses import dataclass
from typing import List, Optional
import math
from ..core.geometry import Point3D, Vector3D
from ..core.types import TargetType
from ..terrain.terrain_manager import TerrainManager


# Standard target characteristics based on real-world data
TARGET_PROFILES = {
    TargetType.SMALL_QUADCOPTER: {
        "size_m2": 0.1,
        "typical_speed_ms": 10,
        "max_speed_ms": 15,
        "typical_altitude_agl": 50,
        "max_altitude_agl": 120
    },
    TargetType.COMMERCIAL_DRONE: {
        "size_m2": 0.5,
        "typical_speed_ms": 15,
        "max_speed_ms": 20,
        "typical_altitude_agl": 100,
        "max_altitude_agl": 400
    },
    TargetType.FIXED_WING_UAV: {
        "size_m2": 2.0,
        "typical_speed_ms": 30,
        "max_speed_ms": 45,
        "typical_altitude_agl": 200,
        "max_altitude_agl": 1000
    },
    TargetType.SMALL_AIRCRAFT: {
        "size_m2": 10.0,
        "typical_speed_ms": 60,
        "max_speed_ms": 85,
        "typical_altitude_agl": 300,
        "max_altitude_agl": 3000
    },
    TargetType.HELICOPTER: {
        "size_m2": 20.0,
        "typical_speed_ms": 50,
        "max_speed_ms": 70,
        "typical_altitude_agl": 150,
        "max_altitude_agl": 2000
    },
}


@dataclass
class TargetConfig:
    """Configuration for a target.

    Args:
        target_id: Unique identifier for the target
        target_type: Type of target (affects default characteristics)
        size_m2: Effective size in square meters (visual/RCS cross-section)
        speed_ms: Speed in meters per second
        waypoints: List of waypoints to navigate through
        maintain_agl: If True, maintain constant height above ground
        altitude_agl: Height above ground when maintain_agl is True
        max_speed_ms: Maximum speed (for validation)
    """
    target_id: str
    target_type: TargetType
    size_m2: float
    speed_ms: float
    waypoints: List[Point3D]

    # Altitude behavior
    maintain_agl: bool = False
    altitude_agl: Optional[float] = None

    # Optional overrides
    max_speed_ms: Optional[float] = None

    def __post_init__(self):
        """Validate target configuration."""
        if not self.target_id:
            raise ValueError("Target ID cannot be empty")
        if self.size_m2 <= 0:
            raise ValueError("Target size must be positive")
        if self.speed_ms <= 0:
            raise ValueError("Target speed must be positive")
        if len(self.waypoints) < 2:
            raise ValueError("Target must have at least 2 waypoints")

        # Validate speed against target type limits
        profile = TARGET_PROFILES.get(self.target_type)
        if profile and self.speed_ms > profile["max_speed_ms"]:
            raise ValueError(f"Speed {self.speed_ms} m/s exceeds maximum for {self.target_type.value}")

        if self.maintain_agl and self.altitude_agl is None:
            # Use default altitude from profile
            profile = TARGET_PROFILES.get(self.target_type)
            if profile:
                self.altitude_agl = profile["typical_altitude_agl"]
            else:
                self.altitude_agl = 100.0  # Default fallback

        if self.maintain_agl and self.altitude_agl <= 0:
            raise ValueError("AGL altitude must be positive")


class Target:
    """Moving target in simulation.

    Represents an aircraft or drone moving through waypoints at constant speed
    with optional terrain-following behavior.

    Args:
        config: Target configuration
        terrain: Terrain manager for elevation queries
    """

    def __init__(self, config: TargetConfig, terrain: TerrainManager):
        """Initialize target.

        Args:
            config: Target configuration
            terrain: Terrain manager for elevation and AGL calculations
        """
        self.config = config
        self.terrain = terrain

        # Validate waypoints
        if len(config.waypoints) < 2:
            raise ValueError("Target requires at least 2 waypoints")

        # Movement state
        self.current_position: Point3D = self._adjust_initial_position(config.waypoints[0])
        self.current_waypoint_index: int = 0
        self.is_active: bool = True
        self.total_distance_traveled: float = 0.0
        self.time_elapsed: float = 0.0

        # Pre-compute path information
        self._total_path_distance = self._calculate_total_path_distance()
        self._leg_distances = self._calculate_leg_distances()

    def _adjust_initial_position(self, initial_waypoint: Point3D) -> Point3D:
        """Adjust initial position for AGL mode if needed.

        Args:
            initial_waypoint: Initial waypoint from config

        Returns:
            Adjusted position with correct altitude
        """
        if self.config.maintain_agl:
            terrain_height = self.terrain.get_elevation(initial_waypoint.x, initial_waypoint.y)
            adjusted_z = terrain_height + self.config.altitude_agl
            return Point3D(initial_waypoint.x, initial_waypoint.y, adjusted_z)
        else:
            return initial_waypoint

    def _calculate_total_path_distance(self) -> float:
        """Calculate total distance of waypoint path.

        Returns:
            Total path distance in meters
        """
        total = 0.0
        for i in range(len(self.config.waypoints) - 1):
            wp1 = self.config.waypoints[i]
            wp2 = self.config.waypoints[i + 1]
            total += wp1.distance_to(wp2)
        return total

    def _calculate_leg_distances(self) -> List[float]:
        """Calculate distance for each leg of the journey.

        Returns:
            List of distances for each waypoint-to-waypoint leg
        """
        distances = []
        for i in range(len(self.config.waypoints) - 1):
            wp1 = self.config.waypoints[i]
            wp2 = self.config.waypoints[i + 1]
            distances.append(wp1.distance_to(wp2))
        return distances

    def update(self, dt: float):
        """Update target position for time step.

        Args:
            dt: Time step in seconds
        """
        if not self.is_active:
            return

        self.time_elapsed += dt

        # Check if we've reached the end
        if self.current_waypoint_index >= len(self.config.waypoints) - 1:
            self.is_active = False
            return

        # Calculate distance to move this time step
        distance_to_move = self.config.speed_ms * dt

        # Move toward next waypoint
        self._move_towards_next_waypoint(distance_to_move)

    def _move_towards_next_waypoint(self, distance_to_move: float):
        """Move target towards next waypoint.

        Args:
            distance_to_move: Distance to travel in this update
        """
        while distance_to_move > 0 and self.is_active:
            if self.current_waypoint_index >= len(self.config.waypoints) - 1:
                self.is_active = False
                break

            # Get current and next waypoint
            next_wp_index = self.current_waypoint_index + 1
            next_wp = self.config.waypoints[next_wp_index]

            # Adjust next waypoint for AGL if needed
            if self.config.maintain_agl:
                terrain_height = self.terrain.get_elevation(next_wp.x, next_wp.y)
                next_wp = Point3D(next_wp.x, next_wp.y, terrain_height + self.config.altitude_agl)

            # Calculate distance to next waypoint
            distance_to_next = self.current_position.distance_to(next_wp)

            if distance_to_move >= distance_to_next:
                # We can reach the next waypoint
                self.current_position = next_wp
                self.total_distance_traveled += distance_to_next
                distance_to_move -= distance_to_next
                self.current_waypoint_index += 1

            else:
                # Move partway to next waypoint
                direction = Vector3D.from_points(self.current_position, next_wp)
                if direction.magnitude() > 0:
                    direction_normalized = direction.normalize()
                    movement = Vector3D(
                        direction_normalized.x * distance_to_move,
                        direction_normalized.y * distance_to_move,
                        direction_normalized.z * distance_to_move
                    )
                    self.current_position = Point3D(
                        self.current_position.x + movement.x,
                        self.current_position.y + movement.y,
                        self.current_position.z + movement.z
                    )

                    # Adjust for AGL if needed
                    if self.config.maintain_agl:
                        terrain_height = self.terrain.get_elevation(
                            self.current_position.x, self.current_position.y
                        )
                        self.current_position = Point3D(
                            self.current_position.x,
                            self.current_position.y,
                            terrain_height + self.config.altitude_agl
                        )

                self.total_distance_traveled += distance_to_move
                distance_to_move = 0

    def get_position(self) -> Point3D:
        """Get current position.

        Returns:
            Current position of the target
        """
        return self.current_position

    def get_effective_size(self) -> float:
        """Get effective size for detection calculations.

        Returns:
            Effective cross-sectional area in square meters
        """
        return self.config.size_m2

    def get_velocity_vector(self) -> Vector3D:
        """Get current velocity vector.

        Returns:
            Velocity vector (may be zero if target is inactive)
        """
        if not self.is_active or self.current_waypoint_index >= len(self.config.waypoints) - 1:
            return Vector3D(0, 0, 0)

        # Direction to next waypoint
        next_wp_index = self.current_waypoint_index + 1
        next_wp = self.config.waypoints[next_wp_index]

        # Adjust for AGL
        if self.config.maintain_agl:
            terrain_height = self.terrain.get_elevation(next_wp.x, next_wp.y)
            next_wp = Point3D(next_wp.x, next_wp.y, terrain_height + self.config.altitude_agl)

        direction = Vector3D.from_points(self.current_position, next_wp)
        if direction.magnitude() > 0:
            direction_normalized = direction.normalize()
            return Vector3D(
                direction_normalized.x * self.config.speed_ms,
                direction_normalized.y * self.config.speed_ms,
                direction_normalized.z * self.config.speed_ms
            )
        else:
            return Vector3D(0, 0, 0)

    def get_heading(self) -> float:
        """Get current heading in degrees.

        Returns:
            Heading in degrees (0 = North, 90 = East)
        """
        velocity = self.get_velocity_vector()
        if velocity.magnitude() == 0:
            return 0.0

        # Calculate heading from velocity vector
        heading_rad = math.atan2(velocity.x, velocity.y)
        heading_deg = math.degrees(heading_rad)

        # Normalize to [0, 360) range
        if heading_deg < 0:
            heading_deg += 360

        return heading_deg

    def get_altitude_agl(self) -> float:
        """Get current altitude above ground level.

        Returns:
            Altitude above ground in meters
        """
        terrain_height = self.terrain.get_elevation(self.current_position.x, self.current_position.y)
        return self.current_position.z - terrain_height

    def get_progress_info(self) -> dict:
        """Get information about target progress along path.

        Returns:
            Dictionary with progress information
        """
        progress_fraction = 0.0
        if self._total_path_distance > 0:
            progress_fraction = self.total_distance_traveled / self._total_path_distance

        return {
            'is_active': self.is_active,
            'current_waypoint': self.current_waypoint_index,
            'total_waypoints': len(self.config.waypoints),
            'distance_traveled_m': self.total_distance_traveled,
            'total_path_distance_m': self._total_path_distance,
            'progress_fraction': min(1.0, progress_fraction),
            'time_elapsed_s': self.time_elapsed,
            'average_speed_ms': (self.total_distance_traveled / max(self.time_elapsed, 0.001)),
            'altitude_agl_m': self.get_altitude_agl(),
            'heading_deg': self.get_heading()
        }

    def get_target_info(self) -> dict:
        """Get comprehensive target information.

        Returns:
            Dictionary with all target information
        """
        return {
            'id': self.config.target_id,
            'type': self.config.target_type.value,
            'size_m2': self.config.size_m2,
            'speed_ms': self.config.speed_ms,
            'position': {
                'x': self.current_position.x,
                'y': self.current_position.y,
                'z': self.current_position.z
            },
            'velocity': {
                'x': self.get_velocity_vector().x,
                'y': self.get_velocity_vector().y,
                'z': self.get_velocity_vector().z
            },
            'maintain_agl': self.config.maintain_agl,
            'altitude_agl': self.config.altitude_agl,
            'progress': self.get_progress_info()
        }

    def __str__(self) -> str:
        """String representation of target."""
        return (f"Target({self.config.target_id}, {self.config.target_type.value}, "
               f"pos=({self.current_position.x:.1f}, {self.current_position.y:.1f}, "
               f"{self.current_position.z:.1f}), active={self.is_active})")

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"Target(config={self.config}, current_position={self.current_position}, "
               f"active={self.is_active}, waypoint_index={self.current_waypoint_index})")