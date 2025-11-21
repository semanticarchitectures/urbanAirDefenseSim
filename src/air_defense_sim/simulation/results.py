"""Results logging and analysis for simulation data.

This module manages detection results, statistics, and provides comprehensive
analysis capabilities for simulation output.
"""

from dataclasses import dataclass, asdict
from typing import List, Dict, Set, Optional, Tuple
import json
import csv
from pathlib import Path
from ..sensors.sensor_base import DetectionResult


@dataclass
class DetectionRecord:
    """Single detection record with complete metadata.

    Args:
        time_s: Simulation time of detection in seconds
        sensor_id: ID of detecting sensor
        target_id: ID of detected target
        detected: Whether target was positively detected
        probability: Detection probability (0.0 to 1.0)
        range_m: Range to target in meters
        azimuth_deg: Azimuth to target in degrees
        elevation_deg: Elevation to target in degrees
        sensor_type: Type of sensor (for analysis)
        target_type: Type of target (for analysis)
    """
    time_s: float
    sensor_id: str
    target_id: str
    detected: bool
    probability: float
    range_m: float
    azimuth_deg: float
    elevation_deg: float
    sensor_type: str = ""
    target_type: str = ""

    def to_dict(self) -> Dict:
        """Convert to dictionary for export."""
        return asdict(self)


@dataclass
class SimulationSummary:
    """High-level simulation results summary.

    Args:
        duration_s: Total simulation duration
        total_detections: Total positive detections
        total_detection_opportunities: Total detection attempts
        unique_targets_detected: Number of unique targets detected
        unique_sensors_detecting: Number of sensors with positive detections
        detection_rate: Overall detection rate (detections/opportunities)
        avg_detection_probability: Average detection probability
        avg_detection_range_m: Average detection range
    """
    duration_s: float
    total_detections: int
    total_detection_opportunities: int
    unique_targets_detected: int
    unique_sensors_detecting: int
    detection_rate: float
    avg_detection_probability: float
    avg_detection_range_m: float

    def to_dict(self) -> Dict:
        """Convert to dictionary for export."""
        return asdict(self)


