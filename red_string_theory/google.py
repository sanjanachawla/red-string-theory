"""
this file is responsible for converting google's location history
into standardized observations that can be used by the rest of the system
"""


from datetime import datetime, timedelta, timezone

from .core import Observation


def timestamp(value: str) -> datetime:
    """
    convert a google timestamp into a UTC datetime object. Google timestamps are in milliseconds since the epoch.
    """

    t = datetime.fromisoformat(
        value.replace("Z", "+00:00"))

    if t.utcoffset is None:
        raise ValueError("Timezone required")

    return t.astimezone(timezone.utc)


def coordinates(value) -> tuple[float, float]:
    """Convert Google coordinates into decimal degrees."""

    if isinstance(value, dict):

        if "latLng" in value:
            return coordinates(value["latLng"])

        lat = value["latitudeE7"] / 1e7
        lon = value["longitudeE7"] / 1e7

        return lat, lon

    value = value.removeprefix("geo:")
    value = value.replace("°", "")

    lat, lon = value.split(",")

    return float(lat), float(lon)


def parse_google(data) -> list[Observation]:
    """Convert Google Timeline JSON into observations."""

    if isinstance(data, dict):

        for key in ("semanticSegments", "locations", "timelineObjects"):

            if key in data:
                data = data[key]
                break

    if not isinstance(data, list):
        raise ValueError("Unsupported Timeline format")

    observations = set()

    for i, row in enumerate(data):

        try:
            if not isinstance(row, dict):
                raise ValueError()

            # Modern Google Timeline visits.
            if "visit" in row:

                place = row["visit"]["topCandidate"]

                location = (
                    place.get("placeLocation")
                    or place.get("placeLatLng")
                )

                lat, lon = coordinates(location)

                observations.add(
                    Observation(
                        start=timestamp(row["startTime"]),
                        end=timestamp(row["endTime"]),
                        lat=lat,
                        lon=lon
                    )
                )

            # Legacy Google Timeline visits.
            elif "placeVisit" in row:

                visit = row["placeVisit"]
                duration = visit["duration"]

                lat, lon = coordinates(visit["location"])

                observations.add(
                    Observation(
                        start=timestamp(duration["startTimestamp"]),
                        end=timestamp(duration["endTimestamp"]),
                        lat=lat,
                        lon=lon
                    )
                )

            # Individual GPS measurements.
            elif "latitudeE7" in row:

                if "timestamp" in row:
                    t = timestamp(row["timestamp"])

                else:
                    t = datetime.fromtimestamp(
                        int(row["timestampMs"]) / 1000,
                        timezone.utc
                    )

                lat, lon = coordinates(row)

                observations.add(
                    Observation(t, t, lat, lon)
                )

            # GPS measurements along a route.
            for point in row.get("timelinePath", []):

                if "time" in point:
                    t = timestamp(point["time"])

                else:
                    offset = float(
                        point["durationMinutesOffsetFromStartTime"]
                    )

                    t = timestamp(row["startTime"]) + timedelta(
                        minutes=offset
                    )

                lat, lon = coordinates(point["point"])

                observations.add(
                    Observation(t, t, lat, lon)
                )

        except (
            KeyError,
            ValueError,
            TypeError,
            AttributeError,
            OverflowError,
            OSError
        ):
            raise ValueError(
                f"Invalid Timeline record at index {i}"
            ) from None

    if not observations:
        raise ValueError("No supported location records")

    return sorted(
        observations,
        key=lambda observation: observation.start
    )