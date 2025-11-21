#!/usr/bin/env python3
"""Launch the Air Defense Simulation Visualizer.

This script provides an easy way to launch the visualization app
for analyzing simulation results.

Usage:
    python examples/visualize_results.py [results_file]

If no results file is specified, it will automatically look for
the most recent results in the outputs/ directory.
"""

import sys
import argparse
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from air_defense_sim.visualization import SimulationVisualizer
except ImportError as e:
    print(f"Error importing visualization module: {e}")
    print("Make sure matplotlib is installed: pip install matplotlib")
    sys.exit(1)


def find_latest_results():
    """Find the most recent simulation results."""
    outputs_dir = Path(__file__).parent.parent / "outputs"

    if not outputs_dir.exists():
        return None, None

    # Look for JSON results files
    json_files = list(outputs_dir.glob("*results*.json"))
    if not json_files:
        json_files = list(outputs_dir.glob("*.json"))

    if not json_files:
        return None, None

    # Get the most recent
    latest_json = max(json_files, key=lambda p: p.stat().st_mtime)

    # Look for corresponding CSV file
    csv_name = latest_json.stem.replace("results", "detections") + ".csv"
    csv_file = latest_json.parent / csv_name

    if not csv_file.exists():
        csv_files = list(outputs_dir.glob("*detections*.csv"))
        if not csv_files:
            csv_files = list(outputs_dir.glob("*.csv"))

        if csv_files:
            csv_file = max(csv_files, key=lambda p: p.stat().st_mtime)
        else:
            csv_file = None

    return latest_json, csv_file


def main():
    """Main launcher function."""
    parser = argparse.ArgumentParser(
        description="Air Defense Simulation Results Visualizer",
        epilog="""
Examples:
    python examples/visualize_results.py
    python examples/visualize_results.py outputs/my_results.json
    python examples/visualize_results.py results.json --detections detections.csv
        """
    )

    parser.add_argument("results_file", nargs="?",
                       help="Path to simulation results JSON file (optional)")
    parser.add_argument("--detections",
                       help="Path to detections CSV file (optional)")
    parser.add_argument("--export",
                       help="Export frames to directory instead of interactive view")
    parser.add_argument("--list", action="store_true",
                       help="List available results files and exit")

    args = parser.parse_args()

    # List available files if requested
    if args.list:
        outputs_dir = Path(__file__).parent.parent / "outputs"
        if not outputs_dir.exists():
            print("No outputs directory found")
            return

        json_files = list(outputs_dir.glob("*.json"))
        csv_files = list(outputs_dir.glob("*.csv"))

        print("Available results files:")
        for json_file in sorted(json_files):
            print(f"  📊 {json_file.name}")

        print("\nAvailable detection files:")
        for csv_file in sorted(csv_files):
            print(f"  📈 {csv_file.name}")

        return

    # Determine results file
    if args.results_file:
        results_file = Path(args.results_file)
        if not results_file.exists():
            print(f"Error: Results file {results_file} not found")
            sys.exit(1)

        detections_file = args.detections
    else:
        # Auto-detect latest results
        results_file, detections_file = find_latest_results()

        if results_file is None:
            print("No simulation results found!")
            print("Run a simulation first:")
            print("  python examples/basic_scenario.py")
            print("\nOr specify a results file:")
            print("  python examples/visualize_results.py path/to/results.json")
            sys.exit(1)

        print(f"📊 Using results: {results_file.name}")
        if detections_file:
            print(f"📈 Using detections: {detections_file.name}")

    try:
        # Create and run visualizer
        print(f"\n🎬 Loading visualization...")
        visualizer = SimulationVisualizer(str(results_file), str(detections_file) if detections_file else None)

        if args.export:
            print(f"📹 Exporting animation frames to {args.export}")
            visualizer.export_frames(args.export)
        else:
            print("🎮 Starting interactive visualizer...")
            print("💡 Tip: Use the slider and controls to navigate through the simulation!")
            visualizer.run()

    except KeyboardInterrupt:
        print("\n👋 Visualization cancelled by user")
    except Exception as e:
        print(f"❌ Error running visualizer: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()