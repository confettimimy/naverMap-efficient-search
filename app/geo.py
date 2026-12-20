import math
from typing import Tuple


def distance_m(a: Tuple[float, float], b: Tuple[float, float]) -> int:
    """두 좌표 (위도, 경도) 사이의 직선거리(m, haversine)."""
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2)
    return round(2 * 6_371_000 * math.asin(math.sqrt(h)))
