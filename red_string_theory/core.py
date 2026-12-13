"""
receives two peoples location historys and finds where they overlapped
"""


from dataclasses import dataclass
from datetime import datetime, timedelta
from math import radians, cos, sin, asin, sqrt, isfinite
from typing import Iterable, List, Optional, Tuple


# standard representation of someones location at a given time

@dataclass(frozen=True)
class Observation:
    """
    an observation represents someone being somewhere for a particular period.
    Frozen = Ture makes the observations immutable and hashable, allowing us to
    remove duplicate observations useing set().
    """
    start: datetime
    end: datetime
    lat: float
    lon: float

    def __post_init__(self):
        if self.start.utcoffset() is None or self.end.utcoffset is None:
            raise ValueError("Timezone required")

        if self.end < self.start:
            raise ValueError("End time must be after start time")

        if not (-90 <= self.lat <= 90):
            raise ValueError("Inavlid Latitude")

        if not (-180 <= self.lon <= 180):
            raise ValueError("Invalid Longitude")


def distance(a: Observation, b: Observation) -> float:
    """
    Calculate the great circle distance between two points
    on the earth (specified in decimal degrees)
    uses Haversine formula to calculate distance between two points on a sphere
    """

    earth_radius_m = 6371000  # meters
    delta_lat = radians(b.lat - a.lat)
    delta_lon = radians(b.lon - a.lon)

    lat_a = radians(a.lat)
    lat_b = radians(b.lat)

    h = (
        sin(delta_lat / 2) ** 2
        + cos(lat_a) * cos(lat_b) * sin(delta_lon / 2) ** 2
    )

    result = 2 * earth_radius_m * asin(sqrt(min(1, h)))

    return result if isfinite(result) else 0.0


def matches(
    left: Iterable[Observation],
    right: Iterable[Observation],
    *,
    radius_m: float = 50,
    gap_s: float = 0
    ):
    """Find all qualifying observation pairs between two people."""

    if not all(isfinite(x) and x >= 0 for x in (radius_m, gap_s)):
        raise ValueError("Invalid radius or time tolerance")

    tolerance = timedelta(seconds=gap_s)

    # Combine both histories and identify their owners.
    events = []

    for observation in set(left):
        events.append((observation, 0))

    for observation in set(right):
        events.append((observation, 1))

    # Sort chronologically.
    events.sort(
        key=lambda event: (
            event[0].start,
            event[1],
            event[0].end,
            event[0].lat,
            event[0].lon
        )
    )

    # Active observations for each person.
    active = [[], []]

    for observation, person in events:

        # Remove observations that are too old to match.
        for i in range(2):
            active[i] = [
                previous
                for previous in active[i]
                if observation.start - previous.end <= tolerance
            ]

        # Compare against the other person's active observations.
        other_person = 1 - person

        for other in active[other_person]:

            distance_m = distance(observation, other)

            if distance_m > radius_m:
                continue

            overlap_start = observation.start
            overlap_end = min(observation.end, other.end)

            delta_s = (
                overlap_end - overlap_start
            ).total_seconds()

            # Consistently report Person A's location.
            location = observation if person == 0 else other

            yield {
                "start": overlap_start.isoformat(),
                "end": max(overlap_start, overlap_end).isoformat(),
                "distance_m": round(distance_m, 2),
                "overlap_s": max(0, delta_s),
                "gap_s": max(0, -delta_s),
                "location": [location.lat, location.lon]
            }

        active[person].append(observation)