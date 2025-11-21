"""Core geometric primitives and utilities for 3D spatial calculations.

This module provides the fundamental geometric classes and functions used throughout
the air defense simulation system, including 3D points, vectors, bounding boxes,
and view frustum calculations for camera sensors.
"""

from dataclasses import dataclass
import numpy as np
from typing import Tuple, Optional
import math


@dataclass
class Point3D:
    """3D point in local ENU (East-North-Up) coordinates.

    Args:
        x: meters East
        y: meters North
        z: meters Up (height above reference)
    """
    x: float
    y: float
    z: float

    def distance_to(self, other: 'Point3D') -> float:
        """Calculate Euclidean distance to another point.

        Args:
            other: Target point

        Returns:
            Distance in meters
        """
        dx = self.x - other.x
        dy = self.y - other.y
        dz = self.z - other.z
        return math.sqrt(dx*dx + dy*dy + dz*dz)

    def distance_2d_to(self, other: 'Point3D') -> float:
        """Calculate 2D distance (ignoring z coordinate).

        Args:
            other: Target point

        Returns:
            2D distance in meters
        """
        dx = self.x - other.x
        dy = self.y - other.y
        return math.sqrt(dx*dx + dy*dy)

    def to_array(self) -> np.ndarray:
        """Convert to numpy array for vector operations.

        Returns:
            3-element numpy array [x, y, z]
        """
        return np.array([self.x, self.y, self.z])

    def __add__(self, other):
        """Vector addition with another Point3D or Vector3D."""
        if hasattr(other, 'x') and hasattr(other, 'y') and hasattr(other, 'z'):
            return Point3D(self.x + other.x, self.y + other.y, self.z + other.z)
        raise TypeError(f"Cannot add Point3D and {type(other)}")

    def __sub__(self, other):
        """Vector subtraction with another Point3D, returns Vector3D."""
        if isinstance(other, Point3D):
            return Vector3D(self.x - other.x, self.y - other.y, self.z - other.z)
        raise TypeError(f"Cannot subtract {type(other)} from Point3D")


@dataclass
class Vector3D:
    """3D vector for directional calculations.

    Args:
        x: X component
        y: Y component
        z: Z component
    """
    x: float
    y: float
    z: float

    def magnitude(self) -> float:
        """Calculate vector magnitude (length).

        Returns:
            Vector magnitude
        """
        return math.sqrt(self.x*self.x + self.y*self.y + self.z*self.z)

    def normalize(self) -> 'Vector3D':
        """Return normalized (unit) vector.

        Returns:
            Unit vector in same direction

        Raises:
            ValueError: If vector magnitude is zero
        """
        mag = self.magnitude()
        if mag == 0:
            raise ValueError("Cannot normalize zero vector")
        return Vector3D(self.x / mag, self.y / mag, self.z / mag)

    def dot(self, other: 'Vector3D') -> float:
        """Calculate dot product with another vector.

        Args:
            other: Vector to dot with

        Returns:
            Dot product result
        """
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: 'Vector3D') -> 'Vector3D':
        """Calculate cross product with another vector.

        Args:
            other: Vector to cross with

        Returns:
            Cross product vector
        """
        return Vector3D(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )

    @classmethod
    def from_points(cls, p1: Point3D, p2: Point3D) -> 'Vector3D':
        """Create vector from two points (p2 - p1).

        Args:
            p1: Start point
            p2: End point

        Returns:
            Vector pointing from p1 to p2
        """
        return cls(p2.x - p1.x, p2.y - p1.y, p2.z - p1.z)


class BoundingBox:
    """Axis-aligned bounding box for spatial containment tests.

    Args:
        x_min: Minimum X coordinate
        x_max: Maximum X coordinate
        y_min: Minimum Y coordinate
        y_max: Maximum Y coordinate
        z_min: Minimum Z coordinate (default 0.0)
        z_max: Maximum Z coordinate (default 1000.0)
    """

    def __init__(self, x_min: float, x_max: float,
                 y_min: float, y_max: float,
                 z_min: float = 0.0, z_max: float = 1000.0):
        self.x_min = x_min
        self.x_max = x_max
        self.y_min = y_min
        self.y_max = y_max
        self.z_min = z_min
        self.z_max = z_max

    def contains(self, point: Point3D) -> bool:
        """Check if point is inside bounding box.

        Args:
            point: Point to test

        Returns:
            True if point is inside box
        """
        return (self.x_min <= point.x <= self.x_max and
                self.y_min <= point.y <= self.y_max and
                self.z_min <= point.z <= self.z_max)

    def intersects(self, other: 'BoundingBox') -> bool:
        """Check if this box intersects with another box.

        Args:
            other: Other bounding box

        Returns:
            True if boxes intersect
        """
        return not (other.x_max < self.x_min or other.x_min > self.x_max or
                   other.y_max < self.y_min or other.y_min > self.y_max or
                   other.z_max < self.z_min or other.z_min > self.z_max)

    def expand(self, margin: float) -> 'BoundingBox':
        """Return expanded bounding box.

        Args:
            margin: Amount to expand in all directions

        Returns:
            New expanded bounding box
        """
        return BoundingBox(
            self.x_min - margin, self.x_max + margin,
            self.y_min - margin, self.y_max + margin,
            self.z_min - margin, self.z_max + margin
        )


