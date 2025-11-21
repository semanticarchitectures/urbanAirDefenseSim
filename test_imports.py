#!/usr/bin/env python3
"""Simple import test for Phase 1 implementation.

Verifies that all core modules can be imported and basic functionality works.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Test that all modules can be imported without errors."""
    print("Testing imports...")

    try:
        # Core modules
        from air_defense_sim.core.geometry import Point3D, Vector3D, ViewFrustum
        from air_defense_sim.core.coordinates import CoordinateSystem
        from air_defense_sim.core.types import SensorType, TargetType
        print("✓ Core modules imported")

        # Terrain and atmosphere
        from air_defense_sim.terrain.terrain_manager import TerrainManager, Building
        from air_defense_sim.atmosphere.atmosphere import AtmosphereState, TimeOfDay, Weather
        print("✓ Terrain and atmosphere modules imported")

        # Sensors
        from air_defense_sim.sensors.sensor_base import SensorBase, DetectionResult
        from air_defense_sim.sensors.camera import Camera, CameraConfig
        from air_defense_sim.sensors.radar import Radar, RadarConfig
        print("✓ Sensor modules imported")

        # Targets
        from air_defense_sim.targets.target import Target, TargetConfig
        print("✓ Target modules imported")

        # Simulation
        from air_defense_sim.simulation.controller import SimulationController, SimulationConfig
        from air_defense_sim.simulation.events import EventQueue, create_weather_change_event
        from air_defense_sim.simulation.results import ResultsLogger
        print("✓ Simulation modules imported")

        return True
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False


def test_basic_functionality():
    """Test basic functionality without external dependencies."""
    print("\nTesting basic functionality...")

    try:
        # Import required modules
        from air_defense_sim.core.geometry import Point3D, Vector3D, calculate_azimuth
        from air_defense_sim.core.coordinates import CoordinateSystem
        from air_defense_sim.atmosphere.atmosphere import AtmosphereState, TimeOfDay, Weather
        from air_defense_sim.terrain.terrain_manager import TerrainManager
        from air_defense_sim.sensors.radar import Radar, RadarConfig
        from air_defense_sim.targets.target import Target, TargetConfig, TargetType
        from air_defense_sim.simulation.controller import SimulationController, SimulationConfig
        from air_defense_sim.core.types import SensorType

        # Test geometry
        p1 = Point3D(0, 0, 0)
        p2 = Point3D(3, 4, 0)
        distance = p1.distance_to(p2)
        assert abs(distance - 5.0) < 0.001, f"Distance calculation failed: {distance}"
        print("✓ Geometry calculations working")

        # Test coordinate system
        coords = CoordinateSystem((0, 1000, 0, 1000))
        assert coords.is_in_bounds(Point3D(500, 500, 0)), "Coordinate bounds check failed"
        print("✓ Coordinate system working")

        # Test atmosphere
        atmos = AtmosphereState(TimeOfDay.DAY, Weather.CLEAR, visibility_km=10.0)
        vis_factor = atmos.get_visibility_factor(SensorType.RADAR)
        assert 0.0 <= vis_factor <= 1.0, f"Visibility factor out of range: {vis_factor}"
        print("✓ Atmosphere model working")

        # Test terrain
        terrain = TerrainManager(base_elevation=100.0)
        elevation = terrain.get_elevation(500, 500)
        assert elevation == 100.0, f"Terrain elevation wrong: {elevation}"
        print("✓ Terrain manager working")

        # Test sensor
        radar_config = RadarConfig(
            sensor_id="test_radar",
            sensor_type=SensorType.RADAR,
            position=Point3D(0, 0, 100),
            max_range_m=1000,
            min_detectable_size_m2=0.1
        )
        radar = Radar(radar_config)
        assert radar.config.sensor_id == "test_radar", "Radar creation failed"
        print("✓ Sensor creation working")

        # Test target
        target_config = TargetConfig(
            target_id="test_target",
            target_type=TargetType.COMMERCIAL_DRONE,
            size_m2=0.5,
            speed_ms=10,
            waypoints=[Point3D(0, 0, 100), Point3D(1000, 0, 100)]
        )
        target = Target(target_config, terrain)
        assert target.config.target_id == "test_target", "Target creation failed"
        print("✓ Target creation working")

        # Test detection
        result = radar.can_detect(target, atmos, terrain)
        assert result.target_id == "test_target", "Detection failed"
        assert 0.0 <= result.probability <= 1.0, f"Detection probability invalid: {result.probability}"
        print("✓ Detection calculation working")

        # Test simulation setup
        sim_config = SimulationConfig(
            area_bounds=(0, 1000, 0, 1000),
            time_step_s=1.0
        )
        sim = SimulationController(sim_config)
        sim.add_sensor(radar)
        sim.add_target(target)

        assert len(sim.sensors) == 1, "Sensor addition failed"
        assert len(sim.targets) == 1, "Target addition failed"
        print("✓ Simulation setup working")

        print("\n🎉 All basic functionality tests passed!")
        return True

    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("=" * 50)
    print("Phase 1 Implementation Verification")
    print("=" * 50)

    # Test imports
    imports_ok = test_imports()

    if not imports_ok:
        print("\n❌ Import tests failed. Cannot proceed with functionality tests.")
        return False

    # Test functionality
    functionality_ok = test_basic_functionality()

    print("\n" + "=" * 50)
    print("VERIFICATION SUMMARY")
    print("=" * 50)

    if imports_ok and functionality_ok:
        print("✅ Phase 1 implementation is WORKING!")
        print("\nNext steps:")
        print("1. Set up Python environment: python -m venv venv && source venv/bin/activate")
        print("2. Install dependencies: pip install -r requirements.txt")
        print("3. Run full test scenario: python examples/basic_scenario.py")
        print("4. Run unit tests: pytest tests/")
        return True
    else:
        print("❌ Phase 1 implementation has ISSUES!")
        print("\nPlease review the error messages above and fix the implementation.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)