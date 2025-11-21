"""Event system for simulation control.

This module implements an event-driven system for scheduling and handling
simulation events like weather changes, sensor failures, and dynamic scenario
modifications during simulation execution.
"""

from dataclasses import dataclass
from typing import Any, List, Dict, Optional
from enum import Enum
import heapq
from ..core.types import EventType


@dataclass
class Event:
    """Simulation event with scheduled execution time.

    Args:
        time_s: Scheduled execution time in simulation seconds
        event_type: Type of event to execute
        data: Event-specific data payload
        description: Human-readable description of event
        priority: Event priority (lower numbers = higher priority)
    """
    time_s: float
    event_type: EventType
    data: Any
    description: str = ""
    priority: int = 0

    def __post_init__(self):
        """Validate event parameters."""
        if self.time_s < 0:
            raise ValueError("Event time must be non-negative")
        if not self.description:
            self.description = f"{self.event_type.value} at {self.time_s:.1f}s"

    def __lt__(self, other):
        """Comparison for priority queue ordering.

        Events are ordered by time, then by priority.
        """
        if self.time_s != other.time_s:
            return self.time_s < other.time_s
        return self.priority < other.priority

    def __repr__(self):
        """String representation of event."""
        return (f"Event(time={self.time_s:.1f}s, type={self.event_type.value}, "
               f"desc='{self.description}')")


class EventQueue:
    """Priority queue for simulation events.

    Manages scheduled events in chronological order with support for
    event scheduling, retrieval, and cancellation.
    """

    def __init__(self):
        """Initialize empty event queue."""
        self._queue: List[Event] = []
        self._event_counter = 0
        self._cancelled_events: set = set()

    def schedule(self, event: Event) -> int:
        """Add event to queue.

        Args:
            event: Event to schedule

        Returns:
            Event ID for cancellation
        """
        event_id = self._event_counter
        self._event_counter += 1

        # Store event ID in the event for cancellation tracking
        event._event_id = event_id

        heapq.heappush(self._queue, event)
        return event_id

    def schedule_event(self,
                      time_s: float,
                      event_type: EventType,
                      data: Any,
                      description: str = "",
                      priority: int = 0) -> int:
        """Convenience method to schedule event.

        Args:
            time_s: Scheduled execution time
            event_type: Type of event
            data: Event data
            description: Event description
            priority: Event priority

        Returns:
            Event ID for cancellation
        """
        event = Event(
            time_s=time_s,
            event_type=event_type,
            data=data,
            description=description,
            priority=priority
        )
        return self.schedule(event)

    def get_events_at_time(self, time_s: float) -> List[Event]:
        """Get all events scheduled for execution at or before given time.

        Args:
            time_s: Current simulation time

        Returns:
            List of events to execute now
        """
        events = []
        while self._queue and self._queue[0].time_s <= time_s:
            event = heapq.heappop(self._queue)

            # Check if event was cancelled
            if hasattr(event, '_event_id') and event._event_id in self._cancelled_events:
                self._cancelled_events.remove(event._event_id)
                continue

            events.append(event)

        return events

    def cancel_event(self, event_id: int) -> bool:
        """Cancel scheduled event.

        Args:
            event_id: ID of event to cancel

        Returns:
            True if event was found and cancelled
        """
        if event_id < self._event_counter:
            self._cancelled_events.add(event_id)
            return True
        return False

    def peek_next_event(self) -> Optional[Event]:
        """Peek at next event without removing it.

        Returns:
            Next event or None if queue is empty
        """
        while self._queue:
            event = self._queue[0]
            if hasattr(event, '_event_id') and event._event_id in self._cancelled_events:
                # Remove cancelled event
                heapq.heappop(self._queue)
                self._cancelled_events.remove(event._event_id)
                continue
            return event
        return None

    def get_next_event_time(self) -> Optional[float]:
        """Get time of next scheduled event.

        Returns:
            Time of next event or None if queue is empty
        """
        next_event = self.peek_next_event()
        return next_event.time_s if next_event else None

    def get_pending_events(self) -> List[Event]:
        """Get list of all pending events (for debugging/monitoring).

        Returns:
            List of all pending events in chronological order
        """
        # Filter out cancelled events
        pending = []
        for event in sorted(self._queue):
            if not (hasattr(event, '_event_id') and event._event_id in self._cancelled_events):
                pending.append(event)
        return pending

    def clear(self):
        """Clear all events from queue."""
        self._queue.clear()
        self._cancelled_events.clear()

    def size(self) -> int:
        """Get number of pending events.

        Returns:
            Number of events in queue (excluding cancelled)
        """
        cancelled_count = len([e for e in self._queue
                              if hasattr(e, '_event_id') and e._event_id in self._cancelled_events])
        return len(self._queue) - cancelled_count

    def is_empty(self) -> bool:
        """Check if queue is empty.

        Returns:
            True if no pending events
        """
        return self.size() == 0

    def __str__(self) -> str:
        """String representation of event queue."""
        return f"EventQueue({self.size()} pending events)"

    def __repr__(self) -> str:
        """Detailed string representation."""
        return f"EventQueue(size={self.size()}, next_time={self.get_next_event_time()})"


