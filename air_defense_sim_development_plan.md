# Urban Air Defense Simulation - Software Development Plan
## For Implementation by Claude Code

**Target System**: Python-based simulation for detecting low-flying aircraft and drones  
**Architecture**: Monolithic Python package with MCP server interface  
**Deployment**: Local execution alongside LLM agent  
**Development Timeline**: 8 weeks (4 phases)

---

## Project Overview

### Purpose
Develop a simulation tool that models an urban air defense system with multiple sensors (radars and cameras) detecting small aircraft and drones over a 100 km² defended area. The simulation will be controlled via MCP (Model Context Protocol) by an LLM agent that configures scenarios, runs simulations, and analyzes results.

### Key Requirements
1. Geometric line-of-sight detection (terrain occlusion)
2. Basic atmospheric effects (day/night, weather)
3. Pan/tilt/zoom camera control
4. Simple detection model (size, range, atmospheric conditions)
5. MCP server for LLM agent control
6. Event injection capability during simulation
7. Results logging and querying

### Non-Requirements (Defer or Omit)
- ❌ Atmospheric refraction
- ❌ High-fidelity RF propagation
- ❌ Real-time performance requirements
- ❌ Autonomous sensor behaviors
- ❌ Distributed computing / HLA federation
- ❌ Synthetic training data generation (Phase 1-3)

---

## Phase 1: Core Infrastructure (Weeks 1-2)

### Objectives
- Establish project structure
- Implement basic geometry and coordinate systems
- Create simple sensor and target models
- Build simulation loop
- Achieve first runnable simulation

### Deliverables

#### 1.1 Project Structure

Create the following directory structure:

```
air_defense_sim/
├── pyproject.toml                 # Project configuration
├── README.md                      # Project documentation
├── requirements.txt               # Dependencies
├── src/
│   └── air_defense_sim/
│       ├── __init__.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── geometry.py        # Geometric primitives and utilities
│       │   ├── coordinates.py     # Coordinate system management
│       │   └── types.py           # Common data types and enums
│       ├── terrain/
│       │   ├── __init__.py
│       │   └── terrain_manager.py # Terrain elevation and LOS
│       ├── sensors/
│       │   ├── __init__.py
│       │   ├── sensor_base.py     # Base sensor class
│       │   ├── camera.py          # Camera sensor implementation
│       │   └── radar.py           # Radar sensor implementation
│       ├── targets/
│       │   ├── __init__.py
│       │   └── target.py          # Target models and movement
│       ├── atmosphere/
│       │   ├── __init__.py
│       │   └── atmosphere.py      # Atmospheric conditions
│       ├── simulation/
│       │   ├── __init__.py
│       │   ├── controller.py      # Main simulation controller
│       │   ├── events.py          # Event system
│       │   └── results.py         # Results logging and storage
│       ├── mcp_server/
│       │   ├── __init__.py
│       │   └── server.py          # MCP server implementation
│       └── utils/
│           ├── __init__.py
│           └── spatial_index.py   # Spatial indexing for performance
├── tests/
│   ├── __init__.py
│   ├── test_geometry.py
│   ├── test_coordinates.py
│   ├── test_sensors.py
│   ├── test_targets.py
│   └── test_simulation.py
└── examples/
    ├── simple_agent.py            # Example LLM agent
    └── basic_scenario.py          # Basic test scenario
```

#### 1.2 Dependencies (requirements.txt)

```
# Core dependencies
numpy>=1.24.0
scipy>=1.11.0
shapely>=2.0.0

# MCP Server
mcp>=1.0.0

# Optional but recommended
python-dateutil>=2.8.0
```

#### 1.3 Core Geometry Module (src/air_defense_sim/core/geometry.py)

**Requirements:**
- Point3D class with x, y, z coordinates
- Vector3D class with vector operations
- Distance calculations (2D, 3D, great circle)
- Angle calculations (azimuth, elevation)
- Bounding box class
- Line segment intersection tests
- View frustum calculations

**Implementation specifications:**

```python
from dataclasses import dataclass
import numpy as np
from typing import Tuple, Optional

@dataclass
class Point3D:
    """3D point in local ENU (East-North-Up) coordinates"""
    x: float  # meters East
    y: float  # meters North
    z: float  # meters Up (height above reference)
    
    def distance_to(self, other: 'Point3D') -> float:
        """Euclidean distance to another point"""
        pass
    
    def distance_2d_to(self, other: 'Point3D') -> float:
        """2D distance (ignoring z)"""
        pass
    
    def to_array(self) -> np.ndarray:
        """Convert to numpy array"""
        return np.array([self.x, self.y, self.z])
    
    def __add__(self, other):
        """Vector addition"""
        pass
    
    def __sub__(self, other):
        """Vector subtraction"""
        pass

@dataclass
class Vector3D:
    """3D vector"""
    x: float
    y: float
    z: float
    
    def magnitude(self) -> float:
        pass
    
    def normalize(self) -> 'Vector3D':
        pass
    
    def dot(self, other: 'Vector3D') -> float:
        pass
    
    def cross(self, other: 'Vector3D') -> 'Vector3D':
        pass
    
    @classmethod
    def from_points(cls, p1: Point3D, p2: Point3D) -> 'Vector3D':
        """Create vector from two points"""
        pass

class BoundingBox:
    """Axis-aligned bounding box"""
    def __init__(self, x_min: float, x_max: float, 
                 y_min: float, y_max: float,
                 z_min: float = 0.0, z_max: float = 1000.0):
        pass
    
    def contains(self, point: Point3D) -> bool:
        pass
    
    def intersects(self, other: 'BoundingBox') -> bool:
        pass
    
    def expand(self, margin: float) -> 'BoundingBox':
        """Return expanded bounding box"""
        pass

def calculate_azimuth(from_point: Point3D, to_point: Point3D) -> float:
    """
    Calculate azimuth angle from one point to another
    Returns: angle in degrees (0 = North, 90 = East)
    """
    pass

def calculate_elevation(from_point: Point3D, to_point: Point3D) -> float:
    """
    Calculate elevation angle from one point to another
    Returns: angle in degrees (0 = horizontal, 90 = straight up)
    """
    pass

class ViewFrustum:
    """Camera view frustum for visibility testing"""
    def __init__(self, position: Point3D, azimuth: float, elevation: float,
                 fov_horizontal: float, fov_vertical: float, max_range: float):
        """
        Args:
            position: Camera position
            azimuth: Heading in degrees (0 = North)
            elevation: Look angle in degrees (0 = horizon)
            fov_horizontal: Horizontal field of view in degrees
            fov_vertical: Vertical field of view in degrees
            max_range: Maximum detection range in meters
        """
        pass
    
    def contains(self, point: Point3D) -> bool:
        """Check if point is inside frustum"""
        pass
    
    def get_bounding_box(self) -> BoundingBox:
        """Get conservative bounding box for frustum"""
        pass
```

**Acceptance Criteria:**
- [ ] All geometric primitives implemented
- [ ] Distance calculations accurate to within 0.1m over 10km
- [ ] Angle calculations accurate to within 0.1 degrees
- [ ] View frustum correctly identifies points inside/outside
- [ ] Unit tests pass with >95% coverage

---

#### 1.4 Coordinate System (src/air_defense_sim/core/coordinates.py)

**Requirements:**
- Local Cartesian (ENU) coordinate system
- Conversion from lat/lon to local coordinates (optional for Phase 1)
- Consistent handling of altitude (AGL vs MSL)

**Implementation specifications:**

```python
from typing import Tuple
from .geometry import Point3D

class CoordinateSystem:
    """Manages coordinate transformations for simulation area"""
    
    def __init__(self, 
                 area_bounds: Tuple[float, float, float, float],
                 origin_lat: float = 0.0, 
                 origin_lon: float = 0.0):
        """
        Args:
            area_bounds: (x_min, x_max, y_min, y_max) in meters
            origin_lat: Latitude of coordinate system origin (optional)
            origin_lon: Longitude of coordinate system origin (optional)
        """
        self.x_min, self.x_max, self.y_min, self.y_max = area_bounds
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
    
    def is_in_bounds(self, point: Point3D) -> bool:
        """Check if point is within simulation area"""
        pass
    
    def clamp_to_bounds(self, point: Point3D) -> Point3D:
        """Clamp point to simulation boundaries"""
        pass
    
    # Optional for Phase 1:
    def latlon_to_local(self, lat: float, lon: float) -> Tuple[float, float]:
        """Convert lat/lon to local x/y (simple equirectangular)"""
        pass
    
    def local_to_latlon(self, x: float, y: float) -> Tuple[float, float]:
        """Convert local x/y to lat/lon"""
        pass
```

