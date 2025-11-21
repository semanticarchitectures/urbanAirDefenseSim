#!/usr/bin/env python3
"""Air Defense Simulation Visualizer.

An interactive application for visualizing simulation results with:
- Real-time simulation playback
- Interactive map view with sensors and targets
- Detection timeline and analytics
- Export capabilities for presentations

Usage:
    python -m air_defense_sim.visualization.simulator_viewer [results.json]
"""

import json
import csv
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Slider, Button, CheckButtons
from pathlib import Path
import argparse
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

class SimulationVisualizer:
    """Interactive visualization for air defense simulation results."""

    def __init__(self, results_path: str, detections_path: Optional[str] = None):
        """Initialize visualizer with simulation data."""
        self.results_path = Path(results_path)
        self.detections_path = Path(detections_path) if detections_path else None

        # Load simulation data
        self.results_data = self._load_results()
        self.detection_data = self._load_detections()

        # Visualization state
        self.current_time = 0.0
        self.max_time = self.results_data.get('summary', {}).get('duration_s', 100.0)
        self.playing = False
        self.playback_speed = 1.0
        self.show_trails = True
        self.show_detection_ranges = True

        # Initialize plot elements
        self.fig = None
        self.ax_map = None
        self.ax_timeline = None
        self.ax_stats = None

        # Animation and UI elements
        self.animation = None
        self.slider_time = None
        self.button_play = None
        self.checkbox_options = None

        # Data caches for performance
        self.target_positions = {}
        self.detection_events = []
        self.sensor_info = {}

        self._prepare_data()

    def _load_results(self) -> Dict[str, Any]:
        """Load simulation results from JSON file."""
        try:
            with open(self.results_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading results from {self.results_path}: {e}")
            return {}

    def _load_detections(self) -> List[Dict[str, Any]]:
        """Load detection events from CSV file."""
        if not self.detections_path or not self.detections_path.exists():
            # Try to find detections file automatically
            results_dir = self.results_path.parent
            csv_files = list(results_dir.glob("*detections*.csv"))
            if csv_files:
                self.detections_path = csv_files[0]
                print(f"Found detections file: {self.detections_path}")
            else:
                return []

        try:
            detections = []
            with open(self.detections_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    detections.append({
                        'time_s': float(row['time_s']),
                        'sensor_id': row['sensor_id'],
                        'target_id': row['target_id'],
                        'detected': row['detected'].lower() == 'true',
                        'probability': float(row['probability']),
                        'range_m': float(row['range_m']),
                        'azimuth_deg': float(row['azimuth_deg']),
                        'sensor_type': row['sensor_type'],
                        'target_type': row['target_type']
                    })
            return detections
        except Exception as e:
            print(f"Error loading detections from {self.detections_path}: {e}")
            return []

    def _prepare_data(self):
        """Prepare and cache data for efficient visualization."""
        # Extract sensor information
        sensors = self.results_data.get('sensors', {})
        for sensor_id, sensor_data in sensors.items():
            pos = sensor_data.get('position', {})
            self.sensor_info[sensor_id] = {
                'type': sensor_data.get('type', 'unknown'),
                'position': (pos.get('x', 0), pos.get('y', 0), pos.get('z', 0)),
                'max_range_m': sensor_data.get('max_range_m', 1000),
                'azimuth_deg': sensor_data.get('azimuth_deg', 0),
                'fov_deg': sensor_data.get('fov_horizontal_deg', 360)
            }

        # Extract target movement data
        targets = self.results_data.get('targets', {})
        for target_id, target_data in targets.items():
            waypoints = target_data.get('waypoints', [])
            speed_ms = target_data.get('speed_ms', 10)

            # Calculate positions over time
            positions = self._calculate_target_path(waypoints, speed_ms)
            self.target_positions[target_id] = {
                'type': target_data.get('type', 'unknown'),
                'positions': positions,
                'size_m2': target_data.get('size_m2', 1.0)
            }

        # Prepare detection events for quick lookup
        self.detection_events = sorted(self.detection_data, key=lambda x: x['time_s'])

    def _calculate_target_path(self, waypoints: List[Dict], speed_ms: float) -> List[Tuple[float, float, float, float]]:
        """Calculate target positions over time given waypoints and speed."""
        positions = []  # (time, x, y, z)
        current_time = 0.0

        for i in range(len(waypoints) - 1):
            start = waypoints[i]
            end = waypoints[i + 1]

            # Calculate distance and time for this segment
            dx = end['x'] - start['x']
            dy = end['y'] - start['y']
            dz = end['z'] - start['z']
            distance = np.sqrt(dx**2 + dy**2 + dz**2)
            segment_time = distance / speed_ms

            # Generate positions along this segment
            for t in np.arange(0, segment_time, 1.0):  # 1-second intervals
                progress = t / segment_time
                x = start['x'] + dx * progress
                y = start['y'] + dy * progress
                z = start['z'] + dz * progress
                positions.append((current_time + t, x, y, z))

            current_time += segment_time

        # Add final position
        if waypoints:
            final = waypoints[-1]
            positions.append((current_time, final['x'], final['y'], final['z']))

        return positions

    def create_visualization(self):
        """Create the main visualization interface."""
        # Create figure with subplots
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.suptitle('Air Defense Simulation Visualizer', fontsize=16, fontweight='bold')

        # Map view (main plot)
        self.ax_map = plt.subplot2grid((3, 3), (0, 0), colspan=2, rowspan=2)
        self.ax_map.set_title('Simulation Map View')
        self.ax_map.set_xlabel('X Position (m)')
        self.ax_map.set_ylabel('Y Position (m)')
        self.ax_map.grid(True, alpha=0.3)
        self.ax_map.set_aspect('equal')

        # Timeline plot
        self.ax_timeline = plt.subplot2grid((3, 3), (2, 0), colspan=2)
        self.ax_timeline.set_title('Detection Timeline')
        self.ax_timeline.set_xlabel('Time (s)')
        self.ax_timeline.set_ylabel('Detections')

        # Statistics panel
        self.ax_stats = plt.subplot2grid((3, 3), (0, 2), rowspan=3)
        self.ax_stats.set_title('Simulation Statistics')
        self.ax_stats.axis('off')

        # Set up map bounds
        area_bounds = self.results_data.get('simulation_config', {}).get('area_bounds')
        if area_bounds:
            x_min, x_max = area_bounds['x_min'], area_bounds['x_max']
            y_min, y_max = area_bounds['y_min'], area_bounds['y_max']
        else:
            x_min, x_max, y_min, y_max = 0, 10000, 0, 10000

        self.ax_map.set_xlim(x_min - 500, x_max + 500)
        self.ax_map.set_ylim(y_min - 500, y_max + 500)

        # Draw static elements
        self._draw_sensors()
        self._setup_timeline()
        self._setup_controls()

        plt.tight_layout()

    def _draw_sensors(self):
        """Draw sensor positions and coverage areas."""
        for sensor_id, info in self.sensor_info.items():
            x, y, z = info['position']
            sensor_type = info['type']
            max_range = info['max_range_m']

            # Choose color and marker based on sensor type
            if 'radar' in sensor_type.lower():
                color = 'red'
                marker = 's'  # Square
                label = f"{sensor_id} (Radar)"
            elif 'camera' in sensor_type.lower():
                color = 'blue'
                marker = '^'  # Triangle
                label = f"{sensor_id} (Camera)"
            else:
                color = 'gray'
                marker = 'o'
                label = f"{sensor_id}"

            # Draw sensor position
            self.ax_map.scatter(x, y, c=color, marker=marker, s=100,
                              label=label, zorder=10, edgecolors='black', linewidth=1)

            # Draw detection range
            if self.show_detection_ranges:
                if 'radar' in sensor_type.lower():
                    # Full circle for radar
                    circle = patches.Circle((x, y), max_range, fill=False,
                                          color=color, alpha=0.3, linestyle='--')
                    self.ax_map.add_patch(circle)
                else:
                    # Sector for cameras
                    fov = info.get('fov_deg', 60)
                    azimuth = info.get('azimuth_deg', 0)

                    # Create wedge for camera FOV
                    theta1 = azimuth - fov/2
                    theta2 = azimuth + fov/2
                    wedge = patches.Wedge((x, y), max_range, theta1, theta2,
                                        fill=False, color=color, alpha=0.3, linestyle='--')
                    self.ax_map.add_patch(wedge)

        # Add legend
        self.ax_map.legend(loc='upper right', bbox_to_anchor=(1, 1))

    def _setup_timeline(self):
        """Set up the timeline plot."""
        if not self.detection_events:
            return

        # Group detections by time
        time_bins = np.arange(0, self.max_time + 1, 1.0)
        detection_counts = np.zeros(len(time_bins))

        for event in self.detection_events:
            if event['detected']:
                time_idx = int(event['time_s'])
                if 0 <= time_idx < len(detection_counts):
                    detection_counts[time_idx] += 1

        # Plot detection timeline
        self.ax_timeline.bar(time_bins, detection_counts, alpha=0.7, color='green')
        self.ax_timeline.set_xlim(0, self.max_time)
        self.ax_timeline.axvline(x=self.current_time, color='red', linestyle='-', linewidth=2)

    def _setup_controls(self):
        """Set up interactive controls."""
        # Time slider
        ax_slider = plt.axes([0.15, 0.02, 0.5, 0.02])
        self.slider_time = Slider(ax_slider, 'Time', 0, self.max_time,
                                 valinit=0, valfmt='%.1fs')
        self.slider_time.on_changed(self._on_time_change)

        # Play/Pause button
        ax_button = plt.axes([0.7, 0.02, 0.08, 0.04])
        self.button_play = Button(ax_button, 'Play')
        self.button_play.on_clicked(self._on_play_pause)

        # Options checkboxes
        ax_check = plt.axes([0.82, 0.02, 0.15, 0.15])
        options = ['Show Trails', 'Show Ranges', 'Show Detections']
        self.checkbox_options = CheckButtons(ax_check, options,
                                           [self.show_trails, self.show_detection_ranges, True])
        self.checkbox_options.on_clicked(self._on_option_change)

    def _on_time_change(self, val):
        """Handle time slider change."""
        self.current_time = val
        self._update_visualization()

    def _on_play_pause(self, event):
        """Handle play/pause button click."""
        if self.playing:
            self._pause_animation()
        else:
            self._start_animation()

    def _on_option_change(self, label):
        """Handle options checkbox change."""
        if label == 'Show Trails':
            self.show_trails = not self.show_trails
        elif label == 'Show Ranges':
            self.show_detection_ranges = not self.show_detection_ranges
            # Redraw sensors with/without ranges
            self.ax_map.clear()
            self._draw_sensors()
        elif label == 'Show Detections':
            # Toggle detection visualization
            pass

        self._update_visualization()

    def _start_animation(self):
        """Start the animation playback."""
        self.playing = True
        self.button_play.label.set_text('Pause')

        def animate(frame):
            if self.playing:
                self.current_time = min(self.current_time + self.playback_speed * 0.1, self.max_time)
                self.slider_time.set_val(self.current_time)

                if self.current_time >= self.max_time:
                    self._pause_animation()
            return []

        self.animation = FuncAnimation(self.fig, animate, interval=100, blit=False, repeat=True)
        plt.draw()

    def _pause_animation(self):
        """Pause the animation playback."""
        self.playing = False
        self.button_play.label.set_text('Play')
        if self.animation:
            self.animation.event_source.stop()

    def _update_visualization(self):
        """Update the visualization for the current time."""
        # Clear dynamic elements
        for artist in self.ax_map.collections[len(self.sensor_info):]:
            artist.remove()

        # Update target positions
        target_artists = []
        for target_id, target_data in self.target_positions.items():
            positions = target_data['positions']
            target_type = target_data['type']
            size = target_data['size_m2']

            # Find current position
            current_pos = self._interpolate_position(positions, self.current_time)
            if current_pos is None:
                continue

            x, y, z = current_pos

            # Choose color based on target type
            if 'drone' in target_type.lower():
                color = 'orange'
            elif 'aircraft' in target_type.lower():
                color = 'purple'
            elif 'helicopter' in target_type.lower():
                color = 'brown'
            else:
                color = 'black'

            # Draw current position
            marker_size = max(50, size * 20)  # Scale marker with target size
            artist = self.ax_map.scatter(x, y, c=color, s=marker_size,
                                       marker='D', zorder=5,
                                       label=f"{target_id}", alpha=0.8)
            target_artists.append(artist)

            # Draw trail if enabled
            if self.show_trails:
                trail_positions = [pos[1:4] for pos in positions if pos[0] <= self.current_time]
                if len(trail_positions) > 1:
                    trail_x = [pos[0] for pos in trail_positions]
                    trail_y = [pos[1] for pos in trail_positions]
                    self.ax_map.plot(trail_x, trail_y, color=color, alpha=0.5,
                                   linewidth=2, linestyle='-')

        # Update detection events
        self._draw_current_detections()

        # Update timeline indicator
        for line in self.ax_timeline.lines:
            if line.get_color() == 'red':
                line.set_xdata([self.current_time, self.current_time])

        # Update statistics
        self._update_statistics()

        plt.draw()

    def _interpolate_position(self, positions: List[Tuple], time: float) -> Optional[Tuple[float, float, float]]:
        """Interpolate target position at given time."""
        if not positions:
            return None

        # Find surrounding time points
        for i in range(len(positions) - 1):
            t1, x1, y1, z1 = positions[i]
            t2, x2, y2, z2 = positions[i + 1]

            if t1 <= time <= t2:
                # Linear interpolation
                if t2 == t1:
                    return (x1, y1, z1)

                alpha = (time - t1) / (t2 - t1)
                x = x1 + alpha * (x2 - x1)
                y = y1 + alpha * (y2 - y1)
                z = z1 + alpha * (z2 - z1)
                return (x, y, z)

        # Outside time range
        if time < positions[0][0]:
            return positions[0][1:4]
        elif time > positions[-1][0]:
            return positions[-1][1:4]

        return None

    def _draw_current_detections(self):
        """Draw detection events happening at current time."""
        current_detections = [
            event for event in self.detection_events
            if abs(event['time_s'] - self.current_time) < 1.0 and event['detected']
        ]

        for detection in current_detections:
            sensor_id = detection['sensor_id']
            target_id = detection['target_id']

            # Get sensor and target positions
            sensor_info = self.sensor_info.get(sensor_id)
            target_pos = None

            if target_id in self.target_positions:
                target_pos = self._interpolate_position(
                    self.target_positions[target_id]['positions'],
                    self.current_time
                )

            if sensor_info and target_pos:
                sensor_pos = sensor_info['position']

                # Draw detection line
                self.ax_map.plot([sensor_pos[0], target_pos[0]],
                               [sensor_pos[1], target_pos[1]],
                               'g-', alpha=0.6, linewidth=2, zorder=3)

                # Add detection marker
                self.ax_map.scatter(target_pos[0], target_pos[1],
                                  c='lime', s=200, marker='*',
                                  alpha=0.8, zorder=8)

    def _update_statistics(self):
        """Update the statistics panel."""
        self.ax_stats.clear()
        self.ax_stats.set_title('Live Statistics')
        self.ax_stats.axis('off')

        # Calculate current statistics
        detections_so_far = len([
            event for event in self.detection_events
            if event['time_s'] <= self.current_time and event['detected']
        ])

        total_opportunities = len([
            event for event in self.detection_events
            if event['time_s'] <= self.current_time
        ])

        detection_rate = (detections_so_far / max(total_opportunities, 1)) * 100

        # Active targets
        active_targets = []
        for target_id, target_data in self.target_positions.items():
            pos = self._interpolate_position(target_data['positions'], self.current_time)
            if pos:
                active_targets.append(target_id)

        # Format statistics text
        stats_text = [
            f"Current Time: {self.current_time:.1f}s",
            f"Progress: {(self.current_time/self.max_time)*100:.1f}%",
            "",
            f"Total Detections: {detections_so_far}",
            f"Detection Rate: {detection_rate:.1f}%",
            f"Active Targets: {len(active_targets)}",
            "",
            "Sensors:",
        ]

        for sensor_id, info in self.sensor_info.items():
            sensor_detections = len([
                event for event in self.detection_events
                if event['sensor_id'] == sensor_id and event['time_s'] <= self.current_time and event['detected']
            ])
            stats_text.append(f"  {sensor_id}: {sensor_detections}")

        # Display statistics
        y_pos = 0.95
        for line in stats_text:
            self.ax_stats.text(0.05, y_pos, line, transform=self.ax_stats.transAxes,
                             fontsize=10, verticalalignment='top')
            y_pos -= 0.08

    def run(self):
        """Start the interactive visualization."""
        self.create_visualization()
        print("\n🎬 Air Defense Simulation Visualizer")
        print("Controls:")
        print("  • Use slider to scrub through time")
        print("  • Click Play/Pause to control playback")
        print("  • Use checkboxes to toggle display options")
        print("  • Close window to exit")

        plt.show()

    def export_frames(self, output_dir: str, frame_interval: float = 1.0):
        """Export animation frames as images."""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)

        print(f"Exporting frames to {output_path}")

        frame_count = 0
        for t in np.arange(0, self.max_time + frame_interval, frame_interval):
            self.current_time = t
            self._update_visualization()

            frame_path = output_path / f"frame_{frame_count:04d}.png"
            plt.savefig(frame_path, dpi=300, bbox_inches='tight')

            frame_count += 1
            if frame_count % 10 == 0:
                print(f"  Exported {frame_count} frames...")

        print(f"Export complete: {frame_count} frames")


def main():
    """Main entry point for the visualization application."""
    parser = argparse.ArgumentParser(description="Air Defense Simulation Visualizer")
    parser.add_argument("results_file",
                       help="Path to simulation results JSON file")
    parser.add_argument("--detections",
                       help="Path to detections CSV file (optional)")
    parser.add_argument("--export",
                       help="Export frames to directory instead of interactive view")
    parser.add_argument("--frame-interval", type=float, default=1.0,
                       help="Time interval between exported frames (seconds)")

    args = parser.parse_args()

    if not Path(args.results_file).exists():
        print(f"Error: Results file {args.results_file} not found")
        sys.exit(1)

    try:
        visualizer = SimulationVisualizer(args.results_file, args.detections)

        if args.export:
            visualizer.export_frames(args.export, args.frame_interval)
        else:
            visualizer.run()

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()