# Predefined event factory functions for common scenarios

def create_weather_change_event(time_s: float, weather: str, visibility_km: float) -> Event:
    """Create weather change event.

    Args:
        time_s: Time to execute
        weather: New weather condition
        visibility_km: New visibility

    Returns:
        Weather change event
    """
    return Event(
        time_s=time_s,
        event_type=EventType.WEATHER_CHANGE,
        data={
            'weather': weather,
            'visibility_km': visibility_km
        },
        description=f"Weather change to {weather} (vis={visibility_km}km)"
    )


def create_sensor_failure_event(time_s: float, sensor_id: str, failure_type: str = "power") -> Event:
    """Create sensor failure event.

    Args:
        time_s: Time to execute
        sensor_id: ID of sensor to fail
        failure_type: Type of failure

    Returns:
        Sensor failure event
    """
    return Event(
        time_s=time_s,
        event_type=EventType.SENSOR_FAILURE,
        data={
            'sensor_id': sensor_id,
            'failure_type': failure_type
        },
        description=f"Sensor {sensor_id} failure ({failure_type})"
    )


def create_sensor_repair_event(time_s: float, sensor_id: str) -> Event:
    """Create sensor repair event.

    Args:
        time_s: Time to execute
        sensor_id: ID of sensor to repair

    Returns:
        Sensor repair event
    """
    return Event(
        time_s=time_s,
        event_type=EventType.SENSOR_REPAIR,
        data={
            'sensor_id': sensor_id
        },
        description=f"Sensor {sensor_id} repair"
    )


def create_camera_point_event(time_s: float, sensor_id: str, target_x: float, target_y: float, target_z: float) -> Event:
    """Create camera pointing event.

    Args:
        time_s: Time to execute
        sensor_id: ID of camera to control
        target_x: Target X coordinate
        target_y: Target Y coordinate
        target_z: Target Z coordinate

    Returns:
        Camera pointing event
    """
    return Event(
        time_s=time_s,
        event_type=EventType.CAMERA_POINT,
        data={
            'sensor_id': sensor_id,
            'target_position': {
                'x': target_x,
                'y': target_y,
                'z': target_z
            }
        },
        description=f"Point camera {sensor_id} to ({target_x:.1f}, {target_y:.1f}, {target_z:.1f})"
    )


def create_target_spawn_event(time_s: float, target_config: Dict) -> Event:
    """Create target spawn event.

    Args:
        time_s: Time to execute
        target_config: Target configuration dictionary

    Returns:
        Target spawn event
    """
    target_id = target_config.get('target_id', 'unknown')
    return Event(
        time_s=time_s,
        event_type=EventType.TARGET_SPAWN,
        data=target_config,
        description=f"Spawn target {target_id}"
    )