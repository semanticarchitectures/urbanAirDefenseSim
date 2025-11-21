"""MCP Server for Air Defense Simulation.

This module implements a Model Context Protocol server that allows LLM agents
to configure, control, and analyze air defense simulation scenarios.
"""

import asyncio
import json
from typing import Optional, Dict, Any, List
from pathlib import Path

try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent
    MCP_AVAILABLE = True
except ImportError:
    # Graceful fallback if MCP not installed
    MCP_AVAILABLE = False
    Server = None
    Tool = None
    TextContent = None

from ..simulation.controller import SimulationController, SimulationConfig
from ..core.geometry import Point3D
from ..sensors.camera import Camera, CameraConfig
from ..sensors.radar import Radar, RadarConfig
from ..targets.target import Target, TargetConfig, TargetType
from ..atmosphere.atmosphere import TimeOfDay, Weather, AtmosphereState
from ..core.types import SensorType
from ..simulation.events import (
    create_weather_change_event, create_sensor_failure_event,
    create_sensor_repair_event, create_camera_point_event
)


class AirDefenseSimMCP:
    """MCP Server for Air Defense Simulation control.

    Provides LLM agents with tools to configure scenarios, run simulations,
    control sensors, and analyze results through the Model Context Protocol.
    """

    def __init__(self):
        """Initialize MCP server."""
        if not MCP_AVAILABLE:
            raise ImportError("MCP library not available. Install with: pip install mcp>=1.0.0")

        self.server = Server("air-defense-sim")
        self.sim: Optional[SimulationController] = None
        self.sim_config: Optional[SimulationConfig] = None

        # Register all MCP tools
        self._register_tools()

    def _register_tools(self):
        """Register all MCP tools for simulation control."""

        @self.server.call_tool()
        async def configure_simulation(arguments: dict) -> List[TextContent]:
            """Configure new simulation instance with area bounds and conditions.

            Creates a new simulation with specified parameters including area size,
            atmospheric conditions, and simulation settings.
            """
            try:
                area_bounds = arguments["area_bounds"]
                bounds_tuple = (
                    area_bounds["x_min"],
                    area_bounds["x_max"],
                    area_bounds["y_min"],
                    area_bounds["y_max"]
                )

                # Parse atmospheric conditions
                atmos_data = arguments.get("atmosphere", {})
                initial_atmosphere = {
                    "time_of_day": TimeOfDay(atmos_data.get("time_of_day", "day")),
                    "weather": Weather(atmos_data.get("weather", "clear")),
                    "visibility_km": atmos_data.get("visibility_km", 10.0),
                    "temperature_c": atmos_data.get("temperature_c", 15.0),
                    "humidity_percent": atmos_data.get("humidity_percent", 50.0),
                    "wind_speed_ms": atmos_data.get("wind_speed_ms", 5.0)
                }

                self.sim_config = SimulationConfig(
                    area_bounds=bounds_tuple,
                    time_step_s=arguments.get("time_step_s", 1.0),
                    base_elevation_m=arguments.get("base_elevation_m", 0.0),
                    initial_atmosphere=initial_atmosphere,
                    coordinate_origin_lat=arguments.get("coordinate_origin_lat", 0.0),
                    coordinate_origin_lon=arguments.get("coordinate_origin_lon", 0.0)
                )

                self.sim = SimulationController(self.sim_config)

                area_width = bounds_tuple[1] - bounds_tuple[0]
                area_height = bounds_tuple[3] - bounds_tuple[2]
                area_km2 = (area_width * area_height) / 1_000_000

                return [TextContent(
                    type="text",
                    text=f"✅ Simulation configured successfully!\n"
                         f"📏 Area: {area_width/1000:.1f}km × {area_height/1000:.1f}km ({area_km2:.1f} km²)\n"
                         f"🌍 Base elevation: {self.sim_config.base_elevation_m}m\n"
                         f"🌤️ Conditions: {initial_atmosphere['weather'].value}, "
                         f"{initial_atmosphere['time_of_day'].value}, "
                         f"visibility {initial_atmosphere['visibility_km']}km\n"
                         f"⏱️ Time step: {self.sim_config.time_step_s}s"
                )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error configuring simulation: {str(e)}"
                )]

        @self.server.call_tool()
        async def add_sensor(arguments: dict) -> List[TextContent]:
            """Add a sensor (radar or camera) to the simulation.

            Supports radar sensors with 360° coverage and camera sensors with
            pan/tilt/zoom capabilities and configurable field of view.
            """
            if not self.sim:
                return [TextContent(type="text", text="❌ Error: Simulation not configured. Call configure_simulation first.")]

            try:
                sensor_id = arguments["sensor_id"]
                sensor_type_str = arguments["sensor_type"]
                sensor_type = SensorType(sensor_type_str)

                position = Point3D(
                    arguments["position"]["x"],
                    arguments["position"]["y"],
                    arguments["position"]["z"]
                )

                max_range_m = arguments["max_range_m"]
                min_detectable_size_m2 = arguments["min_detectable_size_m2"]

                if sensor_type == SensorType.RADAR:
                    sensor = Radar(RadarConfig(
                        sensor_id=sensor_id,
                        sensor_type=sensor_type,
                        position=position,
                        max_range_m=max_range_m,
                        min_detectable_size_m2=min_detectable_size_m2,
                        azimuth_coverage_deg=arguments.get("azimuth_coverage_deg", 360.0),
                        elevation_coverage_deg=arguments.get("elevation_coverage_deg", 90.0),
                        min_elevation_deg=arguments.get("min_elevation_deg", 0.0),
                        max_elevation_deg=arguments.get("max_elevation_deg", 90.0),
                        beam_width_deg=arguments.get("beam_width_deg", 2.0),
                        update_rate_hz=arguments.get("update_rate_hz", 1.0)
                    ))

                    coverage_desc = f"{sensor.radar_config.azimuth_coverage_deg}° azimuth" if sensor.radar_config.azimuth_coverage_deg < 360 else "360° coverage"

                else:  # Camera (EO or IR)
                    sensor = Camera(CameraConfig(
                        sensor_id=sensor_id,
                        sensor_type=sensor_type,
                        position=position,
                        max_range_m=max_range_m,
                        min_detectable_size_m2=min_detectable_size_m2,
                        azimuth_deg=arguments.get("azimuth_deg", 0.0),
                        elevation_deg=arguments.get("elevation_deg", 0.0),
                        fov_horizontal_deg=arguments.get("fov_horizontal_deg", 60.0),
                        fov_vertical_deg=arguments.get("fov_vertical_deg", 45.0),
                        detection_threshold=arguments.get("detection_threshold", 0.5)
                    ))

                    coverage_desc = f"FOV: {sensor.camera_config.fov_horizontal_deg}°×{sensor.camera_config.fov_vertical_deg}°"

                self.sim.add_sensor(sensor)

                return [TextContent(
                    type="text",
                    text=f"✅ Added {sensor_type.value} sensor '{sensor_id}'\n"
                         f"📍 Position: ({position.x:.0f}, {position.y:.0f}, {position.z:.0f})\n"
                         f"📡 Range: {max_range_m}m\n"
                         f"🎯 {coverage_desc}\n"
                         f"📊 Total sensors: {len(self.sim.sensors)}"
                )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error adding sensor: {str(e)}"
                )]

        @self.server.call_tool()
        async def add_target(arguments: dict) -> List[TextContent]:
            """Add a moving target (aircraft/drone) to the simulation.

            Creates targets with configurable flight paths, speeds, and behaviors
            including altitude-above-ground-level (AGL) mode.
            """
            if not self.sim:
                return [TextContent(type="text", text="❌ Error: Simulation not configured. Call configure_simulation first.")]

            try:
                target_id = arguments["target_id"]
                target_type = TargetType(arguments["target_type"])

                waypoints = [
                    Point3D(wp["x"], wp["y"], wp["z"])
                    for wp in arguments["waypoints"]
                ]

                size_m2 = arguments["size_m2"]
                speed_ms = arguments["speed_ms"]
                maintain_agl = arguments.get("maintain_agl", False)
                altitude_agl = arguments.get("altitude_agl")

                target_config = TargetConfig(
                    target_id=target_id,
                    target_type=target_type,
                    size_m2=size_m2,
                    speed_ms=speed_ms,
                    waypoints=waypoints,
                    maintain_agl=maintain_agl,
                    altitude_agl=altitude_agl
                )

                target = Target(target_config, self.sim.terrain)
                self.sim.add_target(target)

                # Calculate path info
                total_distance = sum(
                    waypoints[i].distance_to(waypoints[i+1])
                    for i in range(len(waypoints)-1)
                )
                estimated_time = total_distance / speed_ms

                return [TextContent(
                    type="text",
                    text=f"✅ Added {target_type.value} '{target_id}'\n"
                         f"🛩️ Size: {size_m2} m², Speed: {speed_ms} m/s\n"
                         f"📍 Waypoints: {len(waypoints)} points\n"
                         f"📏 Path distance: {total_distance:.0f}m\n"
                         f"⏱️ Estimated flight time: {estimated_time:.0f}s\n"
                         f"🔄 AGL mode: {'ON' if maintain_agl else 'OFF'}"
                         f"{f' ({altitude_agl}m)' if maintain_agl and altitude_agl else ''}\n"
                         f"🎯 Total targets: {len(self.sim.targets)}"
                )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error adding target: {str(e)}"
                )]

        @self.server.call_tool()
        async def control_camera(arguments: dict) -> List[TextContent]:
            """Control camera sensors (pan/tilt/zoom operations).

            Allows pointing cameras at specific locations, setting orientations,
            or adjusting field of view for zoom effects.
            """
            if not self.sim:
                return [TextContent(type="text", text="❌ Error: Simulation not configured.")]

            try:
                sensor_id = arguments["sensor_id"]
                action = arguments["action"]

                if sensor_id not in self.sim.sensors:
                    return [TextContent(
                        type="text",
                        text=f"❌ Error: Sensor '{sensor_id}' not found"
                    )]

                sensor = self.sim.sensors[sensor_id]
                if not isinstance(sensor, Camera):
                    return [TextContent(
                        type="text",
                        text=f"❌ Error: Sensor '{sensor_id}' is not a camera"
                    )]

                if action == "point_at":
                    target_pos_data = arguments["target_position"]
                    target_pos = Point3D(
                        target_pos_data["x"],
                        target_pos_data["y"],
                        target_pos_data["z"]
                    )
                    success = sensor.point_at(target_pos)

                    return [TextContent(
                        type="text",
                        text=f"{'✅' if success else '❌'} Camera '{sensor_id}' {'pointed at' if success else 'failed to point at'} "
                             f"({target_pos.x:.0f}, {target_pos.y:.0f}, {target_pos.z:.0f})\n"
                             f"📐 New orientation: Az={sensor.camera_config.azimuth_deg:.1f}°, "
                             f"El={sensor.camera_config.elevation_deg:.1f}°"
                    )]

                elif action == "set_orientation":
                    azimuth_deg = arguments["azimuth_deg"]
                    elevation_deg = arguments["elevation_deg"]
                    success = sensor.set_orientation(azimuth_deg, elevation_deg)

                    return [TextContent(
                        type="text",
                        text=f"{'✅' if success else '❌'} Camera '{sensor_id}' orientation {'set to' if success else 'failed:'} "
                             f"Az={azimuth_deg:.1f}°, El={elevation_deg:.1f}°"
                    )]

                elif action == "set_fov":
                    fov_horizontal_deg = arguments["fov_horizontal_deg"]
                    success = sensor.set_fov(fov_horizontal_deg)

                    zoom_desc = "zoomed in" if fov_horizontal_deg < 60 else "zoomed out" if fov_horizontal_deg > 60 else "normal"

                    return [TextContent(
                        type="text",
                        text=f"{'✅' if success else '❌'} Camera '{sensor_id}' FOV {'adjusted' if success else 'adjustment failed'}: "
                             f"{fov_horizontal_deg:.1f}° ({zoom_desc})"
                    )]

                else:
                    return [TextContent(
                        type="text",
                        text=f"❌ Error: Unknown camera action '{action}'"
                    )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error controlling camera: {str(e)}"
                )]

        @self.server.call_tool()
        async def inject_event(arguments: dict) -> List[TextContent]:
            """Inject events during simulation for dynamic scenarios.

            Schedule events like weather changes, sensor failures, or camera
            pointing commands to occur at specific times during simulation.
            """
            if not self.sim:
                return [TextContent(type="text", text="❌ Error: Simulation not configured.")]

            try:
                time_s = arguments["time_s"]
                event_type = arguments["event_type"]
                event_data = arguments["event_data"]

                if event_type == "weather_change":
                    event = create_weather_change_event(
                        time_s=time_s,
                        weather=event_data["weather"],
                        visibility_km=event_data.get("visibility_km", 10.0)
                    )
                elif event_type == "sensor_failure":
                    event = create_sensor_failure_event(
                        time_s=time_s,
                        sensor_id=event_data["sensor_id"],
                        failure_type=event_data.get("failure_type", "power")
                    )
                elif event_type == "sensor_repair":
                    event = create_sensor_repair_event(
                        time_s=time_s,
                        sensor_id=event_data["sensor_id"]
                    )
                elif event_type == "camera_point":
                    event = create_camera_point_event(
                        time_s=time_s,
                        sensor_id=event_data["sensor_id"],
                        target_x=event_data["target_position"]["x"],
                        target_y=event_data["target_position"]["y"],
                        target_z=event_data["target_position"]["z"]
                    )
                else:
                    return [TextContent(
                        type="text",
                        text=f"❌ Error: Unknown event type '{event_type}'"
                    )]

                event_id = self.sim.schedule_event(event)

                return [TextContent(
                    type="text",
                    text=f"✅ Event scheduled: {event.description}\n"
                         f"⏰ Time: {time_s}s\n"
                         f"🆔 Event ID: {event_id}\n"
                         f"📅 Pending events: {self.sim.event_queue.size()}"
                )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error scheduling event: {str(e)}"
                )]

        @self.server.call_tool()
        async def run_simulation(arguments: dict) -> List[TextContent]:
            """Execute the simulation for specified duration.

            Runs the time-stepped simulation, processing target movements,
            sensor detections, and scheduled events.
            """
            if not self.sim:
                return [TextContent(type="text", text="❌ Error: Simulation not configured.")]

            try:
                duration_s = arguments["duration_s"]
                real_time_factor = arguments.get("real_time_factor", 0.0)

                if len(self.sim.sensors) == 0:
                    return [TextContent(
                        type="text",
                        text="⚠️ Warning: No sensors configured. Add sensors before running simulation."
                    )]

                if len(self.sim.targets) == 0:
                    return [TextContent(
                        type="text",
                        text="⚠️ Warning: No targets configured. Add targets before running simulation."
                    )]

                # Run simulation
                start_text = (f"🚀 Starting simulation...\n"
                             f"⏱️ Duration: {duration_s}s\n"
                             f"📡 Sensors: {len(self.sim.sensors)}\n"
                             f"🛩️ Targets: {len(self.sim.targets)}\n"
                             f"📅 Scheduled events: {self.sim.event_queue.size()}")

                results = self.sim.run(duration_s=duration_s, real_time_factor=real_time_factor)
                summary = results['summary']

                completion_text = (f"✅ Simulation completed!\n\n"
                                 f"📊 **Results Summary:**\n"
                                 f"• Duration: {summary['duration_s']:.1f}s\n"
                                 f"• Total detections: {summary['total_detections']}\n"
                                 f"• Detection rate: {summary['detection_rate']:.1%}\n"
                                 f"• Targets detected: {summary['unique_targets_detected']}/{len(self.sim.targets)}\n"
                                 f"• Active sensors: {summary['unique_sensors_detecting']}/{len(self.sim.sensors)}\n"
                                 f"• Avg detection range: {summary['avg_detection_range_m']:.0f}m\n\n"
                                 f"🎯 Use query_results for detailed analysis")

                return [TextContent(
                    type="text",
                    text=start_text + "\n\n" + completion_text
                )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error running simulation: {str(e)}"
                )]

        @self.server.call_tool()
        async def query_results(arguments: dict) -> List[TextContent]:
            """Query and analyze simulation results.

            Provides detailed analysis of sensor performance, target detection,
            coverage analysis, and other simulation metrics.
            """
            if not self.sim:
                return [TextContent(type="text", text="❌ Error: Simulation not configured.")]

            try:
                query_type = arguments["query_type"]

                if query_type == "summary":
                    results = self.sim.get_results()
                    summary = results['summary']
                    performance = results['performance']

                    return [TextContent(
                        type="text",
                        text=f"📊 **Simulation Summary**\n\n"
                             f"**Overall Performance:**\n"
                             f"• Duration: {summary['duration_s']:.1f}s\n"
                             f"• Total detections: {summary['total_detections']}\n"
                             f"• Detection opportunities: {summary['total_detection_opportunities']}\n"
                             f"• Detection rate: {summary['detection_rate']:.1%}\n"
                             f"• Avg probability: {summary['avg_detection_probability']:.3f}\n"
                             f"• Avg range: {summary['avg_detection_range_m']:.0f}m\n\n"
                             f"**Coverage:**\n"
                             f"• Targets detected: {summary['unique_targets_detected']}/{len(self.sim.targets)}\n"
                             f"• Active sensors: {summary['unique_sensors_detecting']}/{len(self.sim.sensors)}\n\n"
                             f"**Performance:**\n"
                             f"• Simulation steps: {performance['total_steps']}\n"
                             f"• Speed factor: {performance['simulation_speed_factor']:.1f}x real-time"
                    )]

                elif query_type == "detections_by_sensor":
                    sensor_id = arguments.get("sensor_id")
                    if sensor_id:
                        # Specific sensor analysis
                        performance = self.sim.results_logger.get_sensor_performance(sensor_id)
                        if performance['total_attempts'] == 0:
                            return [TextContent(
                                type="text",
                                text=f"📡 No detection data for sensor '{sensor_id}'"
                            )]

                        return [TextContent(
                            type="text",
                            text=f"📡 **Sensor Performance: {sensor_id}**\n\n"
                                 f"• Total attempts: {performance['total_attempts']}\n"
                                 f"• Successful detections: {performance['total_detections']}\n"
                                 f"• Detection rate: {performance['detection_rate']:.1%}\n"
                                 f"• Avg probability: {performance['avg_probability']:.3f}\n"
                                 f"• Avg detection range: {performance['avg_range_m']:.0f}m\n"
                                 f"• Unique targets detected: {performance['targets_detected']}\n"
                                 f"• First detection: {performance['first_detection_time']:.1f}s\n"
                                 f"• Last detection: {performance['last_detection_time']:.1f}s"
                        )]
                    else:
                        # All sensors summary
                        detection_counts = self.sim.results_logger.detection_count_by_sensor
                        sensor_lines = []
                        for sid, count in detection_counts.items():
                            sensor = self.sim.sensors.get(sid)
                            sensor_type = sensor.config.sensor_type.value if sensor else "unknown"
                            sensor_lines.append(f"• {sid} ({sensor_type}): {count} detections")

                        return [TextContent(
                            type="text",
                            text=f"📡 **Detections by Sensor:**\n\n" + "\n".join(sensor_lines)
                        )]

                elif query_type == "detections_by_target":
                    target_id = arguments.get("target_id")
                    if target_id:
                        # Specific target analysis
                        detectability = self.sim.results_logger.get_target_detectability(target_id)
                        if detectability['total_attempts'] == 0:
                            return [TextContent(
                                type="text",
                                text=f"🛩️ No detection data for target '{target_id}'"
                            )]

                        return [TextContent(
                            type="text",
                            text=f"🛩️ **Target Detectability: {target_id}**\n\n"
                                 f"• Total attempts: {detectability['total_attempts']}\n"
                                 f"• Times detected: {detectability['total_detections']}\n"
                                 f"• Detection rate: {detectability['detection_rate']:.1%}\n"
                                 f"• Avg probability: {detectability['avg_probability']:.3f}\n"
                                 f"• Detecting sensors: {detectability['detecting_sensors']}\n"
                                 f"• First detected at: {detectability['first_detected_at']:.1f}s"
                        )]
                    else:
                        # All targets summary
                        detection_counts = self.sim.results_logger.detection_count_by_target
                        target_lines = []
                        for tid, count in detection_counts.items():
                            target = self.sim.targets.get(tid)
                            target_type = target.config.target_type.value if target else "unknown"
                            target_lines.append(f"• {tid} ({target_type}): {count} detections")

                        return [TextContent(
                            type="text",
                            text=f"🛩️ **Detections by Target:**\n\n" + "\n".join(target_lines)
                        )]

                elif query_type == "coverage_analysis":
                    coverage = self.sim.results_logger.get_coverage_analysis()

                    return [TextContent(
                        type="text",
                        text=f"🎯 **Coverage Analysis:**\n\n"
                             f"• Total sensors: {coverage['total_sensors']}\n"
                             f"• Total targets: {coverage['total_targets']}\n"
                             f"• Avg sensors per target: {coverage['avg_sensors_per_target']:.1f}\n"
                             f"• Targets with multiple coverage: {coverage['targets_with_multiple_sensors']}\n\n"
                             f"**Coverage Matrix:**\n" +
                             "\n".join([f"• {sensor}: {', '.join(targets) or 'No detections'}"
                                       for sensor, targets in coverage['coverage_matrix'].items()])
                    )]

                else:
                    return [TextContent(
                        type="text",
                        text=f"❌ Error: Unknown query type '{query_type}'"
                    )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error querying results: {str(e)}"
                )]

        @self.server.call_tool()
        async def reset_simulation(arguments: dict) -> List[TextContent]:
            """Reset simulation to initial state for new scenarios.

            Clears all results, resets targets to starting positions,
            and prepares for a new simulation run.
            """
            if not self.sim:
                return [TextContent(type="text", text="❌ Error: Simulation not configured.")]

            try:
                self.sim.reset()

                return [TextContent(
                    type="text",
                    text=f"🔄 Simulation reset successfully!\n"
                         f"📊 Results cleared\n"
                         f"🛩️ Targets returned to starting positions\n"
                         f"⏰ Time reset to 0.0s\n"
                         f"📅 Events cleared\n"
                         f"✅ Ready for new simulation run"
                )]

            except Exception as e:
                return [TextContent(
                    type="text",
                    text=f"❌ Error resetting simulation: {str(e)}"
                )]

        # Tool definitions for MCP introspection
        self.tools = [
            Tool(
                name="configure_simulation",
                description="Configure new simulation with area bounds and atmospheric conditions",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "area_bounds": {
                            "type": "object",
                            "description": "Simulation area boundaries in meters",
                            "properties": {
                                "x_min": {"type": "number", "description": "Minimum X coordinate"},
                                "x_max": {"type": "number", "description": "Maximum X coordinate"},
                                "y_min": {"type": "number", "description": "Minimum Y coordinate"},
                                "y_max": {"type": "number", "description": "Maximum Y coordinate"}
                            },
                            "required": ["x_min", "x_max", "y_min", "y_max"]
                        },
                        "time_step_s": {"type": "number", "description": "Simulation time step in seconds", "default": 1.0},
                        "base_elevation_m": {"type": "number", "description": "Base terrain elevation in meters", "default": 0.0},
                        "atmosphere": {
                            "type": "object",
                            "description": "Initial atmospheric conditions",
                            "properties": {
                                "time_of_day": {"type": "string", "enum": ["day", "night", "dawn", "dusk"], "default": "day"},
                                "weather": {"type": "string", "enum": ["clear", "fog", "rain", "snow"], "default": "clear"},
                                "visibility_km": {"type": "number", "description": "Visibility range in km", "default": 10.0},
                                "temperature_c": {"type": "number", "description": "Temperature in Celsius", "default": 15.0},
                                "humidity_percent": {"type": "number", "description": "Relative humidity %", "default": 50.0},
                                "wind_speed_ms": {"type": "number", "description": "Wind speed in m/s", "default": 5.0}
                            }
                        }
                    },
                    "required": ["area_bounds"]
                }
            ),
            Tool(
                name="add_sensor",
                description="Add a sensor (radar or camera) to the simulation",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "sensor_id": {"type": "string", "description": "Unique sensor identifier"},
                        "sensor_type": {"type": "string", "enum": ["radar", "eo_camera", "ir_camera"], "description": "Type of sensor"},
                        "position": {
                            "type": "object",
                            "description": "3D position in meters",
                            "properties": {
                                "x": {"type": "number"},
                                "y": {"type": "number"},
                                "z": {"type": "number"}
                            },
                            "required": ["x", "y", "z"]
                        },
                        "max_range_m": {"type": "number", "description": "Maximum detection range in meters"},
                        "min_detectable_size_m2": {"type": "number", "description": "Minimum detectable target size in m²"},
                        "azimuth_deg": {"type": "number", "description": "Camera azimuth angle (0=North)", "default": 0.0},
                        "elevation_deg": {"type": "number", "description": "Camera elevation angle", "default": 0.0},
                        "fov_horizontal_deg": {"type": "number", "description": "Camera horizontal FOV", "default": 60.0},
                        "fov_vertical_deg": {"type": "number", "description": "Camera vertical FOV", "default": 45.0},
                        "azimuth_coverage_deg": {"type": "number", "description": "Radar azimuth coverage", "default": 360.0},
                        "elevation_coverage_deg": {"type": "number", "description": "Radar elevation coverage", "default": 90.0}
                    },
                    "required": ["sensor_id", "sensor_type", "position", "max_range_m", "min_detectable_size_m2"]
                }
            ),
            Tool(
                name="add_target",
                description="Add a moving target (aircraft/drone) to the simulation",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "target_id": {"type": "string", "description": "Unique target identifier"},
                        "target_type": {"type": "string", "enum": ["small_quadcopter", "commercial_drone", "fixed_wing_uav", "small_aircraft", "helicopter"], "description": "Type of target"},
                        "waypoints": {
                            "type": "array",
                            "description": "Flight path waypoints",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "x": {"type": "number"},
                                    "y": {"type": "number"},
                                    "z": {"type": "number"}
                                },
                                "required": ["x", "y", "z"]
                            },
                            "minItems": 2
                        },
                        "size_m2": {"type": "number", "description": "Target effective size in m²"},
                        "speed_ms": {"type": "number", "description": "Target speed in m/s"},
                        "maintain_agl": {"type": "boolean", "description": "Maintain altitude above ground", "default": False},
                        "altitude_agl": {"type": "number", "description": "Altitude AGL if maintain_agl=true"}
                    },
                    "required": ["target_id", "target_type", "waypoints", "size_m2", "speed_ms"]
                }
            ),
            Tool(
                name="control_camera",
                description="Control camera sensors (pan/tilt/zoom operations)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "sensor_id": {"type": "string", "description": "Camera sensor ID"},
                        "action": {"type": "string", "enum": ["point_at", "set_orientation", "set_fov"], "description": "Control action"},
                        "target_position": {
                            "type": "object",
                            "description": "Position to point at (for point_at action)",
                            "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "z": {"type": "number"}}
                        },
                        "azimuth_deg": {"type": "number", "description": "Azimuth angle (for set_orientation)"},
                        "elevation_deg": {"type": "number", "description": "Elevation angle (for set_orientation)"},
                        "fov_horizontal_deg": {"type": "number", "description": "Horizontal FOV (for set_fov)"}
                    },
                    "required": ["sensor_id", "action"]
                }
            ),
            Tool(
                name="inject_event",
                description="Schedule dynamic events during simulation",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "time_s": {"type": "number", "description": "Time to execute event in simulation seconds"},
                        "event_type": {"type": "string", "enum": ["weather_change", "sensor_failure", "sensor_repair", "camera_point"], "description": "Type of event"},
                        "event_data": {"type": "object", "description": "Event-specific data"}
                    },
                    "required": ["time_s", "event_type", "event_data"]
                }
            ),
            Tool(
                name="run_simulation",
                description="Execute the simulation for specified duration",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "duration_s": {"type": "number", "description": "Simulation duration in seconds"},
                        "real_time_factor": {"type": "number", "description": "Real-time speed (0=fastest)", "default": 0.0}
                    },
                    "required": ["duration_s"]
                }
            ),
            Tool(
                name="query_results",
                description="Query and analyze simulation results",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query_type": {"type": "string", "enum": ["summary", "detections_by_sensor", "detections_by_target", "coverage_analysis"], "description": "Type of analysis"},
                        "sensor_id": {"type": "string", "description": "Specific sensor ID (for sensor queries)"},
                        "target_id": {"type": "string", "description": "Specific target ID (for target queries)"}
                    },
                    "required": ["query_type"]
                }
            ),
            Tool(
                name="reset_simulation",
                description="Reset simulation to initial state",
                inputSchema={"type": "object", "properties": {}}
            )
        ]

    async def run(self):
        """Run the MCP server."""
        async with self.server:
            await self.server.run()


def main():
    """Entry point for MCP server."""
    if not MCP_AVAILABLE:
        print("❌ MCP library not available. Install with: pip install mcp>=1.0.0")
        return 1

    print("🚀 Starting Air Defense Simulation MCP Server...")
    try:
        server = AirDefenseSimMCP()
        asyncio.run(server.run())
    except KeyboardInterrupt:
        print("🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Server error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())