**Acceptance Criteria:**
- [ ] Bounds checking works correctly
- [ ] Coordinate clamping functions properly
- [ ] Unit tests pass

---

#### 1.5 Terrain Manager (src/air_defense_sim/terrain/terrain_manager.py)

**Requirements (Phase 1 - Simple):**
- Flat terrain with configurable base elevation
- Fast elevation queries
- Simple line-of-sight checks (no occlusion for Phase 1)
- Building representation (defer detailed implementation to Phase 2)

**Implementation specifications:**

```python
from typing import List, Optional
import numpy as np
from ..core.geometry import Point3D, BoundingBox

class Building:
    """Simple building representation"""
    def __init__(self, 
                 center: Point3D, 
                 width: float, 
                 length: float, 
                 height: float,
                 rotation: float = 0.0):
        """
        Args:
            center: Building center point
            width: Width in meters (East-West)
            length: Length in meters (North-South)
            height: Height in meters
            rotation: Rotation in degrees from North
        """
        pass
    
    def get_bounding_box(self) -> BoundingBox:
        pass
    
    def contains_point_2d(self, point: Point3D) -> bool:
        """Check if point is inside building footprint (ignore z)"""
        pass

class TerrainManager:
    """Manages terrain elevation and obstacles"""
    
    def __init__(self, 
                 base_elevation: float = 0.0,
                 resolution: float = 10.0):
        """
        Args:
            base_elevation: Base terrain elevation in meters MSL
            resolution: Grid resolution in meters (for future DEM)
        """
        self.base_elevation = base_elevation
        self.resolution = resolution
        self.buildings: List[Building] = []
        self._building_index = None  # Spatial index, implement in Phase 2
    
    def get_elevation(self, x: float, y: float) -> float:
        """
        Get terrain elevation at point (x, y)
        Phase 1: Just return base_elevation
        """
        return self.base_elevation
    
    def add_building(self, building: Building):
        """Add building obstacle to terrain"""
        self.buildings.append(building)
        # TODO: Update spatial index
    
    def check_line_of_sight(self, p1: Point3D, p2: Point3D) -> bool:
        """
        Check if there is line-of-sight between two points
        Phase 1: Always return True (no occlusion)
        Phase 2: Implement ray marching and building intersection
        """
        return True  # Phase 1 implementation
    
    def get_height_above_ground(self, point: Point3D) -> float:
        """Get height of point above ground level"""
        return point.z - self.get_elevation(point.x, point.y)
```

**Acceptance Criteria:**
- [ ] Elevation queries work
- [ ] Buildings can be added to terrain
- [ ] Line-of-sight returns True (Phase 1 stub)
- [ ] Unit tests pass

---

#### 1.6 Atmosphere Model (src/air_defense_sim/atmosphere/atmosphere.py)

**Requirements:**
- Time of day (day/night/dawn/dusk)
- Weather conditions (clear/fog/rain/snow)
- Visibility degradation factors for each sensor type
- Simple lookup table approach

**Implementation specifications:**

```python
from dataclasses import dataclass
from enum import Enum
from typing import Dict

class TimeOfDay(Enum):
    DAY = "day"
    NIGHT = "night"
    DAWN = "dawn"
    DUSK = "dusk"

class Weather(Enum):
    CLEAR = "clear"
    FOG = "fog"
    RAIN = "rain"
    SNOW = "snow"

class SensorType(Enum):
    RADAR = "radar"
    EO_CAMERA = "eo_camera"
    IR_CAMERA = "ir_camera"

@dataclass
class AtmosphereState:
    """Current atmospheric conditions"""
    time_of_day: TimeOfDay
    weather: Weather
    visibility_km: float = 10.0  # Visual range in km
    cloud_ceiling_m: Optional[float] = None  # Cloud ceiling in meters AGL
    temperature_c: float = 15.0  # Temperature in Celsius
    
    def get_visibility_factor(self, sensor_type: SensorType) -> float:
        """
        Get multiplicative factor for detection probability
        Returns value between 0.0 and 1.0
        
        Implement lookup table based on:
        - EO cameras: severely degraded at night and in fog
        - IR cameras: good at night, moderately degraded in fog
        - Radar: mostly unaffected by weather
        """
        # Lookup table
        factors = {
            # (weather, time_of_day, sensor_type): factor
            (Weather.CLEAR, TimeOfDay.DAY, SensorType.EO_CAMERA): 1.0,
            (Weather.CLEAR, TimeOfDay.NIGHT, SensorType.EO_CAMERA): 0.1,
            (Weather.CLEAR, TimeOfDay.DAWN, SensorType.EO_CAMERA): 0.7,
            (Weather.CLEAR, TimeOfDay.DUSK, SensorType.EO_CAMERA): 0.7,
            
            (Weather.FOG, TimeOfDay.DAY, SensorType.EO_CAMERA): 0.3,
            (Weather.FOG, TimeOfDay.NIGHT, SensorType.EO_CAMERA): 0.05,
            
            (Weather.RAIN, TimeOfDay.DAY, SensorType.EO_CAMERA): 0.6,
            (Weather.RAIN, TimeOfDay.NIGHT, SensorType.EO_CAMERA): 0.08,
            
            (Weather.CLEAR, TimeOfDay.DAY, SensorType.IR_CAMERA): 0.9,
            (Weather.CLEAR, TimeOfDay.NIGHT, SensorType.IR_CAMERA): 1.0,
            (Weather.CLEAR, TimeOfDay.DAWN, SensorType.IR_CAMERA): 0.95,
            (Weather.CLEAR, TimeOfDay.DUSK, SensorType.IR_CAMERA): 0.95,
            
            (Weather.FOG, TimeOfDay.DAY, SensorType.IR_CAMERA): 0.5,
            (Weather.FOG, TimeOfDay.NIGHT, SensorType.IR_CAMERA): 0.6,
            
            (Weather.RAIN, TimeOfDay.DAY, SensorType.IR_CAMERA): 0.7,
            (Weather.RAIN, TimeOfDay.NIGHT, SensorType.IR_CAMERA): 0.75,
            
            # Radar largely unaffected
            (Weather.CLEAR, TimeOfDay.DAY, SensorType.RADAR): 1.0,
            (Weather.CLEAR, TimeOfDay.NIGHT, SensorType.RADAR): 1.0,
            (Weather.FOG, TimeOfDay.DAY, SensorType.RADAR): 0.95,
            (Weather.FOG, TimeOfDay.NIGHT, SensorType.RADAR): 0.95,
            (Weather.RAIN, TimeOfDay.DAY, SensorType.RADAR): 0.9,
            (Weather.RAIN, TimeOfDay.NIGHT, SensorType.RADAR): 0.9,
        }
        
        key = (self.weather, self.time_of_day, sensor_type)
        return factors.get(key, 0.5)  # Default to moderate degradation
```

**Acceptance Criteria:**
- [ ] All weather/time/sensor combinations covered
- [ ] Visibility factors return values in [0, 1]
- [ ] Unit tests verify lookup table correctness

---

#### 1.7 Target Model (src/air_defense_sim/targets/target.py)

**Requirements:**
- Target configuration (size, speed, trajectory)
- Linear movement between waypoints
- Position update at each time step
- Altitude handling (AGL option)

**Implementation specifications:**

