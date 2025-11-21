"""Basic tests for Phase 1 implementation.

Validates that all core components can be imported and basic functionality works.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from air_defense_sim.core.geometry import Point3D, Vector3D, ViewFrustum, calculate_azimuth, calculate_elevation
from air_defense_sim.core.coordinates import CoordinateSystem
from air_defense_sim.core.types import SensorType, TargetType
from air_defense_sim.terrain.terrain_manager import TerrainManager, Building
from air_defense_sim.atmosphere.atmosphere import AtmosphereState, TimeOfDay, Weather
from air_defense_sim.sensors.camera import Camera, CameraConfig
from air_defense_sim.sensors.radar import Radar, RadarConfig
from air_defense_sim.targets.target import Target, TargetConfig
from air_defense_sim.simulation.controller import SimulationController, SimulationConfig
from air_defense_sim.simulation.events import EventQueue, create_weather_change_event
from air_defense_sim.simulation.results import ResultsLogger


class TestPhase1BasicFunctionality:
    """Test basic functionality of all Phase 1 components."""

    def test_geometry_basics(self):
        """Test basic geometric operations."""
        p1 = Point3D(0, 0, 0)
        p2 = Point3D(3, 4, 0)

        # Distance calculation
        distance = p1.distance_to(p2)
        assert abs(distance - 5.0) < 0.001

        # Vector operations
        vec = Vector3D.from_points(p1, p2)
        assert vec.magnitude() == 5.0

        # Azimuth calculation
        azimuth = calculate_azimuth(p1, Point3D(0, 100, 0))  # Due north
        assert abs(azimuth) < 0.1

    def test_coordinate_system(self):
        """Test coordinate system management."""
        coords = CoordinateSystem((0, 1000, 0, 1000))

        # Bounds checking
        assert coords.is_in_bounds(Point3D(500, 500, 0))
        assert not coords.is_in_bounds(Point3D(1500, 500, 0))

        # Clamping
        clamped = coords.clamp_to_bounds(Point3D(1500, 500, 0))
        assert clamped.x == 1000
        assert clamped.y == 500

    def test_atmosphere_state(self):
        """Test atmospheric conditions."""
        atmos = AtmosphereState(
            time_of_day=TimeOfDay.DAY,
            weather=Weather.CLEAR,
            visibility_km=10.0
        )

        # Visibility factors
        eo_factor = atmos.get_visibility_factor(SensorType.EO_CAMERA)
        radar_factor = atmos.get_visibility_factor(SensorType.RADAR)

        assert 0.0 <= eo_factor <= 1.0
        assert 0.0 <= radar_factor <= 1.0
        assert radar_factor >= eo_factor  # Radar generally better in clear day

    def test_terrain_manager(self):
        """Test terrain management."""
        terrain = TerrainManager(base_elevation=100.0)

        # Elevation query
        elevation = terrain.get_elevation(500, 500)
        assert elevation == 100.0

        # Line of sight (Phase 1: always True)
        los = terrain.check_line_of_sight(Point3D(0, 0, 100), Point3D(1000, 1000, 200))
        assert los is True

        # Building addition
        building = Building(Point3D(500, 500, 100), 50, 50, 20)
        terrain.add_building(building)
        assert len(terrain.buildings) == 1

    def test_target_creation_and_movement(self):
        """Test target creation and movement."""
        terrain = TerrainManager()

        config = TargetConfig(
            target_id="test_target",
            target_type=TargetType.COMMERCIAL_DRONE,
            size_m2=0.5,
            speed_ms=10,
            waypoints=[Point3D(0, 0, 100), Point3D(1000, 0, 100)]
        )

        target = Target(config, terrain)

        # Initial state
        assert target.is_active
        assert target.get_position().x == 0

        # Update position
        target.update(10.0)  # 10 seconds at 10 m/s = 100m
        assert target.get_position().x == 100

    def test_camera_sensor(self):
        """Test camera sensor functionality."""
        camera_config = CameraConfig(
            sensor_id="test_camera",
            sensor_type=SensorType.EO_CAMERA,
            position=Point3D(0, 0, 50),
            max_range_m=1000,
            min_detectable_size_m2=0.1,
            azimuth_deg=0,
            elevation_deg=10,
            fov_horizontal_deg=60
        )

        camera = Camera(camera_config)

        # Point camera
        success = camera.point_at(Point3D(500, 500, 100))
        assert success

        # FOV adjustment
        success = camera.set_fov(30)  # Zoom in
        assert success
        assert camera.camera_config.fov_horizontal_deg == 30

    def test_radar_sensor(self):
        """Test radar sensor functionality."""
        radar_config = RadarConfig(
            sensor_id="test_radar",
            sensor_type=SensorType.RADAR,
            position=Point3D(0, 0, 100),
            max_range_m=5000,
            min_detectable_size_m2=0.1,
            azimuth_coverage_deg=360,
            elevation_coverage_deg=90
        )

        radar = Radar(radar_config)

        # Check configuration
        assert radar.radar_config.azimuth_coverage_deg == 360
        assert radar.config.max_range_m == 5000

    def test_detection_scenario(self):
        """Test basic detection scenario."""
        # Create minimal simulation
        config = SimulationConfig(
            area_bounds=(0, 1000, 0, 1000),
            time_step_s=1.0
        )
        sim = SimulationController(config)

        # Add radar
        radar = Radar(RadarConfig(
            sensor_id="test_radar",
            sensor_type=SensorType.RADAR,
            position=Point3D(500, 500, 100),
            max_range_m=1000,
            min_detectable_size_m2=0.1
        ))
        sim.add_sensor(radar)

        # Add target
        target = Target(
            TargetConfig(
                target_id="test_target",
                target_type=TargetType.COMMERCIAL_DRONE,
                size_m2=0.5,
                speed_ms=10,
                waypoints=[Point3D(0, 500, 100), Point3D(1000, 500, 100)]
            ),
            sim.terrain
        )
        sim.add_target(target)

        # Test detection
        result = radar.can_detect(target, sim.atmosphere, sim.terrain)
        assert result.target_id == "test_target"
        assert result.sensor_id == "test_radar"
        assert 0.0 <= result.probability <= 1.0

    def test_event_system(self):
        """Test event scheduling and handling."""
        queue = EventQueue()

        # Schedule event
        event = create_weather_change_event(10.0, "fog", 3.0)
        event_id = queue.schedule(event)

        assert queue.size() == 1
        assert not queue.is_empty()

        # Get events
        events = queue.get_events_at_time(10.0)
        assert len(events) == 1
        assert events[0].event_type.value == "weather_change"

    def test_results_logging(self):
        """Test results logging system."""
        logger = ResultsLogger()

        # Create mock detection result
        from air_defense_sim.sensors.sensor_base import DetectionResult

        result = DetectionResult(
            detected=True,
            probability=0.8,
            range_m=500,
            azimuth_deg=45,
            elevation_deg=10,
            target_id="test_target",
            sensor_id="test_sensor"
        )

        # Log detection
        logger.log_detection(10.0, result, "radar", "drone")

        # Check summary
        summary = logger.get_summary()
        assert summary.total_detections == 1
        assert summary.unique_targets_detected == 1

    def test_mini_simulation(self):
        """Test complete mini simulation."""
        # Quick simulation to verify integration
        config = SimulationConfig(
            area_bounds=(0, 1000, 0, 1000),
            time_step_s=1.0
        )
        sim = SimulationController(config)

        # Add components
        radar = Radar(RadarConfig(
            sensor_id="radar1",
            sensor_type=SensorType.RADAR,
            position=Point3D(500, 500, 100),
            max_range_m=800,
            min_detectable_size_m2=0.1
        ))
        sim.add_sensor(radar)

        target = Target(
            TargetConfig(
                target_id="target1",
                target_type=TargetType.COMMERCIAL_DRONE,
                size_m2=0.5,
                speed_ms=20,
                waypoints=[Point3D(100, 500, 100), Point3D(900, 500, 100)]
            ),
            sim.terrain
        )
        sim.add_target(target)

        # Run short simulation
        results = sim.run(duration_s=10.0)

        # Verify results
        assert results['summary']['duration_s'] >= 9.0
        assert results['summary']['total_detection_opportunities'] > 0
        assert results['performance']['total_steps'] >= 9


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestPhase1BasicFunctionality()

    print("Running Phase 1 Basic Tests...")

    tests = [
        test_instance.test_geometry_basics,
        test_instance.test_coordinate_system,
        test_instance.test_atmosphere_state,
        test_instance.test_terrain_manager,
        test_instance.test_target_creation_and_movement,
        test_instance.test_camera_sensor,
        test_instance.test_radar_sensor,
        test_instance.test_detection_scenario,
        test_instance.test_event_system,
        test_instance.test_results_logging,
        test_instance.test_mini_simulation
    ]

    passed = 0
    for test_func in tests:
        try:
            test_func()
            print(f"✓ {test_func.__name__}")
            passed += 1
        except Exception as e:
            print(f"✗ {test_func.__name__}: {e}")

    print(f"\nTest Results: {passed}/{len(tests)} passed")

    if passed == len(tests):
        print("🎉 All basic tests passed! Phase 1 implementation is functional.")
    else:
        print("⚠️  Some tests failed. Check implementation details.")