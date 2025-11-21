#!/usr/bin/env python3
"""Debug script to understand why detections aren't showing in visualization."""

import json
import pandas as pd
import sys
import os

# Add src to path
sys.path.insert(0, 'src')

from air_defense_sim.visualization.simulator_viewer import SimulationVisualizer

def debug_detection_data():
    """Debug the detection data loading and processing."""

    print("🔍 DEBUG: Detection Visualization Issue")
    print("="*50)

    # Load files
    results_file = "outputs/basic_scenario_results.json"
    detections_file = "outputs/basic_scenario_detections.csv"

    print(f"📁 Loading results: {results_file}")
    print(f"📁 Loading detections: {detections_file}")

    # Load detection data
    detections_df = pd.read_csv(detections_file)
    print(f"\n📊 Detection CSV Shape: {detections_df.shape}")
    print(f"📊 Time range: {detections_df['time_s'].min():.1f}s to {detections_df['time_s'].max():.1f}s")
    print(f"📊 Detected=True count: {(detections_df['detected'] == True).sum()}")
    print(f"📊 Unique sensors: {detections_df['sensor_id'].unique()}")
    print(f"📊 Unique targets: {detections_df['target_id'].unique()}")

    # Load results JSON
    with open(results_file, 'r') as f:
        results = json.load(f)

    print(f"\n🏗️ Results JSON structure:")
    print(f"   - Has 'sensors': {'sensors' in results}")
    print(f"   - Has 'targets': {'targets' in results}")

    if 'sensors' in results:
        print(f"   - Sensor count: {len(results['sensors'])}")
        print(f"   - Sensor IDs: {list(results['sensors'].keys())}")

    if 'targets' in results:
        print(f"   - Target count: {len(results['targets'])}")
        print(f"   - Target IDs: {list(results['targets'].keys())}")

    # Test the visualizer data loading
    print(f"\n🎨 Testing SimulationVisualizer data loading...")
    try:
        viz = SimulationVisualizer(results_file, detections_file)

        print(f"   - Detection events loaded: {len(viz.detection_events)}")
        print(f"   - Sensor info loaded: {len(viz.sensor_info)}")
        print(f"   - Target positions loaded: {len(viz.target_positions)}")
        print(f"   - Max time: {viz.max_time}")

        # Check detections at time 0
        current_time = 0.0
        current_detections = [
            event for event in viz.detection_events
            if abs(event['time_s'] - current_time) < 1.0 and event['detected']
        ]

        print(f"\n🎯 Detections at time {current_time}s:")
        print(f"   - Current detections count: {len(current_detections)}")

        for i, detection in enumerate(current_detections[:3]):  # Show first 3
            sensor_id = detection['sensor_id']
            target_id = detection['target_id']

            print(f"   - Detection {i+1}: {sensor_id} -> {target_id}")

            # Check if we have sensor info
            sensor_info = viz.sensor_info.get(sensor_id)
            print(f"     - Sensor info exists: {sensor_info is not None}")
            if sensor_info:
                print(f"     - Sensor position: {sensor_info['position']}")

            # Check if we have target position
            has_target_pos = target_id in viz.target_positions
            print(f"     - Target positions exist: {has_target_pos}")

            if has_target_pos:
                target_pos = viz._interpolate_position(
                    viz.target_positions[target_id]['positions'],
                    current_time
                )
                print(f"     - Target position at t={current_time}: {target_pos}")

        # Check if there are issues with the detection rendering
        print(f"\n🔧 Potential Issues:")
        if len(current_detections) == 0:
            print("   ⚠️  No detections found for time 0.0s")

        missing_sensor_info = sum(1 for d in current_detections
                                if viz.sensor_info.get(d['sensor_id']) is None)
        if missing_sensor_info > 0:
            print(f"   ⚠️  {missing_sensor_info} detections missing sensor info")

        missing_target_pos = sum(1 for d in current_detections
                               if d['target_id'] not in viz.target_positions)
        if missing_target_pos > 0:
            print(f"   ⚠️  {missing_target_pos} detections missing target positions")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_detection_data()