```python
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum
from ..core.geometry import Point3D
from ..terrain.terrain_manager import TerrainManager

class TargetType(Enum):
    SMALL_QUADCOPTER = "small_quadcopter"
    COMMERCIAL_DRONE = "commercial_drone"
    FIXED_WING_UAV = "fixed_wing_uav"
    SMALL_AIRCRAFT = "small_aircraft"
    HELICOPTER = "helicopter"

# Standard target characteristics
TARGET_PROFILES = {
    TargetType.SMALL_QUADCOPTER: {"size_m2": 0.1, "typical_speed_ms": 10},
    TargetType.COMMERCIAL_DRONE: {"size_m2": 0.5, "typical_speed_ms": 15},
    TargetType.FIXED_WING_UAV: {"size_m2": 2.0, "typical_speed_ms": 30},
    TargetType.SMALL_AIRCRAFT: {"size_m2": 10.0, "typical_speed_ms": 60},
    TargetType.HELICOPTER: {"size_m2": 20.0, "typical_speed_ms": 50},
}

@dataclass
class TargetConfig:
    """Configuration for a target"""
    target_id: str
    target_type: TargetType
    
    # Physical characteristics
    size_m2: float  # Effective size in square meters (visual/RCS)
    speed_ms: float  # Speed in meters per second
    
    # Trajectory
    waypoints: List[Point3D]
    
    # Behavior flags
    maintain_agl: bool = False  # Maintain constant height above ground
    altitude_agl: Optional[float] = None  # If maintain_agl, what AGL height

class Target:
    """Moving target in simulation"""
    
    def __init__(self, config: TargetConfig, terrain: TerrainManager):
        self.config = config
        self.terrain = terrain
        
        # State
        self.current_position: Point3D = config.waypoints[0]
        self.current_waypoint_index: int = 0
        self.is_active: bool = True
        self.total_distance_traveled: float = 0.0
        
    def update(self, dt: float):
        """
        Update target position for time step dt
        
        Args:
            dt: Time step in seconds
        """
        if not self.is_active:
            return
        
        if self.current_waypoint_index >= len(self.config.waypoints) - 1:
            self.is_active = False
            return
        
        # Get current and next waypoint
        current_wp = self.config.waypoints[self.current_waypoint_index]
        next_wp = self.config.waypoints[self.current_waypoint_index + 1]
        
        # Calculate distance to move this time step
        distance_to_move = self.config.speed_ms * dt
        
        # Move toward next waypoint
        # TODO: Implement linear interpolation
        # If reach waypoint, advance to next
        # If maintain_agl, adjust z to maintain altitude above ground
        
        pass
    
    def get_position(self) -> Point3D:
        """Get current position"""
        return self.current_position
    
    def get_effective_size(self) -> float:
        """Get effective size for detection calculations"""
        return self.config.size_m2
```

**Acceptance Criteria:**
- [ ] Target moves correctly along waypoint path
- [ ] Speed is maintained
- [ ] AGL mode works (if maintain_agl=True)
- [ ] Target becomes inactive after reaching final waypoint
- [ ] Unit tests verify movement logic

---

#### 1.8 Sensor Models (src/air_defense_sim/sensors/)

**sensor_base.py - Base Sensor Class:**

```python
from dataclasses import dataclass
from abc import ABC, abstractmethod
from typing import Optional
from ..core.geometry import Point3D, BoundingBox
from ..core.types import SensorType
from ..targets.target import Target
from ..atmosphere.atmosphere import AtmosphereState
from ..terrain.terrain_manager import TerrainManager

@dataclass
class DetectionResult:
    """Result of a detection check"""
    detected: bool
    probability: float  # 0.0 to 1.0
    range_m: float
    azimuth_deg: float
    elevation_deg: float
    target_id: str

@dataclass
class SensorConfig:
    """Configuration for a sensor"""
    sensor_id: str
    sensor_type: SensorType
    position: Point3D
    
    # Performance parameters
    max_range_m: float
    min_detectable_size_m2: float
    
    # Status
    is_active: bool = True

class SensorBase(ABC):
    """Base class for all sensors"""
    
    def __init__(self, config: SensorConfig):
        self.config = config
    
    @abstractmethod
    def can_detect(self, 
                   target: Target,
                   atmosphere: AtmosphereState,
                   terrain: TerrainManager) -> DetectionResult:
        """
        Check if sensor can detect target
        
        Returns DetectionResult with detection probability
        """
        pass
    
    def get_bounding_box(self) -> BoundingBox:
        """Get bounding box for sensor coverage (for spatial indexing)"""
        # Conservative box around sensor
        margin = self.config.max_range_m
        return BoundingBox(
            self.config.position.x - margin,
            self.config.position.x + margin,
            self.config.position.y - margin,
            self.config.position.y + margin,
            0,
            1000
        )
    
    def _compute_detection_probability(self,
                                      target: Target,
                                      distance: float,
                                      atmosphere: AtmosphereState) -> float:
        """
        Compute detection probability based on range, size, atmosphere
        
        Simple model:
        P = size_factor * range_factor * atmos_factor
        
        where:
        - size_factor = min(1, target_size / min_detectable_size)
        - range_factor = (max_range / distance)^2, capped at 1.0
        - atmos_factor = from atmosphere model
        """
        # Size factor
        size_factor = min(1.0, 
                         target.get_effective_size() / self.config.min_detectable_size_m2)
        
        # Range factor (inverse square law)
        range_factor = (self.config.max_range_m / max(distance, 1.0)) ** 2
        range_factor = min(1.0, range_factor)
        
        # Atmospheric factor
        atmos_factor = atmosphere.get_visibility_factor(self.config.sensor_type)
        
        # Combined probability
        p_detect = size_factor * range_factor * atmos_factor
        
        return max(0.0, min(1.0, p_detect))
```

**camera.py - Camera Sensor:**

```python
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
    """Camera-specific configuration"""
    # Orientation
    azimuth_deg: float = 0.0  # 0 = North
    elevation_deg: float = 0.0  # 0 = horizontal
    
    # Field of view
    fov_horizontal_deg: float = 60.0
    fov_vertical_deg: float = 45.0

class Camera(SensorBase):
    """Camera sensor (EO or IR)"""
    
    def __init__(self, config: CameraConfig):
        super().__init__(config)
        self.camera_config = config
        self._update_frustum()
    
    def _update_frustum(self):
        """Update view frustum based on current orientation"""
        self._frustum = ViewFrustum(
            self.config.position,
            self.camera_config.azimuth_deg,
            self.camera_config.elevation_deg,
            self.camera_config.fov_horizontal_deg,
            self.camera_config.fov_vertical_deg,
            self.config.max_range_m
        )
    
    def point_at(self, target_position: Point3D):
        """Point camera at specific location"""
        self.camera_config.azimuth_deg = calculate_azimuth(
            self.config.position, target_position
        )
        self.camera_config.elevation_deg = calculate_elevation(
            self.config.position, target_position
        )
        self._update_frustum()
    
    def set_orientation(self, azimuth_deg: float, elevation_deg: float):
        """Set camera orientation directly"""
        self.camera_config.azimuth_deg = azimuth_deg
        self.camera_config.elevation_deg = elevation_deg
        self._update_frustum()
    
    def set_fov(self, fov_horizontal_deg: float):
        """Set field of view (simulates zoom)"""
        self.camera_config.fov_horizontal_deg = fov_horizontal_deg
        self.camera_config.fov_vertical_deg = fov_horizontal_deg * 0.75  # 4:3 aspect
        self._update_frustum()
    
    def can_detect(self,
                   target: Target,
                   atmosphere: AtmosphereState,
                   terrain: TerrainManager) -> DetectionResult:
        """Check if camera can detect target"""
        
        target_pos = target.get_position()
        
        # Check if target in frustum
        if not self._frustum.contains(target_pos):
            return DetectionResult(
                detected=False,
                probability=0.0,
                range_m=self.config.position.distance_to(target_pos),
                azimuth_deg=calculate_azimuth(self.config.position, target_pos),
                elevation_deg=calculate_elevation(self.config.position, target_pos),
                target_id=target.config.target_id
            )
        
        # Check line of sight
        if not terrain.check_line_of_sight(self.config.position, target_pos):
            return DetectionResult(
                detected=False,
                probability=0.0,
                range_m=self.config.position.distance_to(target_pos),
                azimuth_deg=calculate_azimuth(self.config.position, target_pos),
                elevation_deg=calculate_elevation(self.config.position, target_pos),
                target_id=target.config.target_id
            )
        
        # Calculate detection probability
        distance = self.config.position.distance_to(target_pos)
        p_detect = self._compute_detection_probability(target, distance, atmosphere)
        
        return DetectionResult(
            detected=(p_detect > 0.5),  # Simple threshold
            probability=p_detect,
            range_m=distance,
            azimuth_deg=calculate_azimuth(self.config.position, target_pos),
            elevation_deg=calculate_elevation(self.config.position, target_pos),
            target_id=target.config.target_id
        )
```

**radar.py - Radar Sensor:**

