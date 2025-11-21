"""Coordinate system management for simulation area.

This module manages coordinate transformations between different reference systems
and handles simulation area bounds checking. The primary coordinate system is
local East-North-Up (ENU) Cartesian coordinates.
"""

from typing import Tuple
import math
from .geometry import Point3D


class CoordinateSystem:
    """Manages coordinate transformations for simulation area.

    The simulation uses a local ENU (East-North-Up) Cartesian coordinate system
    with an optional geodetic origin for lat/lon conversions.

    Args:
        area_bounds: Simulation area boundaries (x_min, x_max, y_min, y_max) in meters
        origin_lat: Latitude of coordinate system origin in degrees (optional)
        origin_lon: Longitude of coordinate system origin in degrees (optional)
    """

    def __init__(self,
                 area_bounds: Tuple[float, float, float, float],
                 origin_lat: float = 0.0,
                 origin_lon: float = 0.0):
        """Initialize coordinate system.

        Args:
            area_bounds: (x_min, x_max, y_min, y_max) in meters
            origin_lat: Latitude of coordinate system origin (optional)
            origin_lon: Longitude of coordinate system origin (optional)
        """
        self.x_min, self.x_max, self.y_min, self.y_max = area_bounds
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon

        # Validate bounds
        if self.x_min >= self.x_max:
            raise ValueError("x_min must be less than x_max")
        if self.y_min >= self.y_max:
            raise ValueError("y_min must be less than y_max")

        # Pre-compute area properties
        self.width = self.x_max - self.x_min
        self.height = self.y_max - self.y_min
        self.area_km2 = (self.width * self.height) / 1_000_000  # Convert m² to km²

    def is_in_bounds(self, point: Point3D) -> bool:
        """Check if point is within simulation area boundaries.

        Args:
            point: Point to check

        Returns:
            True if point is within bounds (ignores Z coordinate)
        """
        return (self.x_min <= point.x <= self.x_max and
                self.y_min <= point.y <= self.y_max)

    def clamp_to_bounds(self, point: Point3D) -> Point3D:
        """Clamp point coordinates to simulation boundaries.

        Args:
            point: Point to clamp

        Returns:
            New point with coordinates clamped to bounds (Z unchanged)
        """
        clamped_x = max(self.x_min, min(self.x_max, point.x))
        clamped_y = max(self.y_min, min(self.y_max, point.y))
        return Point3D(clamped_x, clamped_y, point.z)

    def get_center(self) -> Point3D:
        """Get center point of simulation area.

        Returns:
            Center point with Z=0
        """
        center_x = (self.x_min + self.x_max) / 2
        center_y = (self.y_min + self.y_max) / 2
        return Point3D(center_x, center_y, 0.0)

    def get_area_info(self) -> dict:
        """Get summary information about the simulation area.

        Returns:
            Dictionary with area dimensions and properties
        """
        return {
            'width_m': self.width,
            'height_m': self.height,
            'area_km2': self.area_km2,
            'bounds': {
                'x_min': self.x_min,
                'x_max': self.x_max,
                'y_min': self.y_min,
                'y_max': self.y_max
            },
            'center': {
                'x': (self.x_min + self.x_max) / 2,
                'y': (self.y_min + self.y_max) / 2
            }
        }

    # Optional geographic coordinate conversions (simplified for Phase 1)

    def latlon_to_local(self, lat: float, lon: float) -> Tuple[float, float]:
        """Convert latitude/longitude to local x/y coordinates.

        Uses simple equirectangular projection. For Phase 1, this is a
        simplified implementation suitable for small areas.

        Args:
            lat: Latitude in degrees
            lon: Longitude in degrees

        Returns:
            (x, y) coordinates in meters relative to origin

        Note:
            This is a simplified conversion. For accurate large-area simulations,
            a proper map projection should be used.
        """
        # Earth radius in meters (approximate)
        EARTH_RADIUS = 6378137.0

        # Convert to radians
        lat_rad = math.radians(lat)
        lon_rad = math.radians(lon)
        origin_lat_rad = math.radians(self.origin_lat)
        origin_lon_rad = math.radians(self.origin_lon)

        # Simple equirectangular projection
        # x = R * (lon - origin_lon) * cos(origin_lat)
        # y = R * (lat - origin_lat)
        x = EARTH_RADIUS * (lon_rad - origin_lon_rad) * math.cos(origin_lat_rad)
        y = EARTH_RADIUS * (lat_rad - origin_lat_rad)

        return (x, y)

    def local_to_latlon(self, x: float, y: float) -> Tuple[float, float]:
        """Convert local x/y coordinates to latitude/longitude.

        Args:
            x: Local X coordinate in meters
            y: Local Y coordinate in meters

        Returns:
            (latitude, longitude) in degrees

        Note:
            This is a simplified conversion. For accurate large-area simulations,
            a proper map projection should be used.
        """
        # Earth radius in meters (approximate)
        EARTH_RADIUS = 6378137.0

        origin_lat_rad = math.radians(self.origin_lat)
        origin_lon_rad = math.radians(self.origin_lon)

        # Inverse equirectangular projection
        lat_rad = origin_lat_rad + (y / EARTH_RADIUS)
        lon_rad = origin_lon_rad + (x / (EARTH_RADIUS * math.cos(origin_lat_rad)))

        return (math.degrees(lat_rad), math.degrees(lon_rad))

    def distance_to_boundary(self, point: Point3D) -> float:
        """Calculate minimum distance from point to simulation boundary.

        Args:
            point: Point to check

        Returns:
            Minimum distance to boundary in meters (negative if outside bounds)
        """
        if not self.is_in_bounds(point):
            # Point is outside - calculate distance to closest boundary
            dx_min = max(0, self.x_min - point.x)
            dx_max = max(0, point.x - self.x_max)
            dy_min = max(0, self.y_min - point.y)
            dy_max = max(0, point.y - self.y_max)

            dx = max(dx_min, dx_max)
            dy = max(dy_min, dy_max)

            return -math.sqrt(dx*dx + dy*dy)  # Negative indicates outside

        else:
            # Point is inside - find minimum distance to any boundary
            distances = [
                point.x - self.x_min,  # Distance to left boundary
                self.x_max - point.x,  # Distance to right boundary
                point.y - self.y_min,  # Distance to bottom boundary
                self.y_max - point.y   # Distance to top boundary
            ]
            return min(distances)

    def __str__(self) -> str:
        """String representation of coordinate system."""
        return (f"CoordinateSystem(bounds=({self.x_min}, {self.x_max}, "
               f"{self.y_min}, {self.y_max}), area={self.area_km2:.1f} km²)")

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"CoordinateSystem(area_bounds=({self.x_min}, {self.x_max}, "
               f"{self.y_min}, {self.y_max}), origin_lat={self.origin_lat}, "
               f"origin_lon={self.origin_lon})")