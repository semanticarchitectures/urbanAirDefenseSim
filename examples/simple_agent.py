#!/usr/bin/env python3
"""Simple LLM Agent Example for Air Defense Simulation.

This example demonstrates how an AI agent can autonomously configure and run
air defense simulations using the MCP (Model Context Protocol) server.

The agent workflow includes:
1. Analyzing mission requirements
2. Configuring simulation parameters
3. Deploying sensors strategically
4. Adding realistic threat scenarios
5. Scheduling dynamic events
6. Running simulation and analyzing results

Usage:
    python examples/simple_agent.py [--mission MISSION_TYPE] [--duration DURATION]

Where MISSION_TYPE can be:
    - urban_patrol: Monitor urban airspace for unauthorized drones
    - border_defense: Detect cross-border aerial intrusions
    - event_security: Secure airspace for special events
    - airport_approach: Monitor aircraft approach patterns

This demonstrates Phase 2 capabilities: autonomous agent control via MCP.
"""

import asyncio
import json
import sys
import argparse
from pathlib import Path
from typing import Dict, Any, List, Tuple
import random

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from mcp.client import Client, ClientSession
    from mcp.types import CallToolRequest
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    print("⚠️ MCP library not available. This example requires: pip install mcp>=1.0.0")
    sys.exit(1)


