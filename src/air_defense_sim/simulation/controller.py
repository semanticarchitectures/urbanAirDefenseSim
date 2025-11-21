"""Main simulation controller with time-stepped execution.

This module implements the core simulation engine that manages sensors, targets,
atmospheric conditions, and executes the time-stepped simulation loop.
"""

from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
import time
from ..core.geometry import Point3D, BoundingBox
from ..core.coordinates import CoordinateSystem
from ..terrain.terrain_manager import TerrainManager
from ..atmosphere.atmosphere import AtmosphereState, TimeOfDay, Weather
from ..sensors.sensor_base import SensorBase
from ..sensors.camera import Camera, CameraConfig
from ..sensors.radar import Radar, RadarConfig
from ..targets.target import Target
from ..core.types import SensorType
from .events import EventQueue, Event, EventType
from .results import ResultsLogger


@dataclass
class SimulationConfig:
    """Configuration for simulation execution.

    Args:
        area_bounds: Simulation area boundaries (x_min, x_max, y_min, y_max)
        time_step_s: Simulation time step in seconds
        base_elevation_m: Base terrain elevation in meters
        initial_atmosphere: Initial atmospheric conditions dict
        coordinate_origin_lat: Optional latitude for coordinate origin
        coordinate_origin_lon: Optional longitude for coordinate origin
        detection_log_threshold: Minimum probability to log detection attempts
    """
    area_bounds: Tuple[float, float, float, float]
    time_step_s: float = 1.0
    base_elevation_m: float = 0.0
    initial_atmosphere: Optional[Dict] = None
    coordinate_origin_lat: float = 0.0
    coordinate_origin_lon: float = 0.0
    detection_log_threshold: float = 0.1

    def __post_init__(self):
        """Validate simulation configuration."""
        if self.time_step_s <= 0:
            raise ValueError("Time step must be positive")
        if self.area_bounds[0] >= self.area_bounds[1]:
            raise ValueError("Invalid area bounds: x_min must be less than x_max")
        if self.area_bounds[2] >= self.area_bounds[3]:
            raise ValueError("Invalid area bounds: y_min must be less than y_max")
        if not 0.0 <= self.detection_log_threshold <= 1.0:
            raise ValueError("Detection log threshold must be between 0.0 and 1.0")