```python
from dataclasses import dataclass
from .sensor_base import SensorBase, SensorConfig, DetectionResult
from ..core.geometry import Point3D, calculate_azimuth, calculate_elevation
from ..core.types import SensorType
from ..targets.target import Target
from ..atmosphere.atmosphere import AtmosphereState
from ..terrain.terrain_manager import TerrainManager

@dataclass
class RadarConfig(SensorConfig):
    """Radar-specific configuration"""
    # Coverage (simplified - full 360 for now)
    azimuth_coverage_deg: float = 360.0
    elevation_coverage_deg: float = 90.0
    
    # Minimum elevation (can't see below horizon + some angle)
    min_elevation_deg: float = 0.0

class Radar(SensorBase):
    """Radar sensor"""
    
    def __init__(self, config: RadarConfig):
        super().__init__(config)
        self.radar_config = config
    
    def can_detect(self,
                   target: Target,
                   atmosphere: AtmosphereState,
                   terrain: TerrainManager) -> DetectionResult:
        """Check if radar can detect target"""
        
        target_pos = target.get_position()
        distance = self.config.position.distance_to(target_pos)
        
        # Check range
        if distance > self.config.max_range_m:
            return DetectionResult(
                detected=False,
                probability=0.0,
                range_m=distance,
                azimuth_deg=calculate_azimuth(self.config.position, target_pos),
                elevation_deg=calculate_elevation(self.config.position, target_pos),
                target_id=target.config.target_id
            )
        
        # Check elevation coverage
        elevation = calculate_elevation(self.config.position, target_pos)
        if elevation < self.radar_config.min_elevation_deg:
            return DetectionResult(
                detected=False,
                probability=0.0,
                range_m=distance,
                azimuth_deg=calculate_azimuth(self.config.position, target_pos),
                elevation_deg=elevation,
                target_id=target.config.target_id
            )
        
        # Check line of sight (radar also affected by terrain)
        if not terrain.check_line_of_sight(self.config.position, target_pos):
            return DetectionResult(
                detected=False,
                probability=0.0,
                range_m=distance,
                azimuth_deg=calculate_azimuth(self.config.position, target_pos),
                elevation_deg=elevation,
                target_id=target.config.target_id
            )
        
        # Calculate detection probability
        p_detect = self._compute_detection_probability(target, distance, atmosphere)
        
        return DetectionResult(
            detected=(p_detect > 0.5),
            probability=p_detect,
            range_m=distance,
            azimuth_deg=calculate_azimuth(self.config.position, target_pos),
            elevation_deg=elevation,
            target_id=target.config.target_id
        )
```

**Acceptance Criteria:**
- [ ] Cameras correctly check FOV and frustum
- [ ] Radars have 360° coverage
- [ ] Detection probability calculated correctly
- [ ] Pan/tilt/zoom controls work for cameras
- [ ] Unit tests for all sensor types

---

#### 1.9 Simulation Controller (src/air_defense_sim/simulation/controller.py)

**Requirements:**
- Time-stepped simulation execution
- Event scheduling and handling
- Detection checks each time step
- Results logging
- Configuration management

**Implementation specifications:**

```python
from dataclasses import dataclass
from typing import List, Dict, Optional
import time
from ..core.geometry import Point3D, BoundingBox
from ..terrain.terrain_manager import TerrainManager
from ..atmosphere.atmosphere import AtmosphereState
from ..sensors.sensor_base import SensorBase, DetectionResult
from ..targets.target import Target
from .events import Event, EventQueue
from .results import ResultsLogger

@dataclass
class SimulationConfig:
    """Configuration for simulation"""
    area_bounds: tuple[float, float, float, float]  # x_min, x_max, y_min, y_max
    time_step_s: float = 1.0  # Simulation time step in seconds
    base_elevation_m: float = 0.0
    initial_atmosphere: dict = None

class SimulationController:
    """Main simulation controller"""
    
    def __init__(self, config: SimulationConfig):
        self.config = config
        
        # Components
        self.terrain = TerrainManager(base_elevation=config.base_elevation_m)
        self.atmosphere = AtmosphereState(**config.initial_atmosphere) if config.initial_atmosphere else AtmosphereState()
        
        # Entities
        self.sensors: Dict[str, SensorBase] = {}
        self.targets: Dict[str, Target] = {}
        
        # Simulation state
        self.current_time_s: float = 0.0
        self.is_running: bool = False
        
        # Events and results
        self.event_queue = EventQueue()
        self.results_logger = ResultsLogger()
    
    def add_sensor(self, sensor: SensorBase):
        """Add sensor to simulation"""
        self.sensors[sensor.config.sensor_id] = sensor
    
    def add_target(self, target: Target):
        """Add target to simulation"""
        self.targets[target.config.target_id] = target
    
    def remove_sensor(self, sensor_id: str):
        """Remove sensor from simulation"""
        if sensor_id in self.sensors:
            del self.sensors[sensor_id]
    
    def remove_target(self, target_id: str):
        """Remove target from simulation"""
        if target_id in self.targets:
            del self.targets[target_id]
    
    def schedule_event(self, event: Event):
        """Schedule an event to occur at specified time"""
        self.event_queue.schedule(event)
    
    def run(self, duration_s: float, real_time_factor: float = 0.0):
        """
        Run simulation for specified duration
        
        Args:
            duration_s: Simulation duration in seconds
            real_time_factor: Real-time speed multiplier (0 = as fast as possible)
        """
        self.is_running = True
        end_time = self.current_time_s + duration_s
        
        while self.is_running and self.current_time_s < end_time:
            step_start_real = time.time()
            
            self._step()
            
            # Real-time throttling
            if real_time_factor > 0:
                step_duration_real = time.time() - step_start_real
                target_duration = self.config.time_step_s / real_time_factor
                sleep_time = target_duration - step_duration_real
                if sleep_time > 0:
                    time.sleep(sleep_time)
        
        self.is_running = False
    
    def stop(self):
        """Stop simulation"""
        self.is_running = False
    
    def _step(self):
        """Execute one simulation time step"""
        
        # 1. Process scheduled events
        events = self.event_queue.get_events_at_time(self.current_time_s)
        for event in events:
            self._handle_event(event)
        
        # 2. Update targets
        for target in self.targets.values():
            if target.is_active:
                target.update(self.config.time_step_s)
        
        # 3. Perform detection checks
        self._perform_detections()
        
        # 4. Advance time
        self.current_time_s += self.config.time_step_s
    
    def _perform_detections(self):
        """Check all sensors against all targets"""
        
        for sensor in self.sensors.values():
            if not sensor.config.is_active:
                continue
            
            for target in self.targets.values():
                if not target.is_active:
                    continue
                
                # Perform detection check
                result = sensor.can_detect(target, self.atmosphere, self.terrain)
                
                # Log detection
                if result.detected or result.probability > 0.1:  # Log near-detections too
                    self.results_logger.log_detection(
                        self.current_time_s,
                        result
                    )
    
    def _handle_event(self, event: Event):
        """Handle a simulation event"""
        # Implement event handling based on event type
        # Examples: weather changes, sensor failures, new targets, etc.
        pass
    
    def get_results(self) -> Dict:
        """Get simulation results"""
        return self.results_logger.get_summary()
```

**events.py - Event System:**

```python
from dataclasses import dataclass
from typing import Any, List
from enum import Enum
import heapq

class EventType(Enum):
    WEATHER_CHANGE = "weather_change"
    SENSOR_FAILURE = "sensor_failure"
    SENSOR_REPAIR = "sensor_repair"
    TARGET_SPAWN = "target_spawn"
    CAMERA_POINT = "camera_point"
    CUSTOM = "custom"

@dataclass
class Event:
    """Simulation event"""
    time_s: float
    event_type: EventType
    data: Any
    
    def __lt__(self, other):
        """For priority queue ordering"""
        return self.time_s < other.time_s

class EventQueue:
    """Priority queue for simulation events"""
    
    def __init__(self):
        self._queue: List[Event] = []
    
    def schedule(self, event: Event):
        """Add event to queue"""
        heapq.heappush(self._queue, event)
    
    def get_events_at_time(self, time_s: float) -> List[Event]:
        """Get all events scheduled for current time"""
        events = []
        while self._queue and self._queue[0].time_s <= time_s:
            events.append(heapq.heappop(self._queue))
        return events
    
    def clear(self):
        """Clear all events"""
        self._queue.clear()
```

**results.py - Results Logging:**

