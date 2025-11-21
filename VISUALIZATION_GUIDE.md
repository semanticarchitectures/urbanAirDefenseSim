# Air Defense Simulation Visualization Guide

The Air Defense Simulation now includes a powerful visualization app for interactive analysis of simulation results.

## 🎨 Features

### Interactive Visualization
- **Real-time Playback**: Scrub through simulation time with interactive controls
- **Map View**: 2D overhead view of the simulation area with all elements
- **Target Tracking**: Watch targets move along their flight paths with optional trails
- **Detection Events**: See sensor-to-target detection lines in real-time
- **Sensor Coverage**: Visual representation of radar circles and camera FOVs

### Analysis Tools
- **Timeline Plot**: Bar chart showing detection events over time
- **Live Statistics**: Real-time metrics including detection rates and target status
- **Performance Metrics**: Simulation speed and execution statistics
- **Multi-Sensor View**: Color-coded sensors (red=radar, blue=camera)

### Export Capabilities
- **Animation Frames**: Export high-resolution frames for video creation
- **Static Images**: Save specific moments for presentations
- **Multiple Formats**: PNG output with customizable DPI

## 🚀 Quick Start

### 1. Run Latest Simulation Results
```bash
# Auto-detect and visualize the most recent simulation
python examples/visualize_results.py
```

### 2. Specify Files
```bash
# Use specific result files
python examples/visualize_results.py outputs/my_results.json --detections outputs/my_detections.csv
```

### 3. Export Animation
```bash
# Create frames for video editing
python examples/visualize_results.py --export animation_frames/
```

### 4. List Available Results
```bash
# See what simulation results are available
python examples/visualize_results.py --list
```

## 🎮 Interactive Controls

### Time Navigation
- **Slider**: Drag to scrub through simulation time
- **Play/Pause**: Start/stop automatic playback
- **Speed**: Adjustable playback speed (default 1x)

### Display Options
- **☑ Show Trails**: Toggle target movement trails
- **☑ Show Ranges**: Toggle sensor coverage areas
- **☑ Show Detections**: Toggle detection event visualization

### Map Interaction
- **Zoom**: Mouse wheel to zoom in/out
- **Pan**: Click and drag to move around
- **Reset View**: Double-click to reset zoom

## 📊 Understanding the Display

### Map Elements

| Element | Color | Symbol | Description |
|---------|-------|---------|-------------|
| Radar | Red | ■ (Square) | Radar sensors with circular coverage |
| EO Camera | Blue | ▲ (Triangle) | Electro-optical cameras with FOV wedge |
| IR Camera | Blue | ▲ (Triangle) | Infrared cameras with FOV wedge |
| Commercial Drone | Orange | ♦ (Diamond) | Civilian drone targets |
| Military UAV | Purple | ♦ (Diamond) | Fixed-wing UAV targets |
| Aircraft | Purple | ♦ (Diamond) | Manned aircraft targets |
| Helicopter | Brown | ♦ (Diamond) | Rotorcraft targets |

### Detection Events
- **Green Lines**: Active sensor-to-target detection
- **Green Stars**: Target being detected at current time
- **Trails**: Historical target movement paths (orange/purple/brown)

### Statistics Panel
- **Current Time**: Simulation time position
- **Progress**: Percentage completion
- **Total Detections**: Cumulative successful detections
- **Detection Rate**: Percentage of detection opportunities
- **Active Targets**: Targets currently in flight
- **Sensor Performance**: Per-sensor detection counts

## 🛠 Advanced Usage

### Command Line Interface
```bash
# Direct CLI tool (after pip install)
air-defense-sim-viewer results.json

# With additional options
air-defense-sim-viewer results.json --detections detections.csv --export frames/
```

### Programmatic Usage
```python
from air_defense_sim.visualization import SimulationVisualizer

# Create visualizer
visualizer = SimulationVisualizer('results.json', 'detections.csv')

# Interactive mode
visualizer.run()

# Export frames
visualizer.export_frames('output_directory', frame_interval=1.0)
```

### Integration with MCP Server
The visualization can be integrated with the MCP server for automated analysis:

```python
# In an MCP tool or agent
results = mcp_run_simulation(config)
visualizer = SimulationVisualizer(results['json_path'], results['csv_path'])
visualizer.export_frames('mission_analysis/')
```

## 📈 Example Workflows

### 1. Mission Analysis
1. Run simulation: `python examples/basic_scenario.py`
2. Visualize: `python examples/visualize_results.py`
3. Analyze detection patterns and sensor coverage
4. Export key frames for briefings

### 2. Performance Comparison
1. Run multiple scenarios with different sensor configurations
2. Use visualization to compare coverage patterns
3. Export timeline plots for quantitative analysis

### 3. Training Material Creation
1. Run representative scenarios
2. Export full animation sequence
3. Create training videos with frame sequences

## 🔧 Technical Details

### File Requirements
- **Results JSON**: Complete simulation results from SimulationController
- **Detections CSV**: Detection events log (auto-detected if in same directory)

### Performance
- **Large Simulations**: Handles 1000+ detection events smoothly
- **Memory Usage**: Optimized for multi-hour simulation playback
- **Export Speed**: ~10 frames per second for high-resolution output

### Dependencies
- matplotlib >= 3.7
- numpy >= 1.24
- All existing simulation dependencies

## 🎯 Tips and Best Practices

### Visualization
- Use trails to understand target movement patterns
- Toggle ranges to see sensor overlap and gaps
- Watch detection timeline to identify coverage periods

### Analysis
- Look for detection clusters to identify optimal sensor positions
- Use playback speed to focus on critical moments
- Export specific timeframes for detailed analysis

### Presentation
- Export at high DPI (300) for print quality
- Use consistent time intervals for smooth animations
- Include statistics panel for comprehensive briefings

## 🚀 Integration with Simulation Workflow

The visualization seamlessly integrates with the existing simulation pipeline:

1. **Phase 1**: Run core simulation → Generate results
2. **Phase 2**: Control via MCP server → Automated scenarios
3. **Phase 2.5**: Visualize results → Interactive analysis
4. **Phase 3**: Advanced modeling → Enhanced visualizations

This creates a complete simulation-analysis-presentation workflow for air defense scenarios.

## 📞 Support

For issues or feature requests related to visualization:
1. Check that matplotlib is properly installed
2. Verify result file formats match expected JSON/CSV structure
3. Use `--list` option to check available files
4. Test with provided example scenarios first

The visualization app is designed to work seamlessly with all simulation modes and provides immediate visual feedback for complex air defense scenarios.