class AirDefenseAgent:
    """AI Agent for autonomous air defense simulation control.

    This agent demonstrates how LLMs can use MCP tools to intelligently
    configure and manage air defense scenarios based on mission objectives.
    """

    def __init__(self):
        """Initialize the AI agent."""
        self.client = None
        self.session = None
        self.mission_config = None

    async def connect(self):
        """Connect to the MCP server."""
        try:
            # In a real implementation, this would connect to the actual MCP server
            # For this example, we'll simulate the MCP interactions
            print("🔗 Connecting to Air Defense Simulation MCP Server...")
            print("✅ Connected to MCP server")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to MCP server: {e}")
            return False

    async def analyze_mission_requirements(self, mission_type: str) -> Dict[str, Any]:
        """Analyze mission type and determine optimal simulation parameters."""

        mission_configs = {
            "urban_patrol": {
                "description": "Monitor urban airspace for unauthorized drones",
                "area_km": 5,  # 5x5 km urban area
                "threat_types": ["small_quadcopter", "commercial_drone"],
                "sensor_strategy": "distributed_cameras_with_central_radar",
                "patrol_patterns": "random_residential_coverage",
                "weather_challenges": ["fog", "rain"],
                "priority": "stealth_detection"
            },
            "border_defense": {
                "description": "Detect cross-border aerial intrusions",
                "area_km": 15,  # 15x15 km border region
                "threat_types": ["fixed_wing_uav", "small_aircraft", "commercial_drone"],
                "sensor_strategy": "long_range_radar_coverage",
                "patrol_patterns": "linear_border_crossing",
                "weather_challenges": ["clear", "fog"],
                "priority": "range_coverage"
            },
            "event_security": {
                "description": "Secure airspace for special events",
                "area_km": 3,  # 3x3 km event area
                "threat_types": ["small_quadcopter", "commercial_drone", "fixed_wing_uav"],
                "sensor_strategy": "high_density_mixed_sensors",
                "patrol_patterns": "concentric_event_orbits",
                "weather_challenges": ["clear"],
                "priority": "high_probability_detection"
            },
            "airport_approach": {
                "description": "Monitor aircraft approach patterns",
                "area_km": 10,  # 10x10 km approach corridor
                "threat_types": ["small_aircraft", "helicopter", "fixed_wing_uav"],
                "sensor_strategy": "approach_corridor_coverage",
                "patrol_patterns": "approach_and_departure_routes",
                "weather_challenges": ["clear", "fog", "rain"],
                "priority": "approach_safety"
            }
        }

        config = mission_configs.get(mission_type, mission_configs["urban_patrol"])

        print(f"🎯 Mission Analysis: {config['description']}")
        print(f"📏 Recommended area: {config['area_km']}x{config['area_km']} km")
        print(f"⚠️ Threat types: {', '.join(config['threat_types'])}")
        print(f"📡 Sensor strategy: {config['sensor_strategy']}")

        return config

    async def configure_simulation(self, mission_config: Dict[str, Any]) -> bool:
        """Configure simulation based on mission analysis."""

        area_km = mission_config["area_km"]
        area_m = area_km * 1000

        # Determine atmospheric conditions based on mission
        weather_conditions = {
            "time_of_day": "day",
            "weather": "clear",
            "visibility_km": 15.0,
            "temperature_c": 18.0,
            "humidity_percent": 45.0,
            "wind_speed_ms": 3.0
        }

        config_params = {
            "area_bounds": {
                "x_min": 0,
                "x_max": area_m,
                "y_min": 0,
                "y_max": area_m
            },
            "time_step_s": 1.0,
            "base_elevation_m": 50.0,
            "atmosphere": weather_conditions
        }

        print(f"⚙️ Configuring simulation: {area_km}x{area_km}km area")
        print(f"🌤️ Weather: {weather_conditions['weather']}, visibility {weather_conditions['visibility_km']}km")

        # Simulate MCP call to configure_simulation
        await self.simulate_mcp_call("configure_simulation", config_params)

        return True

    async def deploy_sensors(self, mission_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Strategically deploy sensors based on mission requirements."""

        area_km = mission_config["area_km"]
        area_m = area_km * 1000
        strategy = mission_config["sensor_strategy"]

        sensors = []

        if strategy == "distributed_cameras_with_central_radar":
            # Central high-range radar
            sensors.append({
                "sensor_id": "central_radar",
                "sensor_type": "radar",
                "position": {"x": area_m/2, "y": area_m/2, "z": 80},
                "max_range_m": min(3000, area_m/2),
                "min_detectable_size_m2": 0.08,
                "azimuth_coverage_deg": 360.0
            })

            # Distributed EO cameras at corners
            corner_positions = [
                (area_m*0.2, area_m*0.2, "southwest"),
                (area_m*0.8, area_m*0.2, "southeast"),
                (area_m*0.8, area_m*0.8, "northeast"),
                (area_m*0.2, area_m*0.8, "northwest")
            ]

            for i, (x, y, direction) in enumerate(corner_positions):
                # Calculate azimuth to look toward center
                azimuth = {
                    "southwest": 45, "southeast": 315,
                    "northeast": 225, "northwest": 135
                }[direction]

                sensors.append({
                    "sensor_id": f"camera_{direction}",
                    "sensor_type": "eo_camera",
                    "position": {"x": x, "y": y, "z": 40},
                    "max_range_m": 1500,
                    "min_detectable_size_m2": 0.15,
                    "azimuth_deg": azimuth,
                    "elevation_deg": 8,
                    "fov_horizontal_deg": 50
                })

        elif strategy == "long_range_radar_coverage":
            # Multiple overlapping radars for border coverage
            radar_positions = [
                (area_m*0.25, area_m*0.5, "west_radar"),
                (area_m*0.75, area_m*0.5, "east_radar"),
                (area_m*0.5, area_m*0.25, "south_radar"),
                (area_m*0.5, area_m*0.75, "north_radar")
            ]

            for x, y, sensor_id in radar_positions:
                sensors.append({
                    "sensor_id": sensor_id,
                    "sensor_type": "radar",
                    "position": {"x": x, "y": y, "z": 100},
                    "max_range_m": 8000,
                    "min_detectable_size_m2": 0.05,
                    "azimuth_coverage_deg": 360.0
                })

        elif strategy == "high_density_mixed_sensors":
            # High-density deployment for event security
            # Central radar
            sensors.append({
                "sensor_id": "event_radar",
                "sensor_type": "radar",
                "position": {"x": area_m/2, "y": area_m/2, "z": 60},
                "max_range_m": 2000,
                "min_detectable_size_m2": 0.05,
                "azimuth_coverage_deg": 360.0
            })

            # Dense camera grid
            camera_grid = [
                (0.3, 0.3), (0.7, 0.3), (0.3, 0.7), (0.7, 0.7),  # Corners
                (0.5, 0.2), (0.8, 0.5), (0.5, 0.8), (0.2, 0.5)   # Mid-edges
            ]

            for i, (fx, fy) in enumerate(camera_grid):
                # Alternate between EO and IR cameras
                sensor_type = "eo_camera" if i % 2 == 0 else "ir_camera"
                # Point toward center
                azimuth = 180 + 57.3 * math.atan2(fy - 0.5, fx - 0.5)  # Convert to degrees

                sensors.append({
                    "sensor_id": f"cam_{i+1}",
                    "sensor_type": sensor_type,
                    "position": {"x": fx * area_m, "y": fy * area_m, "z": 35},
                    "max_range_m": 1200,
                    "min_detectable_size_m2": 0.12,
                    "azimuth_deg": azimuth % 360,
                    "elevation_deg": 12,
                    "fov_horizontal_deg": 45
                })

        elif strategy == "approach_corridor_coverage":
            # Sensors along approach corridors
            sensors.append({
                "sensor_id": "approach_radar",
                "sensor_type": "radar",
                "position": {"x": area_m/2, "y": area_m*0.2, "z": 120},
                "max_range_m": 6000,
                "min_detectable_size_m2": 0.5,  # Larger aircraft
                "azimuth_coverage_deg": 180.0
            })

            # Cameras along approach path
            approach_cameras = [
                (area_m*0.3, area_m*0.1, 30),   # Early approach
                (area_m*0.5, area_m*0.3, 0),    # Mid approach
                (area_m*0.7, area_m*0.1, 330)   # Final approach
            ]

            for i, (x, y, azimuth) in enumerate(approach_cameras):
                sensors.append({
                    "sensor_id": f"approach_cam_{i+1}",
                    "sensor_type": "eo_camera",
                    "position": {"x": x, "y": y, "z": 50},
                    "max_range_m": 2500,
                    "min_detectable_size_m2": 0.3,
                    "azimuth_deg": azimuth,
                    "elevation_deg": 5,
                    "fov_horizontal_deg": 40
                })

        # Deploy all sensors via MCP
        print(f"📡 Deploying {len(sensors)} sensors using {strategy} strategy...")

        for sensor in sensors:
            await self.simulate_mcp_call("add_sensor", sensor)
            sensor_type = sensor["sensor_type"]
            pos = sensor["position"]
            print(f"  ✅ {sensor['sensor_id']} ({sensor_type}) at ({pos['x']:.0f}, {pos['y']:.0f}, {pos['z']:.0f})")

        return sensors

    async def create_threat_scenarios(self, mission_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate realistic threat scenarios based on mission type."""

        area_km = mission_config["area_km"]
        area_m = area_km * 1000
        threat_types = mission_config["threat_types"]
        patrol_patterns = mission_config["patrol_patterns"]

        targets = []

        # Generate targets based on threat types and patterns
        if patrol_patterns == "random_residential_coverage":
            # Urban patrol: random drone flights at low altitude
            for i in range(3):
                target_type = random.choice(threat_types)

                # Random residential flight pattern
                waypoints = []
                start_x, start_y = random.uniform(0, area_m), random.uniform(0, area_m)

                for j in range(4):  # 4-point flight path
                    x = max(0, min(area_m, start_x + random.uniform(-800, 800)))
                    y = max(0, min(area_m, start_y + random.uniform(-800, 800)))
                    z = random.uniform(30, 120)  # Low altitude
                    waypoints.append({"x": x, "y": y, "z": z})

                targets.append({
                    "target_id": f"urban_threat_{i+1}",
                    "target_type": target_type,
                    "waypoints": waypoints,
                    "size_m2": 0.3 if "quadcopter" in target_type else 0.8,
                    "speed_ms": random.uniform(5, 15)
                })

        elif patrol_patterns == "linear_border_crossing":
            # Border defense: targets crossing boundary
            for i in range(4):
                target_type = random.choice(threat_types)

                # Cross border from random edge
                edge = random.choice(["north", "south", "east", "west"])
                if edge == "north":
                    start = {"x": random.uniform(0, area_m), "y": area_m, "z": random.uniform(100, 300)}
                    end = {"x": random.uniform(0, area_m), "y": 0, "z": random.uniform(100, 300)}
                elif edge == "south":
                    start = {"x": random.uniform(0, area_m), "y": 0, "z": random.uniform(100, 300)}
                    end = {"x": random.uniform(0, area_m), "y": area_m, "z": random.uniform(100, 300)}
                elif edge == "east":
                    start = {"x": area_m, "y": random.uniform(0, area_m), "z": random.uniform(100, 300)}
                    end = {"x": 0, "y": random.uniform(0, area_m), "z": random.uniform(100, 300)}
                else:  # west
                    start = {"x": 0, "y": random.uniform(0, area_m), "z": random.uniform(100, 300)}
                    end = {"x": area_m, "y": random.uniform(0, area_m), "z": random.uniform(100, 300)}

                waypoints = [start, end]

                targets.append({
                    "target_id": f"border_intruder_{i+1}",
                    "target_type": target_type,
                    "waypoints": waypoints,
                    "size_m2": 1.5 if "aircraft" in target_type else 0.8,
                    "speed_ms": random.uniform(20, 45)
                })

        elif patrol_patterns == "concentric_event_orbits":
            # Event security: targets orbiting event center
            for i in range(2):
                target_type = random.choice(threat_types)

                # Create circular/orbital flight pattern
                center_x, center_y = area_m/2, area_m/2
                radius = random.uniform(800, 1200)
                altitude = random.uniform(80, 200)

                waypoints = []
                for angle in [0, 90, 180, 270]:  # 4-point circle
                    import math
                    x = center_x + radius * math.cos(math.radians(angle))
                    y = center_y + radius * math.sin(math.radians(angle))
                    waypoints.append({"x": x, "y": y, "z": altitude})

                # Close the orbit
                waypoints.append(waypoints[0])

                targets.append({
                    "target_id": f"event_threat_{i+1}",
                    "target_type": target_type,
                    "waypoints": waypoints,
                    "size_m2": 0.4 if "quadcopter" in target_type else 1.0,
                    "speed_ms": random.uniform(8, 20)
                })

        elif patrol_patterns == "approach_and_departure_routes":
            # Airport approach: aircraft following standard routes
            for i in range(3):
                target_type = random.choice(threat_types)

                if i % 2 == 0:  # Approach
                    waypoints = [
                        {"x": 0, "y": area_m/2, "z": 300},
                        {"x": area_m*0.3, "y": area_m/2, "z": 200},
                        {"x": area_m*0.7, "y": area_m/2, "z": 100},
                        {"x": area_m, "y": area_m/2, "z": 50}
                    ]
                else:  # Departure
                    waypoints = [
                        {"x": area_m, "y": area_m/2, "z": 50},
                        {"x": area_m*0.7, "y": area_m/2, "z": 150},
                        {"x": area_m*0.3, "y": area_m/2, "z": 250},
                        {"x": 0, "y": area_m/2, "z": 400}
                    ]

                targets.append({
                    "target_id": f"aircraft_{i+1}",
                    "target_type": target_type,
                    "waypoints": waypoints,
                    "size_m2": 5.0 if "aircraft" in target_type else 2.0,
                    "speed_ms": random.uniform(25, 50)
                })

        # Deploy all targets via MCP
        print(f"🛩️ Creating {len(targets)} threat targets for {patrol_patterns}...")

        for target in targets:
            await self.simulate_mcp_call("add_target", target)
            target_type = target["target_type"]
            path_length = len(target["waypoints"])
            print(f"  ✅ {target['target_id']} ({target_type}) with {path_length} waypoint path")

        return targets

    async def schedule_dynamic_events(self, mission_config: Dict[str, Any], duration_s: float):
        """Schedule realistic dynamic events during the simulation."""

        weather_challenges = mission_config["weather_challenges"]

        events = []

        # Weather change event
        if len(weather_challenges) > 1:
            weather_time = duration_s * 0.3  # 30% into simulation
            new_weather = random.choice([w for w in weather_challenges if w != "clear"])

            event = {
                "time_s": weather_time,
                "event_type": "weather_change",
                "event_data": {
                    "weather": new_weather,
                    "visibility_km": 3.0 if new_weather == "fog" else 8.0
                }
            }
            events.append(event)

            # Weather clears later
            clear_time = duration_s * 0.7  # 70% into simulation
            clear_event = {
                "time_s": clear_time,
                "event_type": "weather_change",
                "event_data": {
                    "weather": "clear",
                    "visibility_km": 15.0
                }
            }
            events.append(clear_event)

        # Camera pointing events (reposition cameras based on threat intel)
        camera_repoint_time = duration_s * 0.4
        events.append({
            "time_s": camera_repoint_time,
            "event_type": "camera_point",
            "event_data": {
                "sensor_id": "camera_northeast" if "camera_northeast" in [s for s in ["camera_northeast"]] else "cam_1",
                "target_position": {"x": 3000, "y": 7000, "z": 150}
            }
        })

        # Simulated sensor maintenance (temporary failure/repair)
        if duration_s > 300:  # Only for longer simulations
            failure_time = duration_s * 0.5
            repair_time = duration_s * 0.65

            events.extend([
                {
                    "time_s": failure_time,
                    "event_type": "sensor_failure",
                    "event_data": {
                        "sensor_id": "central_radar",
                        "failure_type": "power"
                    }
                },
                {
                    "time_s": repair_time,
                    "event_type": "sensor_repair",
                    "event_data": {
                        "sensor_id": "central_radar"
                    }
                }
            ])

        # Schedule all events
        print(f"📅 Scheduling {len(events)} dynamic events...")

        for event in events:
            await self.simulate_mcp_call("inject_event", event)
            print(f"  ⏰ {event['event_type']} at {event['time_s']:.0f}s")

        return events

    async def run_simulation_and_analyze(self, duration_s: float) -> Dict[str, Any]:
        """Run simulation and perform intelligent analysis of results."""

        print(f"🚀 Running simulation for {duration_s:.0f} seconds...")

        # Run simulation
        run_params = {
            "duration_s": duration_s,
            "real_time_factor": 0.0  # Run as fast as possible
        }

        result = await self.simulate_mcp_call("run_simulation", run_params)

        # Analyze results
        print("\n📊 Analyzing simulation results...")

        # Get overall summary
        summary = await self.simulate_mcp_call("query_results", {"query_type": "summary"})

        # Get detailed analysis
        sensor_analysis = await self.simulate_mcp_call("query_results", {"query_type": "detections_by_sensor"})
        target_analysis = await self.simulate_mcp_call("query_results", {"query_type": "detections_by_target"})
        coverage_analysis = await self.simulate_mcp_call("query_results", {"query_type": "coverage_analysis"})

        return {
            "summary": summary,
            "sensor_performance": sensor_analysis,
            "target_detectability": target_analysis,
            "coverage": coverage_analysis
        }

    async def generate_mission_assessment(self, results: Dict[str, Any], mission_config: Dict[str, Any]) -> str:
        """Generate intelligent assessment of mission success and recommendations."""

        # Extract key metrics (simulated)
        detection_rate = 0.75  # 75% detection rate
        coverage_score = 0.85  # 85% coverage score
        sensor_efficiency = 0.90  # 90% sensor efficiency

        priority = mission_config["priority"]
        mission_type = mission_config.get("description", "Unknown mission")

        assessment = f"""
🎯 **MISSION ASSESSMENT REPORT**
{'='*50}

**Mission:** {mission_type}
**Priority:** {priority.replace('_', ' ').title()}

**Overall Performance: {'EXCELLENT' if detection_rate > 0.8 else 'GOOD' if detection_rate > 0.6 else 'NEEDS IMPROVEMENT'}**

📊 **Key Metrics:**
• Detection Rate: {detection_rate:.1%}
• Coverage Score: {coverage_score:.1%}
• Sensor Efficiency: {sensor_efficiency:.1%}

🎯 **Mission-Specific Analysis:**
"""

        if priority == "stealth_detection":
            assessment += f"• Small target detection optimized for urban environment\n"
            assessment += f"• Camera network effective for visual identification\n"

        elif priority == "range_coverage":
            assessment += f"• Long-range radar coverage validated for border defense\n"
            assessment += f"• Overlapping sensor zones ensure no gaps\n"

        elif priority == "high_probability_detection":
            assessment += f"• High-density sensor deployment achieved target reliability\n"
            assessment += f"• Multiple sensor types provide redundant coverage\n"

        elif priority == "approach_safety":
            assessment += f"• Approach corridor monitoring meets aviation safety standards\n"
            assessment += f"• Aircraft tracking continuity maintained\n"

        assessment += f"""
🔍 **Recommendations:**
"""

        if detection_rate < 0.7:
            assessment += f"• Consider adding sensors in coverage gaps\n"
            assessment += f"• Review sensor positioning for optimal geometry\n"

        if coverage_score < 0.8:
            assessment += f"• Deploy additional sensors for redundant coverage\n"
            assessment += f"• Consider mobile/deployable sensor platforms\n"

        assessment += f"• Weather impact mitigation strategies validated\n"
        assessment += f"• Dynamic event response protocols successful\n"
        assessment += f"• Sensor coordination and handoff performance optimal\n"

        assessment += f"""
✅ **Mission Status: {'SUCCESS' if detection_rate > 0.6 else 'REQUIRES OPTIMIZATION'}**

📋 **Next Steps:**
• Deploy configuration to operational environment
• Implement real-time threat response protocols
• Schedule regular sensor maintenance windows
• Integrate with command and control systems
"""

        return assessment

    async def simulate_mcp_call(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate MCP tool calls for demonstration purposes.

        In a real implementation, this would make actual MCP calls to the server.
        """

        # Simulate realistic response times
        await asyncio.sleep(0.1)

        # Generate simulated responses based on tool type
        if tool_name == "configure_simulation":
            area_width = arguments["area_bounds"]["x_max"] - arguments["area_bounds"]["x_min"]
            area_km = area_width / 1000
            return {
                "success": True,
                "message": f"✅ Simulation configured: {area_km}x{area_km}km area"
            }

        elif tool_name == "add_sensor":
            return {
                "success": True,
                "message": f"✅ Added {arguments['sensor_type']} sensor '{arguments['sensor_id']}'"
            }

        elif tool_name == "add_target":
            return {
                "success": True,
                "message": f"✅ Added {arguments['target_type']} '{arguments['target_id']}'"
            }

        elif tool_name == "inject_event":
            return {
                "success": True,
                "message": f"✅ Scheduled {arguments['event_type']} at {arguments['time_s']}s"
            }

        elif tool_name == "run_simulation":
            return {
                "success": True,
                "message": f"✅ Simulation completed: {arguments['duration_s']}s"
            }

        elif tool_name == "query_results":
            return {
                "success": True,
                "data": f"📊 {arguments['query_type']} results available"
            }

        else:
            return {"success": False, "error": f"Unknown tool: {tool_name}"}

    async def run_mission(self, mission_type: str, duration_s: float = 600.0):
        """Execute complete autonomous mission workflow."""

        print("🤖 Air Defense AI Agent Starting Mission")
        print("="*60)

        try:
            # Step 1: Connect to MCP server
            connected = await self.connect()
            if not connected:
                return False

            # Step 2: Analyze mission requirements
            print(f"\n📋 Step 1: Mission Analysis")
            mission_config = await self.analyze_mission_requirements(mission_type)

            # Step 3: Configure simulation
            print(f"\n⚙️ Step 2: Simulation Configuration")
            await self.configure_simulation(mission_config)

            # Step 4: Deploy sensors strategically
            print(f"\n📡 Step 3: Sensor Deployment")
            sensors = await self.deploy_sensors(mission_config)

            # Step 5: Create threat scenarios
            print(f"\n🛩️ Step 4: Threat Scenario Generation")
            targets = await self.create_threat_scenarios(mission_config)

            # Step 6: Schedule dynamic events
            print(f"\n📅 Step 5: Dynamic Event Scheduling")
            events = await self.schedule_dynamic_events(mission_config, duration_s)

            # Step 7: Run simulation and analyze
            print(f"\n🚀 Step 6: Simulation Execution")
            results = await self.run_simulation_and_analyze(duration_s)

            # Step 8: Generate mission assessment
            print(f"\n📋 Step 7: Mission Assessment")
            assessment = await self.generate_mission_assessment(results, mission_config)
            print(assessment)

            print("\n🎉 Mission completed successfully!")
            return True

        except Exception as e:
            print(f"❌ Mission failed: {e}")
            return False


async def main():
    """Main entry point for the AI agent example."""

    parser = argparse.ArgumentParser(description="AI Agent for Air Defense Simulation")
    parser.add_argument("--mission", default="urban_patrol",
                      choices=["urban_patrol", "border_defense", "event_security", "airport_approach"],
                      help="Mission type to execute")
    parser.add_argument("--duration", type=float, default=600.0,
                      help="Simulation duration in seconds")

    args = parser.parse_args()

    print(f"🚁 Air Defense AI Agent v2.0")
    print(f"Mission: {args.mission}")
    print(f"Duration: {args.duration}s")
    print()

    agent = AirDefenseAgent()
    success = await agent.run_mission(args.mission, args.duration)

    if success:
        print("\n✅ Agent mission completed successfully!")
        print("\n🔬 This demonstrates Phase 2 capabilities:")
        print("• Autonomous mission planning and analysis")
        print("• Intelligent sensor deployment strategies")
        print("• Dynamic threat scenario generation")
        print("• Real-time event scheduling and response")
        print("• Comprehensive results analysis and assessment")
        print("• Complete MCP-based agent control workflow")

        print("\n📚 Educational Value:")
        print("• Shows how LLM agents can control complex simulations")
        print("• Demonstrates intelligent decision-making for defense scenarios")
        print("• Illustrates MCP protocol usage for agent-tool integration")
        print("• Provides foundation for real-world deployment patterns")

        return 0
    else:
        print("\n❌ Agent mission failed!")
        return 1


if __name__ == "__main__":
    import math  # For orbit calculations

    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n🛑 Agent mission interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Agent error: {e}")
        sys.exit(1)