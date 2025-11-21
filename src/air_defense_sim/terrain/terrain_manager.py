"""Terrain elevation and obstacle management.

This module handles terrain elevation queries, building obstacles, and
line-of-sight calculations for the air defense simulation.
"""

from typing import List, Optional
import math
from ..core.geometry import Point3D, BoundingBox


class Building:
    """Simple building representation for urban environments.

    Args:
        center: Building center point (ground level)
        width: Width in meters (East-West dimension)
        length: Length in meters (North-South dimension)
        height: Height in meters above ground
        rotation: Rotation in degrees from North (0 = aligned with N-S)
    """

    def __init__(self,
                 center: Point3D,
                 width: float,
                 length: float,
                 height: float,
                 rotation: float = 0.0):
        """Initialize building.

        Args:
            center: Building center point (at ground level)
            width: Width in meters (East-West when rotation=0)
            length: Length in meters (North-South when rotation=0)
            height: Height in meters above ground
            rotation: Rotation in degrees from North
        """
        self.center = center
        self.width = width
        self.length = length
        self.height = height
        self.rotation = rotation

        # Validate dimensions
        if width <= 0 or length <= 0 or height <= 0:
            raise ValueError("Building dimensions must be positive")

        # Pre-compute bounding box for efficiency
        self._bounding_box = self._calculate_bounding_box()

    def _calculate_bounding_box(self) -> BoundingBox:
        """Calculate axis-aligned bounding box for building.

        For Phase 1, we use a simple approach that encompasses the
        rotated building with an axis-aligned box.

        Returns:
            Conservative bounding box containing the building
        """
        # For rotated rectangles, the AABB is larger than the original
        rot_rad = math.radians(self.rotation)
        cos_rot = abs(math.cos(rot_rad))
        sin_rot = abs(math.sin(rot_rad))

        # Rotated width and height of bounding box
        bb_width = self.width * cos_rot + self.length * sin_rot
        bb_length = self.width * sin_rot + self.length * cos_rot

        half_width = bb_width / 2
        half_length = bb_length / 2

        return BoundingBox(
            self.center.x - half_width,
            self.center.x + half_width,
            self.center.y - half_length,
            self.center.y + half_length,
            self.center.z,
            self.center.z + self.height
        )

    def get_bounding_box(self) -> BoundingBox:
        """Get building bounding box.

        Returns:
            Axis-aligned bounding box containing the building
        """
        return self._bounding_box

    def contains_point_2d(self, point: Point3D) -> bool:
        """Check if point is inside building footprint (ignoring height).

        For Phase 1, this uses a simplified rectangular check.
        Phase 3 will implement proper rotated rectangle intersection.

        Args:
            point: Point to test

        Returns:
            True if point is inside building footprint
        """
        # Simple axis-aligned check for Phase 1
        # TODO Phase 3: Implement proper rotated rectangle test
        return self._bounding_box.contains(Point3D(point.x, point.y, self.center.z))

    def get_height_at(self, x: float, y: float) -> float:
        """Get building height at given X,Y coordinates.

        Args:
            x: X coordinate
            y: Y coordinate

        Returns:
            Building height if point is inside footprint, 0 otherwise
        """
        if self.contains_point_2d(Point3D(x, y, 0)):
            return self.height
        return 0.0

    def __str__(self) -> str:
        """String representation of building."""
        return (f"Building(center=({self.center.x:.1f}, {self.center.y:.1f}), "
               f"size={self.width:.1f}x{self.length:.1f}x{self.height:.1f}m)")