class SimulationController:
    """Main simulation controller managing all simulation components.

    Coordinates sensors, targets, terrain, atmosphere, and events in a
    time-stepped simulation execution with comprehensive result logging.

    Args:
        config: Simulation configuration
    """

    def __init__(self, config: SimulationConfig):
        """Initialize simulation controller.

        Args:
            config: Simulation configuration
        """
        self.config = config

        # Core systems
        self.coordinates = CoordinateSystem(
            area_bounds=config.area_bounds,
            origin_lat=config.coordinate_origin_lat,
            origin_lon=config.coordinate_origin_lon
        )
        self.terrain = TerrainManager(base_elevation=config.base_elevation_m)

        # Initialize atmosphere
        if config.initial_atmosphere:
            self.atmosphere = AtmosphereState(**config.initial_atmosphere)
        else:
            self.atmosphere = AtmosphereState(
                time_of_day=TimeOfDay.DAY,
                weather=Weather.CLEAR,
                visibility_km=10.0
            )

        # Simulation entities
        self.sensors: Dict[str, SensorBase] = {}
        self.targets: Dict[str, Target] = {}

        # Simulation state
        self.current_time_s: float = 0.0
        self.is_running: bool = False
        self.total_steps: int = 0

        # Event system and results
        self.event_queue = EventQueue()
        self.results_logger = ResultsLogger()

        # Performance tracking
        self._step_times: List[float] = []
        self._detection_check_times: List[float] = []

    def add_sensor(self, sensor: SensorBase):
        """Add sensor to simulation.

        Args:
            sensor: Sensor to add
        """
        if sensor.config.sensor_id in self.sensors:
            raise ValueError(f"Sensor {sensor.config.sensor_id} already exists")

        # Validate sensor position is within simulation bounds
        if not self.coordinates.is_in_bounds(sensor.config.position):
            raise ValueError(f"Sensor {sensor.config.sensor_id} position outside simulation bounds")

        self.sensors[sensor.config.sensor_id] = sensor

    def add_target(self, target: Target):
        """Add target to simulation.

        Args:
            target: Target to add
        """
        if target.config.target_id in self.targets:
            raise ValueError(f"Target {target.config.target_id} already exists")

        # Validate target starting position is within simulation bounds
        if not self.coordinates.is_in_bounds(target.get_position()):
            # Clamp to bounds with warning
            clamped_pos = self.coordinates.clamp_to_bounds(target.get_position())
            target.current_position = clamped_pos

        self.targets[target.config.target_id] = target

    def remove_sensor(self, sensor_id: str) -> bool:
        """Remove sensor from simulation.

        Args:
            sensor_id: ID of sensor to remove

        Returns:
            True if sensor was removed
        """
        if sensor_id in self.sensors:
            del self.sensors[sensor_id]
            return True
        return False

    def remove_target(self, target_id: str) -> bool:
        """Remove target from simulation.

        Args:
            target_id: ID of target to remove

        Returns:
            True if target was removed
        """
        if target_id in self.targets:
            del self.targets[target_id]
            return True
        return False

    def schedule_event(self, event: Event) -> int:
        """Schedule an event to occur at specified time.

        Args:
            event: Event to schedule

        Returns:
            Event ID for cancellation
        """
        return self.event_queue.schedule(event)

    def update_atmosphere(self, new_atmosphere: AtmosphereState):
        """Update atmospheric conditions.

        Args:
            new_atmosphere: New atmospheric state
        """
        self.atmosphere = new_atmosphere

    def run(self, duration_s: float, real_time_factor: float = 0.0) -> Dict:
        """Run simulation for specified duration.

        Args:
            duration_s: Simulation duration in seconds
            real_time_factor: Real-time speed multiplier (0 = as fast as possible)

        Returns:
            Simulation results summary
        """
        if duration_s <= 0:
            raise ValueError("Duration must be positive")

        self.is_running = True
        end_time = self.current_time_s + duration_s
        start_real_time = time.time()

        # Clear previous performance data
        self._step_times.clear()
        self._detection_check_times.clear()

        print(f"Starting simulation: {duration_s}s duration, {len(self.sensors)} sensors, {len(self.targets)} targets")

        try:
            while self.is_running and self.current_time_s < end_time:
                step_start_real = time.time()

                # Execute one time step
                self._step()

                # Real-time throttling
                if real_time_factor > 0:
                    step_duration_real = time.time() - step_start_real
                    target_duration = self.config.time_step_s / real_time_factor
                    sleep_time = target_duration - step_duration_real
                    if sleep_time > 0:
                        time.sleep(sleep_time)

                # Track step performance
                step_time = time.time() - step_start_real
                self._step_times.append(step_time)

                # Progress reporting (every 100 steps or 10% of duration)
                if (self.total_steps % 100 == 0 or
                    self.current_time_s % (duration_s / 10) < self.config.time_step_s):
                    progress = min(1.0, self.current_time_s / end_time)
                    print(f"Progress: {progress:.1%} ({self.current_time_s:.1f}s/{end_time:.1f}s)")

        except KeyboardInterrupt:
            print("Simulation interrupted by user")
        except Exception as e:
            print(f"Simulation error: {e}")
            self.is_running = False
            raise

        self.is_running = False
        total_real_time = time.time() - start_real_time

        print(f"Simulation completed in {total_real_time:.2f}s real time "
              f"({duration_s/total_real_time:.1f}x speed)")

        return self.get_results()

    def step(self) -> bool:
        """Execute single simulation step.

        Returns:
            True if simulation should continue
        """
        if not self.is_running:
            return False

        self._step()
        return self.is_running

    def _step(self):
        """Execute one simulation time step."""
        step_start = time.time()

        # 1. Process scheduled events
        events = self.event_queue.get_events_at_time(self.current_time_s)
        for event in events:
            self._handle_event(event)

        # 2. Update targets
        active_targets = 0
        for target in self.targets.values():
            if target.is_active:
                target.update(self.config.time_step_s)
                if target.is_active:  # Check again after update
                    active_targets += 1

        # 3. Update sensors (for scanning radars)
        for sensor in self.sensors.values():
            if hasattr(sensor, 'update_scan'):
                sensor.update_scan(self.config.time_step_s)

        # 4. Perform detection checks
        detection_start = time.time()
        self._perform_detections()
        detection_time = time.time() - detection_start
        self._detection_check_times.append(detection_time)

        # 5. Check termination conditions
        if active_targets == 0 and len(self.targets) > 0:
            print(f"All targets inactive at time {self.current_time_s:.1f}s")
            self.is_running = False

        # 6. Advance time
        self.current_time_s += self.config.time_step_s
        self.total_steps += 1

    def _perform_detections(self):
        """Check all active sensors against all active targets."""
        for sensor in self.sensors.values():
            if not sensor.config.is_active:
                continue

            for target in self.targets.values():
                if not target.is_active:
                    continue

                # Perform detection check
                result = sensor.can_detect(target, self.atmosphere, self.terrain)

                # Log detection if above threshold or positive detection
                if (result.detected or result.probability >= self.config.detection_log_threshold):
                    sensor_type = sensor.config.sensor_type.value
                    target_type = target.config.target_type.value

                    self.results_logger.log_detection(
                        time_s=self.current_time_s,
                        result=result,
                        sensor_type=sensor_type,
                        target_type=target_type
                    )

    def _handle_event(self, event: Event):
        """Handle a simulation event.

        Args:
            event: Event to process
        """
        try:
            if event.event_type == EventType.WEATHER_CHANGE:
                self._handle_weather_change(event)
            elif event.event_type == EventType.SENSOR_FAILURE:
                self._handle_sensor_failure(event)
            elif event.event_type == EventType.SENSOR_REPAIR:
                self._handle_sensor_repair(event)
            elif event.event_type == EventType.CAMERA_POINT:
                self._handle_camera_point(event)
            elif event.event_type == EventType.TARGET_SPAWN:
                self._handle_target_spawn(event)
            else:
                print(f"Unknown event type: {event.event_type}")

        except Exception as e:
            print(f"Error handling event {event}: {e}")

    def _handle_weather_change(self, event: Event):
        """Handle weather change event."""
        data = event.data
        new_weather = Weather(data['weather'])
        new_visibility = data.get('visibility_km', self.atmosphere.visibility_km)

        self.atmosphere = AtmosphereState(
            time_of_day=self.atmosphere.time_of_day,
            weather=new_weather,
            visibility_km=new_visibility,
            cloud_ceiling_m=self.atmosphere.cloud_ceiling_m,
            temperature_c=self.atmosphere.temperature_c,
            humidity_percent=self.atmosphere.humidity_percent,
            wind_speed_ms=self.atmosphere.wind_speed_ms
        )

        print(f"Weather changed to {new_weather.value} (visibility: {new_visibility} km)")

    def _handle_sensor_failure(self, event: Event):
        """Handle sensor failure event."""
        sensor_id = event.data['sensor_id']
        if sensor_id in self.sensors:
            self.sensors[sensor_id].set_active(False)
            print(f"Sensor {sensor_id} failed")

    def _handle_sensor_repair(self, event: Event):
        """Handle sensor repair event."""
        sensor_id = event.data['sensor_id']
        if sensor_id in self.sensors:
            self.sensors[sensor_id].set_active(True)
            print(f"Sensor {sensor_id} repaired")

    def _handle_camera_point(self, event: Event):
        """Handle camera pointing event."""
        sensor_id = event.data['sensor_id']
        target_pos_data = event.data['target_position']
        target_pos = Point3D(target_pos_data['x'], target_pos_data['y'], target_pos_data['z'])

        if sensor_id in self.sensors:
            sensor = self.sensors[sensor_id]
            if isinstance(sensor, Camera):
                success = sensor.point_at(target_pos)
                print(f"Camera {sensor_id} pointed at {target_pos} ({'success' if success else 'failed'})")

    def _handle_target_spawn(self, event: Event):
        """Handle target spawn event."""
        # This would require importing Target and creating from config data
        # Implementation depends on MCP integration needs
        print(f"Target spawn event: {event.data}")

    def stop(self):
        """Stop simulation execution."""
        self.is_running = False
        print("Simulation stopped")

    def reset(self):
        """Reset simulation to initial state."""
        self.current_time_s = 0.0
        self.total_steps = 0
        self.is_running = False

        # Reset targets to initial positions
        for target in self.targets.values():
            target.current_position = target.config.waypoints[0]
            target.current_waypoint_index = 0
            target.is_active = True
            target.total_distance_traveled = 0.0
            target.time_elapsed = 0.0

        # Clear events and results
        self.event_queue.clear()
        self.results_logger.clear()

        # Clear performance data
        self._step_times.clear()
        self._detection_check_times.clear()

        print("Simulation reset")

    def get_results(self) -> Dict:
        """Get comprehensive simulation results.

        Returns:
            Dictionary with simulation results and performance metrics
        """
        summary = self.results_logger.get_summary()

        # Performance metrics
        avg_step_time = sum(self._step_times) / max(len(self._step_times), 1)
        avg_detection_time = sum(self._detection_check_times) / max(len(self._detection_check_times), 1)

        results = {
            'summary': summary.to_dict(),
            'detection_counts': {
                'by_sensor': self.results_logger.detection_count_by_sensor,
                'by_target': self.results_logger.detection_count_by_target,
                'by_sensor_type': self.results_logger.detection_count_by_sensor_type,
                'by_target_type': self.results_logger.detection_count_by_target_type
            },
            'coverage_analysis': self.results_logger.get_coverage_analysis(),
            'performance': {
                'total_steps': self.total_steps,
                'avg_step_time_s': avg_step_time,
                'avg_detection_time_s': avg_detection_time,
                'simulation_speed_factor': self.config.time_step_s / avg_step_time if avg_step_time > 0 else 0
            },
            'configuration': {
                'area_km2': self.coordinates.area_km2,
                'time_step_s': self.config.time_step_s,
                'num_sensors': len(self.sensors),
                'num_targets': len(self.targets),
                'atmosphere': self.atmosphere.get_atmospheric_summary()
            },
            'sensors': {
                sensor_id: {
                    'type': sensor.config.sensor_type.value,
                    'position': {
                        'x': sensor.config.position.x,
                        'y': sensor.config.position.y,
                        'z': sensor.config.position.z
                    },
                    'max_range_m': sensor.config.max_range_m,
                    'azimuth_deg': getattr(sensor.config, 'azimuth_deg', 0),
                    'fov_horizontal_deg': getattr(sensor.config, 'fov_horizontal_deg', 360),
                    'azimuth_coverage_deg': getattr(sensor.config, 'azimuth_coverage_deg', 360)
                }
                for sensor_id, sensor in self.sensors.items()
            },
            'targets': {
                target_id: {
                    'type': target.config.target_type.value,
                    'size_m2': target.config.size_m2,
                    'speed_ms': target.config.speed_ms,
                    'waypoints': [
                        {'x': wp.x, 'y': wp.y, 'z': wp.z}
                        for wp in target.config.waypoints
                    ]
                }
                for target_id, target in self.targets.items()
            },
            'simulation_config': {
                'area_bounds': {
                    'x_min': self.coordinates.x_min,
                    'x_max': self.coordinates.x_max,
                    'y_min': self.coordinates.y_min,
                    'y_max': self.coordinates.y_max
                }
            }
        }

        return results

    def get_current_state(self) -> Dict:
        """Get current simulation state snapshot.

        Returns:
            Current state of all simulation entities
        """
        return {
            'time_s': self.current_time_s,
            'is_running': self.is_running,
            'atmosphere': self.atmosphere.get_atmospheric_summary(),
            'sensors': {sid: sensor.get_sensor_info() for sid, sensor in self.sensors.items()},
            'targets': {tid: target.get_target_info() for tid, target in self.targets.items()},
            'pending_events': len(self.event_queue.get_pending_events())
        }

    def __str__(self) -> str:
        """String representation of simulation controller."""
        return (f"SimulationController(time={self.current_time_s:.1f}s, "
               f"{len(self.sensors)} sensors, {len(self.targets)} targets, "
               f"running={self.is_running})")

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"SimulationController(config={self.config}, "
               f"time={self.current_time_s}, steps={self.total_steps})")