```python
from dataclasses import dataclass, asdict
from typing import List, Dict, Set
import json
from ..sensors.sensor_base import DetectionResult

@dataclass
class DetectionRecord:
    """Single detection record"""
    time_s: float
    sensor_id: str
    target_id: str
    detected: bool
    probability: float
    range_m: float
    azimuth_deg: float
    elevation_deg: float

class ResultsLogger:
    """Logs and manages simulation results"""
    
    def __init__(self):
        self.detections: List[DetectionRecord] = []
        self.detection_count_by_sensor: Dict[str, int] = {}
        self.detection_count_by_target: Dict[str, int] = {}
    
    def log_detection(self, time_s: float, result: DetectionResult):
        """Log a detection result"""
        record = DetectionRecord(
            time_s=time_s,
            sensor_id=result.target_id,  # TODO: Fix, should be sensor_id
            target_id=result.target_id,
            detected=result.detected,
            probability=result.probability,
            range_m=result.range_m,
            azimuth_deg=result.azimuth_deg,
            elevation_deg=result.elevation_deg
        )
        
        self.detections.append(record)
        
        if result.detected:
            # Update counters
            sensor_id = record.sensor_id
            target_id = record.target_id
            
            self.detection_count_by_sensor[sensor_id] = \
                self.detection_count_by_sensor.get(sensor_id, 0) + 1
            self.detection_count_by_target[target_id] = \
                self.detection_count_by_target.get(target_id, 0) + 1
    
    def get_summary(self) -> Dict:
        """Get summary of results"""
        total_detections = len([d for d in self.detections if d.detected])
        
        unique_targets_detected = len(set(
            d.target_id for d in self.detections if d.detected
        ))
        
        unique_sensors_detecting = len(set(
            d.sensor_id for d in self.detections if d.detected
        ))
        
        return {
            "total_detections": total_detections,
            "unique_targets_detected": unique_targets_detected,
            "unique_sensors_detecting": unique_sensors_detecting,
            "detection_count_by_sensor": self.detection_count_by_sensor,
            "detection_count_by_target": self.detection_count_by_target,
            "total_detection_opportunities": len(self.detections)
        }
    
    def get_detections_for_target(self, target_id: str) -> List[DetectionRecord]:
        """Get all detections for a specific target"""
        return [d for d in self.detections if d.target_id == target_id]
    
    def get_detections_for_sensor(self, sensor_id: str) -> List[DetectionRecord]:
        """Get all detections by a specific sensor"""
        return [d for d in self.detections if d.sensor_id == sensor_id]
    
    def export_to_json(self, filepath: str):
        """Export results to JSON file"""
        data = {
            "summary": self.get_summary(),
            "detections": [asdict(d) for d in self.detections]
        }
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
```

**Acceptance Criteria:**
- [ ] Simulation runs for specified duration
- [ ] Time steps correctly
- [ ] Targets update each step
- [ ] Detections are logged
- [ ] Events are processed
- [ ] Results can be queried
- [ ] Integration tests pass

---

#### 1.10 Basic Test Scenario (examples/basic_scenario.py)

Create a simple scenario that can be run to verify Phase 1 functionality:

```python
#!/usr/bin/env python3
"""Basic scenario for testing Phase 1 functionality"""

from air_defense_sim.core.geometry import Point3D
from air_defense_sim.core.types import SensorType
from air_defense_sim.atmosphere.atmosphere import AtmosphereState, TimeOfDay, Weather
from air_defense_sim.sensors.camera import Camera, CameraConfig
from air_defense_sim.sensors.radar import Radar, RadarConfig
from air_defense_sim.targets.target import Target, TargetConfig, TargetType
from air_defense_sim.simulation.controller import SimulationController, SimulationConfig

def main():
    """Run basic test scenario"""
    
    # Create simulation
    config = SimulationConfig(
        area_bounds=(0, 10000, 0, 10000),  # 10km x 10km
        time_step_s=1.0,
        base_elevation_m=100.0,
        initial_atmosphere={
            "time_of_day": TimeOfDay.DAY,
            "weather": Weather.CLEAR,
            "visibility_km": 10.0
        }
    )
    
    sim = SimulationController(config)
    
    # Add sensors
    # Central radar
    radar = Radar(RadarConfig(
        sensor_id="radar_1",
        sensor_type=SensorType.RADAR,
        position=Point3D(5000, 5000, 150),
        max_range_m=5000,
        min_detectable_size_m2=0.1
    ))
    sim.add_sensor(radar)
    
    # Four corner cameras (EO)
    camera_positions = [
        ("cam_ne", Point3D(8000, 8000, 30)),
        ("cam_nw", Point3D(2000, 8000, 30)),
        ("cam_se", Point3D(8000, 2000, 30)),
        ("cam_sw", Point3D(2000, 2000, 30)),
    ]
    
    for cam_id, pos in camera_positions:
        # Point cameras toward center
        camera = Camera(CameraConfig(
            sensor_id=cam_id,
            sensor_type=SensorType.EO_CAMERA,
            position=pos,
            max_range_m=2000,
            min_detectable_size_m2=0.2,
            azimuth_deg=0,  # Will point at center
            elevation_deg=10,
            fov_horizontal_deg=60,
            fov_vertical_deg=45
        ))
        camera.point_at(Point3D(5000, 5000, 100))  # Point at center
        sim.add_sensor(camera)
    
    # Add target - drone flying across area
    target = Target(
        TargetConfig(
            target_id="drone_1",
            target_type=TargetType.COMMERCIAL_DRONE,
            size_m2=0.5,
            speed_ms=15,
            waypoints=[
                Point3D(0, 5000, 120),
                Point3D(10000, 5000, 120)
            ],
            maintain_agl=False
        ),
        sim.terrain
    )
    sim.add_target(target)
    
    # Run simulation
    print("Running simulation...")
    print(f"Area: 10km x 10km")
    print(f"Sensors: 1 radar + 4 cameras")
    print(f"Target: 1 drone flying east at 15 m/s")
    print(f"Duration: 600 seconds (10 minutes)")
    print()
    
    sim.run(duration_s=600, real_time_factor=0)  # As fast as possible
    
    # Get results
    results = sim.get_results()
    
    print("\n=== Results ===")
    print(f"Total detections: {results['total_detections']}")
    print(f"Targets detected: {results['unique_targets_detected']}")
    print(f"Sensors with detections: {results['unique_sensors_detecting']}")
    print(f"\nDetections by sensor:")
    for sensor_id, count in results['detection_count_by_sensor'].items():
        print(f"  {sensor_id}: {count}")
    
    # Export results
    sim.results_logger.export_to_json("basic_scenario_results.json")
    print("\nResults exported to basic_scenario_results.json")

if __name__ == "__main__":
    main()
```

**Acceptance Criteria:**
- [ ] Scenario runs without errors
- [ ] Detections are logged
- [ ] Results are sensible (target detected by some sensors)
- [ ] JSON export works

---

### Phase 1 Testing Requirements

Create unit tests for all components:

**test_geometry.py:**
- Point3D operations
- Distance calculations
- Angle calculations
- View frustum containment

**test_sensors.py:**
- Camera FOV checks
- Radar coverage
- Detection probability calculations
- Sensor orientation

**test_targets.py:**
- Target movement
- Waypoint navigation
- AGL maintenance

**test_simulation.py:**
- Simulation initialization
- Time stepping
- Detection logging
- Event scheduling

**Phase 1 Completion Criteria:**
- [ ] All unit tests pass
- [ ] Basic scenario runs successfully
- [ ] Code coverage > 80%
- [ ] No critical bugs
- [ ] Documentation complete (docstrings)

---

## Phase 2: MCP Server & Agent (Weeks 3-4)

### Objectives
- Implement MCP server for simulation control
- Create MCP tool definitions
- Build simple LLM agent
- Add query capabilities for results
- Implement event injection

### Deliverables

#### 2.1 MCP Server Implementation (src/air_defense_sim/mcp_server/server.py)

**Requirements:**
- MCP server exposing simulation controls as tools
- Async operation
- Error handling and validation
- State management (current simulation instance)

**Tool Definitions:**

