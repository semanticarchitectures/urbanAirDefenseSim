# Urban Air Defense Simulation

A Python-based simulation system for detecting low-flying aircraft and drones over a 100 km² defended area. The system models sensor networks (radars and cameras) with realistic detection capabilities, terrain occlusion, and atmospheric effects.

## Phase 1 Status - Core Infrastructure

Currently implementing the foundational components:
- ✅ Project structure and configuration
- 🔄 Core geometry primitives (Point3D, Vector3D, ViewFrustum)
- ⏳ Terrain and atmosphere modeling
- ⏳ Sensor models (Camera, Radar)
- ⏳ Target movement system
- ⏳ Simulation controller

## Quick Start (Phase 1)

```bash
# Setup environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Install in development mode
pip install -e ".[dev]"

# Run tests (when implemented)
pytest

# Run basic scenario (when implemented)
python examples/basic_scenario.py
```

## Architecture Overview

The simulation follows a modular architecture:

- **Core**: Geometric primitives and coordinate systems
- **Terrain**: Elevation and line-of-sight calculations
- **Sensors**: Camera and radar detection models
- **Targets**: Moving aircraft/drone entities
- **Simulation**: Time-stepped execution engine
- **MCP**: Model Context Protocol server for LLM control (Phase 2+)

## Development Phases

- **Phase 1** (Weeks 1-2): Core infrastructure
- **Phase 2** (Weeks 3-4): MCP server and LLM agent
- **Phase 3** (Weeks 5-6): Enhanced terrain and visualization
- **Phase 4** (Weeks 7-8): Polish and documentation

## Requirements

- Python 3.11+
- NumPy 1.24+
- SciPy 1.11+
- Shapely 2.0+