class ResultsLogger:
    """Logs and manages simulation results with analysis capabilities.

    Provides comprehensive tracking of detection events, sensor performance,
    target detection statistics, and export capabilities.
    """

    def __init__(self):
        """Initialize results logger."""
        self.detections: List[DetectionRecord] = []
        self.detection_count_by_sensor: Dict[str, int] = {}
        self.detection_count_by_target: Dict[str, int] = {}
        self.detection_count_by_sensor_type: Dict[str, int] = {}
        self.detection_count_by_target_type: Dict[str, int] = {}

        # Performance tracking
        self.first_detection_time: Dict[str, float] = {}  # First detection of each target
        self.detection_ranges: List[float] = []
        self.detection_probabilities: List[float] = []

    def log_detection(self, time_s: float, result: DetectionResult,
                     sensor_type: str = "", target_type: str = ""):
        """Log a detection result.

        Args:
            time_s: Simulation time
            result: Detection result from sensor
            sensor_type: Type of sensor (for analysis)
            target_type: Type of target (for analysis)
        """
        record = DetectionRecord(
            time_s=time_s,
            sensor_id=result.sensor_id,
            target_id=result.target_id,
            detected=result.detected,
            probability=result.probability,
            range_m=result.range_m,
            azimuth_deg=result.azimuth_deg,
            elevation_deg=result.elevation_deg,
            sensor_type=sensor_type,
            target_type=target_type
        )

        self.detections.append(record)

        # Track detection probabilities and ranges for all attempts
        self.detection_probabilities.append(result.probability)
        if result.probability > 0:  # Only track ranges for potential detections
            self.detection_ranges.append(result.range_m)

        if result.detected:
            # Update detection counters
            sensor_id = result.sensor_id
            target_id = result.target_id

            self.detection_count_by_sensor[sensor_id] = \
                self.detection_count_by_sensor.get(sensor_id, 0) + 1
            self.detection_count_by_target[target_id] = \
                self.detection_count_by_target.get(target_id, 0) + 1

            if sensor_type:
                self.detection_count_by_sensor_type[sensor_type] = \
                    self.detection_count_by_sensor_type.get(sensor_type, 0) + 1

            if target_type:
                self.detection_count_by_target_type[target_type] = \
                    self.detection_count_by_target_type.get(target_type, 0) + 1

            # Track first detection time
            if target_id not in self.first_detection_time:
                self.first_detection_time[target_id] = time_s

    def get_summary(self) -> SimulationSummary:
        """Get comprehensive simulation summary.

        Returns:
            Summary statistics for the simulation
        """
        total_detections = len([d for d in self.detections if d.detected])
        total_opportunities = len(self.detections)

        detection_rate = total_detections / max(total_opportunities, 1)
        avg_probability = sum(self.detection_probabilities) / max(len(self.detection_probabilities), 1)
        avg_range = sum(self.detection_ranges) / max(len(self.detection_ranges), 1) if self.detection_ranges else 0

        duration = max([d.time_s for d in self.detections], default=0.0)

        unique_targets_detected = len(set(
            d.target_id for d in self.detections if d.detected
        ))

        unique_sensors_detecting = len(set(
            d.sensor_id for d in self.detections if d.detected
        ))

        return SimulationSummary(
            duration_s=duration,
            total_detections=total_detections,
            total_detection_opportunities=total_opportunities,
            unique_targets_detected=unique_targets_detected,
            unique_sensors_detecting=unique_sensors_detecting,
            detection_rate=detection_rate,
            avg_detection_probability=avg_probability,
            avg_detection_range_m=avg_range
        )

    def get_detections_for_target(self, target_id: str) -> List[DetectionRecord]:
        """Get all detection records for a specific target.

        Args:
            target_id: Target identifier

        Returns:
            List of detection records for the target
        """
        return [d for d in self.detections if d.target_id == target_id]

    def get_detections_for_sensor(self, sensor_id: str) -> List[DetectionRecord]:
        """Get all detection records from a specific sensor.

        Args:
            sensor_id: Sensor identifier

        Returns:
            List of detection records from the sensor
        """
        return [d for d in self.detections if d.sensor_id == sensor_id]

    def get_detections_in_time_range(self, start_time: float, end_time: float) -> List[DetectionRecord]:
        """Get detections within specified time range.

        Args:
            start_time: Start time in simulation seconds
            end_time: End time in simulation seconds

        Returns:
            List of detection records in time range
        """
        return [d for d in self.detections if start_time <= d.time_s <= end_time]

    def get_sensor_performance(self, sensor_id: str) -> Dict:
        """Get detailed performance metrics for a sensor.

        Args:
            sensor_id: Sensor identifier

        Returns:
            Dictionary with sensor performance metrics
        """
        sensor_detections = self.get_detections_for_sensor(sensor_id)

        if not sensor_detections:
            return {
                'sensor_id': sensor_id,
                'total_attempts': 0,
                'total_detections': 0,
                'detection_rate': 0.0,
                'avg_probability': 0.0,
                'avg_range_m': 0.0,
                'targets_detected': 0
            }

        total_detections = len([d for d in sensor_detections if d.detected])
        detection_rate = total_detections / len(sensor_detections)
        avg_probability = sum(d.probability for d in sensor_detections) / len(sensor_detections)

        detected_records = [d for d in sensor_detections if d.detected]
        avg_range = sum(d.range_m for d in detected_records) / max(len(detected_records), 1) if detected_records else 0

        unique_targets = len(set(d.target_id for d in detected_records))

        return {
            'sensor_id': sensor_id,
            'total_attempts': len(sensor_detections),
            'total_detections': total_detections,
            'detection_rate': detection_rate,
            'avg_probability': avg_probability,
            'avg_range_m': avg_range,
            'targets_detected': unique_targets,
            'first_detection_time': min(d.time_s for d in detected_records) if detected_records else None,
            'last_detection_time': max(d.time_s for d in detected_records) if detected_records else None
        }

    def get_target_detectability(self, target_id: str) -> Dict:
        """Get detectability metrics for a target.

        Args:
            target_id: Target identifier

        Returns:
            Dictionary with target detectability metrics
        """
        target_detections = self.get_detections_for_target(target_id)

        if not target_detections:
            return {
                'target_id': target_id,
                'total_attempts': 0,
                'total_detections': 0,
                'detection_rate': 0.0,
                'avg_probability': 0.0,
                'detecting_sensors': 0,
                'first_detected_at': None
            }

        total_detections = len([d for d in target_detections if d.detected])
        detection_rate = total_detections / len(target_detections)
        avg_probability = sum(d.probability for d in target_detections) / len(target_detections)

        detecting_sensors = len(set(d.sensor_id for d in target_detections if d.detected))

        return {
            'target_id': target_id,
            'total_attempts': len(target_detections),
            'total_detections': total_detections,
            'detection_rate': detection_rate,
            'avg_probability': avg_probability,
            'detecting_sensors': detecting_sensors,
            'first_detected_at': self.first_detection_time.get(target_id)
        }

    def get_coverage_analysis(self) -> Dict:
        """Analyze sensor coverage effectiveness.

        Returns:
            Coverage analysis metrics
        """
        all_sensors = set(d.sensor_id for d in self.detections)
        all_targets = set(d.target_id for d in self.detections)

        # Coverage matrix: which sensors detected which targets
        coverage_matrix = {}
        for sensor in all_sensors:
            sensor_targets = set(d.target_id for d in self.detections
                               if d.sensor_id == sensor and d.detected)
            coverage_matrix[sensor] = sensor_targets

        # Redundancy analysis: how many sensors detected each target
        target_sensor_counts = {}
        for target in all_targets:
            detecting_sensors = set(d.sensor_id for d in self.detections
                                  if d.target_id == target and d.detected)
            target_sensor_counts[target] = len(detecting_sensors)

        return {
            'total_sensors': len(all_sensors),
            'total_targets': len(all_targets),
            'coverage_matrix': {k: list(v) for k, v in coverage_matrix.items()},
            'target_redundancy': target_sensor_counts,
            'avg_sensors_per_target': sum(target_sensor_counts.values()) / max(len(all_targets), 1),
            'targets_with_multiple_sensors': len([c for c in target_sensor_counts.values() if c > 1])
        }

    def export_to_json(self, filepath: str, include_raw_data: bool = True):
        """Export results to JSON file.

        Args:
            filepath: Output file path
            include_raw_data: Whether to include raw detection records
        """
        data = {
            'summary': self.get_summary().to_dict(),
            'detection_counts': {
                'by_sensor': self.detection_count_by_sensor,
                'by_target': self.detection_count_by_target,
                'by_sensor_type': self.detection_count_by_sensor_type,
                'by_target_type': self.detection_count_by_target_type
            },
            'coverage_analysis': self.get_coverage_analysis()
        }

        if include_raw_data:
            data['detections'] = [d.to_dict() for d in self.detections]

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def export_to_csv(self, filepath: str):
        """Export detection records to CSV file.

        Args:
            filepath: Output CSV file path
        """
        if not self.detections:
            return

        fieldnames = list(self.detections[0].to_dict().keys())

        with open(filepath, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for detection in self.detections:
                writer.writerow(detection.to_dict())

    def clear(self):
        """Clear all logged results."""
        self.detections.clear()
        self.detection_count_by_sensor.clear()
        self.detection_count_by_target.clear()
        self.detection_count_by_sensor_type.clear()
        self.detection_count_by_target_type.clear()
        self.first_detection_time.clear()
        self.detection_ranges.clear()
        self.detection_probabilities.clear()

    def __str__(self) -> str:
        """String representation of results logger."""
        summary = self.get_summary()
        return (f"ResultsLogger({summary.total_detections} detections, "
               f"{summary.unique_targets_detected} targets detected, "
               f"{summary.detection_rate:.1%} rate)")

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"ResultsLogger(records={len(self.detections)}, "
               f"sensors={len(self.detection_count_by_sensor)}, "
               f"targets={len(self.detection_count_by_target)})")