```python
MCP_TOOLS = [
    {
        "name": "configure_simulation",
        "description": "Create and configure a new simulation instance",
        "parameters": {
            "type": "object",
            "properties": {
                "area_bounds": {
                    "type": "object",
                    "description": "Simulation area boundaries",
                    "properties": {
                        "x_min": {"type": "number"},
                        "x_max": {"type": "number"},
                        "y_min": {"type": "number"},
                        "y_max": {"type": "number"}
                    },
                    "required": ["x_min", "x_max", "y_min", "y_max"]
                },
                "time_step_s": {
                    "type": "number",
                    "description": "Simulation time step in seconds",
                    "default": 1.0
                },
                "base_elevation_m": {
                    "type": "number",
                    "description": "Base terrain elevation in meters",
                    "default": 0.0
                },
                "atmosphere": {
                    "type": "object",
                    "description": "Initial atmospheric conditions",
                    "properties": {
                        "time_of_day": {
                            "type": "string",
                            "enum": ["day", "night", "dawn", "dusk"]
                        },
                        "weather": {
                            "type": "string",
                            "enum": ["clear", "fog", "rain", "snow"]
                        },
                        "visibility_km": {"type": "number"}
                    }
                }
            },
            "required": ["area_bounds"]
        }
    },
    {
        "name": "add_sensor",
        "description": "Add a sensor to the simulation",
        "parameters": {
            "type": "object",
            "properties": {
                "sensor_id": {"type": "string"},
                "sensor_type": {
                    "type": "string",
                    "enum": ["radar", "eo_camera", "ir_camera"]
                },
                "position": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "z": {"type": "number"}
                    },
                    "required": ["x", "y", "z"]
                },
                "max_range_m": {"type": "number"},
                "min_detectable_size_m2": {"type": "number"},
                "azimuth_deg": {"type": "number", "description": "For cameras only"},
                "elevation_deg": {"type": "number", "description": "For cameras only"},
                "fov_horizontal_deg": {"type": "number", "description": "For cameras only"},
                "fov_vertical_deg": {"type": "number", "description": "For cameras only"}
            },
            "required": ["sensor_id", "sensor_type", "position", "max_range_m", "min_detectable_size_m2"]
        }
    },
    {
        "name": "add_target",
        "description": "Add a target to the simulation",
        "parameters": {
            "type": "object",
            "properties": {
                "target_id": {"type": "string"},
                "target_type": {
                    "type": "string",
                    "enum": ["small_quadcopter", "commercial_drone", "fixed_wing_uav", "small_aircraft", "helicopter"]
                },
                "waypoints": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "x": {"type": "number"},
                            "y": {"type": "number"},
                            "z": {"type": "number"}
                        }
                    }
                },
                "size_m2": {"type": "number"},
                "speed_ms": {"type": "number"},
                "maintain_agl": {"type": "boolean", "default": false},
                "altitude_agl": {"type": "number"}
            },
            "required": ["target_id", "target_type", "waypoints", "size_m2", "speed_ms"]
        }
    },
    {
        "name": "control_camera",
        "description": "Point a camera at a location or set its orientation",
        "parameters": {
            "type": "object",
            "properties": {
                "sensor_id": {"type": "string"},
                "action": {
                    "type": "string",
                    "enum": ["point_at", "set_orientation", "set_fov"]
                },
                "target_position": {
                    "type": "object",
                    "description": "For point_at action",
                    "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "z": {"type": "number"}}
                },
                "azimuth_deg": {"type": "number", "description": "For set_orientation action"},
                "elevation_deg": {"type": "number", "description": "For set_orientation action"},
                "fov_horizontal_deg": {"type": "number", "description": "For set_fov action"}
            },
            "required": ["sensor_id", "action"]
        }
    },
    {
        "name": "inject_event",
        "description": "Schedule an event to occur during simulation",
        "parameters": {
            "type": "object",
            "properties": {
                "time_s": {"type": "number"},
                "event_type": {
                    "type": "string",
                    "enum": ["weather_change", "sensor_failure", "sensor_repair", "camera_point"]
                },
                "event_data": {"type": "object"}
            },
            "required": ["time_s", "event_type", "event_data"]
        }
    },
    {
        "name": "run_simulation",
        "description": "Run the simulation for a specified duration",
        "parameters": {
            "type": "object",
            "properties": {
                "duration_s": {"type": "number", "description": "Duration in seconds"},
                "real_time_factor": {"type": "number", "default": 0.0, "description": "0 = as fast as possible"}
            },
            "required": ["duration_s"]
        }
    },
    {
        "name": "query_results",
        "description": "Query simulation results",
        "parameters": {
            "type": "object",
            "properties": {
                "query_type": {
                    "type": "string",
                    "enum": ["summary", "detections_by_sensor", "detections_by_target", "detection_timeline"]
                },
                "sensor_id": {"type": "string", "description": "For sensor-specific queries"},
                "target_id": {"type": "string", "description": "For target-specific queries"}
            },
            "required": ["query_type"]
        }
    },
    {
        "name": "reset_simulation",
        "description": "Reset simulation to start a new scenario",
        "parameters": {"type": "object", "properties": {}}
    }
]
```

**MCP Server Implementation:**

```python
import asyncio
from typing import Optional, Dict, Any
from mcp.server import Server
from mcp.types import Tool, TextContent

from ..simulation.controller import SimulationController, SimulationConfig
from ..core.geometry import Point3D
from ..sensors.camera import Camera, CameraConfig
from ..sensors.radar import Radar, RadarConfig
from ..targets.target import Target, TargetConfig, TargetType
from ..atmosphere.atmosphere import TimeOfDay, Weather
from ..core.types import SensorType

class AirDefenseSimMCP:
    """MCP Server for Air Defense Simulation"""
    
    def __init__(self):
        self.server = Server("air-defense-sim")
        self.sim: Optional[SimulationController] = None
        self._register_tools()
    
    def _register_tools(self):
        """Register all MCP tools"""
        
        @self.server.call_tool()
        async def configure_simulation(arguments: dict) -> list[TextContent]:
            """Configure new simulation"""
            try:
                area_bounds = arguments["area_bounds"]
                config = SimulationConfig(
                    area_bounds=(
                        area_bounds["x_min"],
                        area_bounds["x_max"],
                        area_bounds["y_min"],
                        area_bounds["y_max"]
                    ),
                    time_step_s=arguments.get("time_step_s", 1.0),
                    base_elevation_m=arguments.get("base_elevation_m", 0.0),
                    initial_atmosphere=arguments.get("atmosphere", {
                        "time_of_day": TimeOfDay.DAY,
                        "weather": Weather.CLEAR,
                        "visibility_km": 10.0
                    })
                )
                
                self.sim = SimulationController(config)
                
                return [TextContent(
                    type="text",
                    text=f"Simulation configured: {area_bounds['x_max'] - area_bounds['x_min']}m x {area_bounds['y_max'] - area_bounds['y_min']}m area"
                )]
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]
        
        @self.server.call_tool()
        async def add_sensor(arguments: dict) -> list[TextContent]:
            """Add sensor to simulation"""
            if not self.sim:
                return [TextContent(type="text", text="Error: Simulation not configured")]
            
            try:
                sensor_type = SensorType(arguments["sensor_type"])
                position = Point3D(**arguments["position"])
                
                if sensor_type == SensorType.RADAR:
                    sensor = Radar(RadarConfig(
                        sensor_id=arguments["sensor_id"],
                        sensor_type=sensor_type,
                        position=position,
                        max_range_m=arguments["max_range_m"],
                        min_detectable_size_m2=arguments["min_detectable_size_m2"]
                    ))
                else:  # Camera
                    sensor = Camera(CameraConfig(
                        sensor_id=arguments["sensor_id"],
                        sensor_type=sensor_type,
                        position=position,
                        max_range_m=arguments["max_range_m"],
                        min_detectable_size_m2=arguments["min_detectable_size_m2"],
                        azimuth_deg=arguments.get("azimuth_deg", 0.0),
                        elevation_deg=arguments.get("elevation_deg", 0.0),
                        fov_horizontal_deg=arguments.get("fov_horizontal_deg", 60.0),
                        fov_vertical_deg=arguments.get("fov_vertical_deg", 45.0)
                    ))
                
                self.sim.add_sensor(sensor)
                return [TextContent(
                    type="text",
                    text=f"Added {sensor_type.value} sensor '{arguments['sensor_id']}'"
                )]
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]
        
        @self.server.call_tool()
        async def add_target(arguments: dict) -> list[TextContent]:
            """Add target to simulation"""
            if not self.sim:
                return [TextContent(type="text", text="Error: Simulation not configured")]
            
            try:
                waypoints = [Point3D(**wp) for wp in arguments["waypoints"]]
                
                target = Target(
                    TargetConfig(
                        target_id=arguments["target_id"],
                        target_type=TargetType(arguments["target_type"]),
                        size_m2=arguments["size_m2"],
                        speed_ms=arguments["speed_ms"],
                        waypoints=waypoints,
                        maintain_agl=arguments.get("maintain_agl", False),
                        altitude_agl=arguments.get("altitude_agl")
                    ),
                    self.sim.terrain
                )
                
                self.sim.add_target(target)
                return [TextContent(
                    type="text",
                    text=f"Added target '{arguments['target_id']}' with {len(waypoints)} waypoints"
                )]
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]
        
        @self.server.call_tool()
        async def run_simulation(arguments: dict) -> list[TextContent]:
            """Run simulation"""
            if not self.sim:
                return [TextContent(type="text", text="Error: Simulation not configured")]
            
            try:
                duration_s = arguments["duration_s"]
                real_time_factor = arguments.get("real_time_factor", 0.0)
                
                self.sim.run(duration_s, real_time_factor)
                
                results = self.sim.get_results()
                
                return [TextContent(
                    type="text",
                    text=f"""Simulation completed:
Duration: {duration_s}s
Total detections: {results['total_detections']}
Targets detected: {results['unique_targets_detected']}
Sensors with detections: {results['unique_sensors_detecting']}"""
                )]
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]
        
        @self.server.call_tool()
        async def query_results(arguments: dict) -> list[TextContent]:
            """Query simulation results"""
            if not self.sim:
                return [TextContent(type="text", text="Error: Simulation not configured")]
            
            try:
                query_type = arguments["query_type"]
                
                if query_type == "summary":
                    results = self.sim.get_results()
                    return [TextContent(type="text", text=str(results))]
                
                # Add more query types as needed
                
            except Exception as e:
                return [TextContent(type="text", text=f"Error: {str(e)}")]
        
        # Register more tools...
    
    async def run(self):
        """Run MCP server"""
        async with self.server:
            await self.server.run()

def main():
    """Entry point for MCP server"""
    server = AirDefenseSimMCP()
    asyncio.run(server.run())

if __name__ == "__main__":
    main()
```

