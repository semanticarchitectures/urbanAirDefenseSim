"""Air Defense Simulation Visualization Module.

This module provides interactive visualization tools for analyzing
simulation results including:
- Real-time playback of simulation scenarios
- Interactive map views with sensors and targets
- Detection timeline analysis
- Performance statistics dashboard
- Export capabilities for presentations

Usage:
    from air_defense_sim.visualization import SimulationVisualizer

    visualizer = SimulationVisualizer('results.json', 'detections.csv')
    visualizer.run()
"""

from .simulator_viewer import SimulationVisualizer

__all__ = ['SimulationVisualizer']