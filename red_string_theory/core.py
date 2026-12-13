from dataclasses import dataclass
from datetime import datetime, timedelta
from math import radians, sin, cos, asin, sqrt, isfinite
from typing import Iterable


@dataclass(frozen=True)
class Observation:
    """A person's location during a given time interval."""

    start: datetime
    end: datetime
    lat: float
    lon: float

    def __post_init__(self):

        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("Timezone required")

        if self.end < self.start:
            raise ValueError("End time cannot precede start time")

        if not (-90 <= self.lat <= 90):
            raise ValueError("Invalid latitude")

        if not (-180 <= self.lon <= 180):
            raise ValueError("Invalid longitude")


@dataclass(frozen=True)
class Location:
    """A geographic location without a time component."""

    lat: float
    lon: float


# Default home location and boundary.
VANCOUVER = Location(49.2827, -123.1207)
VANCOUVER_RADIUS_M = 30_000


def distance(
    a: Observation | Location,
    b: Observation | Location
) -> float:
    """Calculate distance between two coordinates using the Haversine formula."""

    earth_radius_m = 6_371_000

    delta_lat = radians(b.lat - a.lat)
    delta_lon = radians(b.lon - a.lon)

    lat_a = radians(a.lat)
    lat_b = radians(b.lat)

    h = (
        sin(delta_lat / 2) ** 2
        + cos(lat_a) * cos(lat_b)
        * sin(delta_lon / 2) ** 2
    )

    return 2 * earth_radius_m * asin(sqrt(min(1, h)))


def is_travel(observation: Observation) -> bool:
    """Determine whether an observation is outside Vancouver."""

    return distance(observation, VANCOUVER) > VANCOUVER_RADIUS_M


def _pairs(
    left: Iterable[Observation],
    right: Iterable[Observation],
    *,
    radius_m: float = 50,
    gap_s: float = 0
):
    """Yield pairs of observations meeting time and distance requirements."""

    if not all(isfinite(x) and x >= 0 for x in (radius_m, gap_s)):
        raise ValueError("Invalid radius or time tolerance")

    tolerance = timedelta(seconds=gap_s)

    # Combine both histories, remove duplicates and identify their owners.
    events = []

    for observation in set(left):
        events.append((observation, 0))

    for observation in set(right):
        events.append((observation, 1))

    # Sort observations chronologically.
    events.sort(
        key=lambda event: (
            event[0].start,
            event[1],
            event[0].end,
            event[0].lat,
            event[0].lon
        )
    )

    # Store currently active observations for each person.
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

            meters = distance(observation, other)

            if meters <= radius_m:
                yield other, observation, meters, person

        # Add the current observation to its owner's active list.
        active[person].append(observation)


def matches(
    left: Iterable[Observation],
    right: Iterable[Observation],
    *,
    radius_m: float = 50,
    gap_s: float = 0
):
    """Yield individual matches without merging or scoring."""

    for other, observation, meters, person in _pairs(
        left,
        right,
        radius_m=radius_m,
        gap_s=gap_s
    ):

        # Calculate the shared time interval.
        overlap_start = max(observation.start, other.start)
        overlap_end = min(observation.end, other.end)

        delta_s = (overlap_end - overlap_start).total_seconds()

        # Consistently use the first person's coordinates.
        location = observation if person == 0 else other

        yield {
            "start": overlap_start.isoformat(),
            "end": max(overlap_start, overlap_end).isoformat(),
            "distance_m": round(meters, 2),
            "overlap_s": max(0, delta_s),
            "gap_s": max(0, -delta_s),
            "location": [location.lat, location.lon]
        }