**Acceptance Criteria:**
- [ ] MCP server runs without errors
- [ ] All tools are registered
- [ ] Tools can be called and return results
- [ ] Error handling works
- [ ] State management (sim instance) works

---

#### 2.2 Simple LLM Agent (examples/simple_agent.py)

Create a simple agent that uses the MCP server to configure and run a simulation:

```python
#!/usr/bin/env python3
"""
Simple LLM agent that configures and runs a basic air defense simulation
This demonstrates how an LLM would interact with the simulation via MCP
"""

import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def run_agent():
    """Run simple agent that configures and executes simulation"""
    
    # Connect to MCP server
    server_params = StdioServerParameters(
        command="python",
        args=["-m", "air_defense_sim.mcp_server.server"]
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            
            # Initialize session
            await session.initialize()
            
            print("=== Configuring Simulation ===")
            
            # Step 1: Configure simulation
            result = await session.call_tool(
                "configure_simulation",
                arguments={
                    "area_bounds": {
                        "x_min": 0,
                        "x_max": 10000,
                        "y_min": 0,
                        "y_max": 10000
                    },
                    "time_step_s": 1.0,
                    "base_elevation_m": 100.0,
                    "atmosphere": {
                        "time_of_day": "day",
                        "weather": "clear",
                        "visibility_km": 10.0
                    }
                }
            )
            print(f"Config: {result.content[0].text}")
            
            # Step 2: Add central radar
            print("\n=== Adding Sensors ===")
            result = await session.call_tool(
                "add_sensor",
                arguments={
                    "sensor_id": "radar_center",
                    "sensor_type": "radar",
                    "position": {"x": 5000, "y": 5000, "z": 150},
                    "max_range_m": 5000,
                    "min_detectable_size_m2": 0.1
                }
            )
            print(f"Radar: {result.content[0].text}")
            
            # Step 3: Add cameras in grid pattern
            camera_id = 0
            for x in [2000, 5000, 8000]:
                for y in [2000, 5000, 8000]:
                    result = await session.call_tool(
                        "add_sensor",
                        arguments={
                            "sensor_id": f"camera_{camera_id}",
                            "sensor_type": "eo_camera",
                            "position": {"x": x, "y": y, "z": 30},
                            "max_range_m": 2000,
                            "min_detectable_size_m2": 0.2,
                            "azimuth_deg": 0,
                            "elevation_deg": 10,
                            "fov_horizontal_deg": 60,
                            "fov_vertical_deg": 45
                        }
                    )
                    camera_id += 1
            print(f"Added {camera_id} cameras")
            
            # Step 4: Add targets - multiple drones flying different paths
            print("\n=== Adding Targets ===")
            
            # North-to-south drone
            result = await session.call_tool(
                "add_target",
                arguments={
                    "target_id": "drone_ns",
                    "target_type": "commercial_drone",
                    "waypoints": [
                        {"x": 5000, "y": 10000, "z": 120},
                        {"x": 5000, "y": 0, "z": 120}
                    ],
                    "size_m2": 0.5,
                    "speed_ms": 15
                }
            )
            print(f"NS Drone: {result.content[0].text}")
            
            # East-to-west drone
            result = await session.call_tool(
                "add_target",
                arguments={
                    "target_id": "drone_ew",
                    "target_type": "commercial_drone",
                    "waypoints": [
                        {"x": 0, "y": 5000, "z": 150},
                        {"x": 10000, "y": 5000, "z": 150}
                    ],
                    "size_m2": 0.5,
                    "speed_ms": 20
                }
            )
            print(f"EW Drone: {result.content[0].text}")
            
            # Diagonal drone
            result = await session.call_tool(
                "add_target",
                arguments={
                    "target_id": "drone_diag",
                    "target_type": "small_quadcopter",
                    "waypoints": [
                        {"x": 0, "y": 0, "z": 80},
                        {"x": 10000, "y": 10000, "z": 80}
                    ],
                    "size_m2": 0.2,
                    "speed_ms": 12
                }
            )
            print(f"Diagonal Drone: {result.content[0].text}")
            
            # Step 5: Run simulation
            print("\n=== Running Simulation ===")
            result = await session.call_tool(
                "run_simulation",
                arguments={
                    "duration_s": 800,  # ~13 minutes
                    "real_time_factor": 0.0  # As fast as possible
                }
            )
            print(result.content[0].text)
            
            # Step 6: Query results
            print("\n=== Querying Results ===")
            result = await session.call_tool(
                "query_results",
                arguments={
                    "query_type": "summary"
                }
            )
            print(result.content[0].text)
            
            print("\n=== Simulation Complete ===")

if __name__ == "__main__":
    asyncio.run(run_agent())
```

**Acceptance Criteria:**
- [ ] Agent can connect to MCP server
- [ ] Agent can configure simulation
- [ ] Agent can add sensors and targets
- [ ] Agent can run simulation
- [ ] Agent can query results
- [ ] Runs without errors

---

### Phase 2 Completion Criteria
- [ ] MCP server functional
- [ ] All tools implemented and tested
- [ ] Simple agent runs successfully
- [ ] Results can be queried
- [ ] Event injection works
- [ ] Documentation updated

---

## Phase 3: Enhanced Features (Weeks 5-6)

### Objectives
- Add line-of-sight with terrain occlusion
- Implement building obstacles
- Add spatial indexing for performance
- Enhance results querying
- Add visualization capabilities (2D plots)

### Deliverables

#### 3.1 Enhanced Terrain with LOS (Update terrain_manager.py)

Implement proper line-of-sight checking with ray marching:

```python
def check_line_of_sight(self, p1: Point3D, p2: Point3D) -> bool:
    """
    Check line-of-sight between two points using ray marching
    """
    distance = p1.distance_to(p2)
    num_samples = int(distance / self.resolution) + 1
    
    for i in range(1, num_samples):
        t = i / num_samples
        sample_x = p1.x + t * (p2.x - p1.x)
        sample_y = p1.y + t * (p2.y - p1.y)
        sample_z = p1.z + t * (p2.z - p1.z)
        
        terrain_height = self.get_elevation(sample_x, sample_y)
        
        if sample_z < terrain_height + 1.0:  # 1m clearance
            return False
    
    # Check building intersections
    for building in self.buildings:
        if self._ray_intersects_building(p1, p2, building):
            return False
    
    return True

def _ray_intersects_building(self, p1: Point3D, p2: Point3D, building: Building) -> bool:
    """Check if ray from p1 to p2 intersects building"""
    # Simplified 2D check first
    if not building.contains_point_2d(p1) and not building.contains_point_2d(p2):
        # Check if ray passes through building footprint
        # Implement line-box intersection test
        pass
    return False
```

#### 3.2 Spatial Indexing (src/air_defense_sim/utils/spatial_index.py)

Implement efficient spatial queries:

```python
from typing import List, Dict, Tuple, Any
from collections import defaultdict
from ..core.geometry import Point3D, BoundingBox

class GridSpatialIndex:
    """Grid-based spatial index for efficient proximity queries"""
    
    def __init__(self, bounds: BoundingBox, cell_size: float = 1000.0):
        self.bounds = bounds
        self.cell_size = cell_size
        self.grid: Dict[Tuple[int, int], List[Any]] = defaultdict(list)
    
    def insert(self, entity: Any, position: Point3D):
        """Insert entity at position"""
        cell = self._get_cell(position)
        self.grid[cell].append((entity, position))
    
    def query_radius(self, center: Point3D, radius: float) -> List[Any]:
        """Query entities within radius of center"""
        cells = self._get_cells_in_radius(center, radius)
        candidates = []
        
        for cell in cells:
            for entity, pos in self.grid.get(cell, []):
                if center.distance_to(pos) <= radius:
                    candidates.append(entity)
        
        return candidates
    
    def clear(self):
        """Clear all entries"""
        self.grid.clear()
    
    def _get_cell(self, position: Point3D) -> Tuple[int, int]:
        cx = int(position.x / self.cell_size)
        cy = int(position.y / self.cell_size)
        return (cx, cy)
    
    def _get_cells_in_radius(self, center: Point3D, radius: float) -> List[Tuple[int, int]]:
        """Get all grid cells that might contain points within radius"""
        cells = []
        center_cell = self._get_cell(center)
        cell_radius = int(radius / self.cell_size) + 1
        
        for dx in range(-cell_radius, cell_radius + 1):
            for dy in range(-cell_radius, cell_radius + 1):
                cells.append((center_cell[0] + dx, center_cell[1] + dy))
        
        return cells
```

Update SimulationController to use spatial index for detection checks.

#### 3.3 Basic Visualization (src/air_defense_sim/visualization/plotter.py)

```python
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from typing import List
from ..core.geometry import Point3D
from ..sensors.sensor_base import SensorBase
from ..targets.target import Target
from ..simulation.results import DetectionRecord

class SimulationPlotter:
    """Create 2D visualizations of simulation"""
    
    def __init__(self, area_bounds: tuple):
        self.bounds = area_bounds
    
    def plot_scenario(self, sensors: List[SensorBase], targets: List[Target], 
                     detections: List[DetectionRecord] = None,
                     filename: str = "scenario.png"):
        """Plot sensor positions, target paths, and detections"""
        
        fig, ax = plt.subplots(figsize=(12, 12))
        
        # Set bounds
        ax.set_xlim(self.bounds[0], self.bounds[1])
        ax.set_ylim(self.bounds[2], self.bounds[3])
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        
        # Plot sensors
        for sensor in sensors:
            pos = sensor.config.position
            if hasattr(sensor, 'camera_config'):
                # Camera - show FOV wedge
                ax.plot(pos.x, pos.y, 'b^', markersize=10, label='Camera')
            else:
                # Radar - show range circle
                circle = plt.Circle((pos.x, pos.y), sensor.config.max_range_m,
                                   fill=False, color='blue', alpha=0.3)
                ax.add_patch(circle)
                ax.plot(pos.x, pos.y, 'bs', markersize=12, label='Radar')
        
        # Plot target paths
        for target in targets:
            waypoints = target.config.waypoints
            xs = [wp.x for wp in waypoints]
            ys = [wp.y for wp in waypoints]
            ax.plot(xs, ys, 'r--', alpha=0.5, linewidth=2)
            ax.plot(xs[0], ys[0], 'go', markersize=8, label='Start')
            ax.plot(xs[-1], ys[-1], 'ro', markersize=8, label='End')
        
        # Plot detections
        if detections:
            for det in detections:
                # Mark detection points
                pass
        
        ax.set_xlabel('X (meters)')
        ax.set_ylabel('Y (meters)')
        ax.set_title('Air Defense Simulation Scenario')
        ax.legend()
        
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        plt.close()
    
    def plot_detection_timeline(self, detections: List[DetectionRecord],
                               filename: str = "timeline.png"):
        """Plot detections over time"""
        # Group by sensor and target
        # Create timeline plot
        pass
```

#### 3.4 Enhanced MCP Tools

Add new tools for:
- Building placement
- Visualization generation
- Advanced queries (coverage maps, sensor effectiveness)
- Scenario export/import

### Phase 3 Completion Criteria
- [ ] Line-of-sight with terrain works
- [ ] Building obstacles implemented
- [ ] Spatial indexing improves performance
- [ ] Visualization generates useful plots
- [ ] All tests pass
- [ ] Performance acceptable (>10x real-time for typical scenarios)

---

## Phase 4: Polish & Documentation (Weeks 7-8)

### Objectives
- Performance optimization
- Comprehensive documentation
- Example scenarios
- User guide
- Deployment instructions

### Deliverables

#### 4.1 Documentation

**README.md:**
- Installation instructions
- Quick start guide
- Architecture overview
- Example usage
- MCP tool reference

**API Documentation:**
- Generate API docs from docstrings
- Usage examples for each component
- Integration guide

**User Guide:**
- How to configure scenarios
- How to use the MCP server
- How to interpret results
- Troubleshooting

#### 4.2 Example Scenarios

Create multiple example scenarios:
- Simple perimeter defense
- Urban canyon coverage
- Multi-layer defense
- Weather impact comparison
- Sensor placement optimization

#### 4.3 Performance Optimization

- Profile code and identify bottlenecks
- Optimize detection loop with spatial indexing
- Consider NumPy vectorization where applicable
- Add performance benchmarks

#### 4.4 Testing

- Increase test coverage to >90%
- Add integration tests for MCP server
- Add performance regression tests
- Stress testing (many sensors/targets)

### Phase 4 Completion Criteria
- [ ] All documentation complete
- [ ] Example scenarios working
- [ ] Performance benchmarks meet targets
- [ ] Test coverage >90%
- [ ] Ready for deployment

---

## Success Criteria

### Overall Project Success
- ✅ Simulation runs scenarios with 10-50 sensors, 1-10 targets
- ✅ Detections based on realistic models
- ✅ MCP server enables LLM agent control
- ✅ Simple agent successfully configures and runs scenarios
- ✅ Performance: >10x real-time on standard laptop
- ✅ Line-of-sight with terrain occlusion works
- ✅ Results queryable and exportable
- ✅ Code quality: tests pass, coverage >80%, documented

---

## Development Guidelines

### Code Style
- Follow PEP 8
- Type hints for all functions
- Docstrings for all public APIs
- Maximum line length: 100 characters

### Testing
- Unit tests for all core functionality
- Integration tests for simulation loop
- Use pytest framework
- Mock external dependencies

### Git Workflow
- Feature branches for each component
- Pull requests with description
- Commit messages: "Component: Brief description"
- Tag releases: v0.1.0, v0.2.0, etc.

### Error Handling
- Validate all inputs
- Meaningful error messages
- Graceful degradation where possible
- Log errors with context

---

## Appendices

### A. Technology Stack Details

**Core:**
- Python 3.11+
- NumPy 1.24+
- SciPy 1.11+ (for spatial algorithms)
- Shapely 2.0+ (for geometric operations)

**MCP:**
- mcp 1.0+ (Model Context Protocol SDK)

**Testing:**
- pytest
- pytest-cov (coverage)
- pytest-asyncio (for async tests)

**Visualization (Phase 3):**
- matplotlib

**Optional:**
- Plotly (interactive 3D viz)
- Rasterio (DEM import, future)

### B. Project Configuration Files

**pyproject.toml:**
```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "air-defense-sim"
version = "0.1.0"
description = "Urban air defense simulation for sensor placement evaluation"
authors = [{name = "Your Name", email = "you@example.com"}]
requires-python = ">=3.11"
dependencies = [
    "numpy>=1.24.0",
    "scipy>=1.11.0",
    "shapely>=2.0.0",
    "mcp>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "pytest-asyncio>=0.21",
]
viz = [
    "matplotlib>=3.7",
]

[project.scripts]
air-defense-sim-server = "air_defense_sim.mcp_server.server:main"
```

### C. Sample Test Structure

```python
# tests/test_geometry.py
import pytest
from air_defense_sim.core.geometry import Point3D, calculate_azimuth, ViewFrustum

def test_point3d_distance():
    p1 = Point3D(0, 0, 0)
    p2 = Point3D(3, 4, 0)
    assert abs(p1.distance_to(p2) - 5.0) < 0.001

def test_azimuth_north():
    p1 = Point3D(0, 0, 0)
    p2 = Point3D(0, 100, 0)  # Due north
    assert abs(calculate_azimuth(p1, p2) - 0.0) < 0.1

def test_view_frustum_contains():
    frustum = ViewFrustum(
        position=Point3D(0, 0, 0),
        azimuth=0,  # North
        elevation=0,
        fov_horizontal=60,
        fov_vertical=45,
        max_range=1000
    )
    
    # Point directly ahead, in range
    assert frustum.contains(Point3D(0, 500, 0))
    
    # Point to the side, outside FOV
    assert not frustum.contains(Point3D(500, 500, 0))
```

---

## End of Development Plan

This plan provides a comprehensive roadmap for implementing the urban air defense simulation system. Each phase builds on the previous, with clear deliverables and acceptance criteria. The phased approach allows for incremental development and testing, ensuring a robust final product.