class TerrainManager:
    """Manages terrain elevation and obstacles.

    Handles terrain elevation queries, building obstacles, and line-of-sight
    calculations. Phase 1 implements flat terrain with simple building support.

    Args:
        base_elevation: Base terrain elevation in meters MSL
        resolution: Grid resolution in meters (for future DEM support)
    """

    def __init__(self,
                 base_elevation: float = 0.0,
                 resolution: float = 10.0):
        """Initialize terrain manager.

        Args:
            base_elevation: Base terrain elevation in meters MSL
            resolution: Grid resolution in meters (for future DEM)
        """
        self.base_elevation = base_elevation
        self.resolution = resolution
        self.buildings: List[Building] = []

        # Spatial indexing for buildings (Phase 3)
        self._building_index = None  # TODO: Implement spatial index

    def get_elevation(self, x: float, y: float) -> float:
        """Get terrain elevation at point (x, y).

        Phase 1: Returns constant base_elevation
        Phase 3: Will interpolate from DEM data

        Args:
            x: X coordinate in meters
            y: Y coordinate in meters

        Returns:
            Terrain elevation in meters MSL
        """
        return self.base_elevation

    def get_surface_height(self, x: float, y: float) -> float:
        """Get height of highest surface (terrain or building) at point.

        Args:
            x: X coordinate in meters
            y: Y coordinate in meters

        Returns:
            Height of highest surface at this point
        """
        terrain_height = self.get_elevation(x, y)
        max_building_height = 0.0

        # Check all buildings (Phase 3: use spatial index)
        for building in self.buildings:
            building_height = building.get_height_at(x, y)
            if building_height > max_building_height:
                max_building_height = building_height

        return terrain_height + max_building_height

    def add_building(self, building: Building):
        """Add building obstacle to terrain.

        Args:
            building: Building to add
        """
        self.buildings.append(building)
        # TODO Phase 3: Update spatial index

    def remove_building(self, building: Building):
        """Remove building from terrain.

        Args:
            building: Building to remove
        """
        if building in self.buildings:
            self.buildings.remove(building)
            # TODO Phase 3: Update spatial index

    def clear_buildings(self):
        """Remove all buildings from terrain."""
        self.buildings.clear()
        # TODO Phase 3: Clear spatial index

    def check_line_of_sight(self, p1: Point3D, p2: Point3D) -> bool:
        """Check if there is line-of-sight between two points.

        Phase 1: Always returns True (no occlusion)
        Phase 3: Will implement ray marching with terrain and building intersection

        Args:
            p1: First point (e.g., sensor position)
            p2: Second point (e.g., target position)

        Returns:
            True if line-of-sight exists between points
        """
        # Phase 1 implementation: No occlusion
        return True

    def get_height_above_ground(self, point: Point3D) -> float:
        """Get height of point above ground level (terrain or building).

        Args:
            point: Point to check

        Returns:
            Height above the surface in meters
        """
        surface_height = self.get_surface_height(point.x, point.y)
        return point.z - surface_height

    def is_underground(self, point: Point3D) -> bool:
        """Check if point is below ground/building surface.

        Args:
            point: Point to check

        Returns:
            True if point is below surface
        """
        return self.get_height_above_ground(point) < 0

    def get_buildings_in_area(self, bbox: BoundingBox) -> List[Building]:
        """Get all buildings that intersect with given bounding box.

        Args:
            bbox: Bounding box to search

        Returns:
            List of buildings intersecting the area
        """
        result = []
        for building in self.buildings:
            if building.get_bounding_box().intersects(bbox):
                result.append(building)
        return result

    def get_terrain_info(self) -> dict:
        """Get summary information about terrain.

        Returns:
            Dictionary with terrain properties
        """
        return {
            'base_elevation_m': self.base_elevation,
            'resolution_m': self.resolution,
            'num_buildings': len(self.buildings),
            'building_heights': [b.height for b in self.buildings],
            'max_building_height': max([b.height for b in self.buildings], default=0.0)
        }

    # Phase 3 methods (stubs for now)

    def _ray_intersects_building(self, p1: Point3D, p2: Point3D, building: Building) -> bool:
        """Check if ray from p1 to p2 intersects building.

        Phase 3 implementation will perform proper ray-box intersection test.

        Args:
            p1: Ray start point
            p2: Ray end point
            building: Building to test

        Returns:
            True if ray intersects building
        """
        # Phase 3: Implement ray-box intersection
        return False

    def _ray_march_terrain(self, p1: Point3D, p2: Point3D) -> bool:
        """Check terrain intersection using ray marching.

        Phase 3 implementation will sample elevation along ray.

        Args:
            p1: Ray start point
            p2: Ray end point

        Returns:
            True if ray intersects terrain
        """
        # Phase 3: Implement ray marching
        return False

    def __str__(self) -> str:
        """String representation of terrain manager."""
        return (f"TerrainManager(base_elevation={self.base_elevation}m, "
               f"{len(self.buildings)} buildings)")

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"TerrainManager(base_elevation={self.base_elevation}, "
               f"resolution={self.resolution}, buildings={len(self.buildings)})")