def calculate_azimuth(from_point: Point3D, to_point: Point3D) -> float:
    """Calculate azimuth angle from one point to another.

    Args:
        from_point: Observer position
        to_point: Target position

    Returns:
        Azimuth angle in degrees (0 = North, 90 = East, 180 = South, 270 = West)
    """
    dx = to_point.x - from_point.x  # East
    dy = to_point.y - from_point.y  # North

    # atan2 returns angle from +X axis, we want from +Y (North)
    angle_rad = math.atan2(dx, dy)
    angle_deg = math.degrees(angle_rad)

    # Normalize to [0, 360) range
    if angle_deg < 0:
        angle_deg += 360

    return angle_deg


def calculate_elevation(from_point: Point3D, to_point: Point3D) -> float:
    """Calculate elevation angle from one point to another.

    Args:
        from_point: Observer position
        to_point: Target position

    Returns:
        Elevation angle in degrees (0 = horizontal, 90 = straight up, -90 = straight down)
    """
    horizontal_distance = from_point.distance_2d_to(to_point)
    vertical_distance = to_point.z - from_point.z

    if horizontal_distance == 0:
        # Directly above or below
        return 90.0 if vertical_distance > 0 else -90.0

    angle_rad = math.atan2(vertical_distance, horizontal_distance)
    return math.degrees(angle_rad)


class ViewFrustum:
    """Camera view frustum for visibility testing.

    Represents the 3D volume that a camera can see, defined by position,
    orientation, field of view, and maximum range.

    Args:
        position: Camera position
        azimuth: Heading in degrees (0 = North)
        elevation: Look angle in degrees (0 = horizon)
        fov_horizontal: Horizontal field of view in degrees
        fov_vertical: Vertical field of view in degrees
        max_range: Maximum detection range in meters
    """

    def __init__(self, position: Point3D, azimuth: float, elevation: float,
                 fov_horizontal: float, fov_vertical: float, max_range: float):
        self.position = position
        self.azimuth = azimuth
        self.elevation = elevation
        self.fov_horizontal = fov_horizontal
        self.fov_vertical = fov_vertical
        self.max_range = max_range

        # Pre-compute frustum parameters
        self._update_frustum()

    def _update_frustum(self):
        """Pre-compute frustum geometry for efficient containment testing."""
        # Convert angles to radians
        az_rad = math.radians(self.azimuth)
        el_rad = math.radians(self.elevation)

        # Camera forward direction (unit vector)
        self.forward = Vector3D(
            math.sin(az_rad) * math.cos(el_rad),  # East component
            math.cos(az_rad) * math.cos(el_rad),  # North component
            math.sin(el_rad)                      # Up component
        )

        # Half-angles for FOV
        self.half_fov_h = math.radians(self.fov_horizontal / 2)
        self.half_fov_v = math.radians(self.fov_vertical / 2)

    def contains(self, point: Point3D) -> bool:
        """Check if point is inside view frustum.

        Args:
            point: Point to test

        Returns:
            True if point is visible within frustum
        """
        # Vector from camera to point
        to_point = Vector3D.from_points(self.position, point)

        # Check if within range
        distance = to_point.magnitude()
        if distance > self.max_range or distance == 0:
            return False

        # Normalize direction to point
        to_point_normalized = to_point.normalize()

        # Calculate angle between camera forward and direction to point
        dot_product = self.forward.dot(to_point_normalized)

        # Clamp dot product to avoid numerical errors
        dot_product = max(-1.0, min(1.0, dot_product))

        angle_to_point = math.acos(dot_product)

        # For simplified frustum, use maximum of horizontal/vertical FOV
        # More accurate would compute separate horizontal/vertical angles
        max_half_fov = max(self.half_fov_h, self.half_fov_v)

        return angle_to_point <= max_half_fov

    def get_bounding_box(self) -> BoundingBox:
        """Get conservative bounding box for frustum.

        Returns:
            Bounding box that contains entire frustum volume
        """
        # Conservative approach: sphere around camera position
        margin = self.max_range
        return BoundingBox(
            self.position.x - margin,
            self.position.x + margin,
            self.position.y - margin,
            self.position.y + margin,
            self.position.z - margin,
            self.position.z + margin
        )