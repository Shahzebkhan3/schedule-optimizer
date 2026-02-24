"""
Distance calculation module for the Minseo Festival-Week Visit Planner.

Implements the Haversine formula for computing straight-line distance
between two geographic coordinates (latitude/longitude).
"""

import math

# Earth's mean radius in kilometers
EARTH_RADIUS_KM = 6371.0


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth.

    Uses the Haversine formula to compute the straight-line distance
    between two latitude/longitude coordinate pairs.

    Args:
        lat1: Latitude of point 1 (in degrees).
        lon1: Longitude of point 1 (in degrees).
        lat2: Latitude of point 2 (in degrees).
        lon2: Longitude of point 2 (in degrees).

    Returns:
        Distance in kilometers.

    Example:
        >>> haversine(37.4979, 127.0276, 37.5800, 126.9844)
        9.72  # approximately (Gangnam to Jongno)
    """
    # Convert degrees to radians
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    # Haversine formula
    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad)
        * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return EARTH_RADIUS_KM * c
