import math
from typing import Any, Dict, List, Optional

# audience query tags -> sheet column names
AUDIENCE_TAG_TO_COLUMN = {
    "couple": "audience_couple",
    "family": "audience_family",
    "gen_z": "audience_gen_z",
    "solo": "audience_solo",
    "luxury": "audience_luxury",
    "budget": "audience_budget",
}

_MAX_RADIUS_M = 2500
_MAX_RESULTS = 8
_EARTH_RADIUS_M = 6_371_000


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points, in meters."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(
        dlambda / 2
    ) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1 - a)))
    return _EARTH_RADIUS_M * c


def get_walk_time(distance_meters: float) -> str:
    if distance_meters >= 1500:
        return "Short taxi ride"
    minutes = max(1, round(distance_meters / 80))
    return f"{minutes} min walk"


def _truthy_audience(value: Any) -> bool:
    if value is None:
        return False
    s = str(value).strip().upper()
    return s in ("TRUE", "1", "YES")


def _norm_city(name: str) -> str:
    return " ".join((name or "").strip().split()).lower()


def _place_coords(place: Dict[str, Any]) -> Optional[tuple]:
    try:
        lat_s = place.get("latitude")
        lon_s = place.get("longitude")
        if lat_s is None or lon_s is None:
            return None
        lat = float(str(lat_s).strip())
        lon = float(str(lon_s).strip())
        return (lat, lon)
    except (TypeError, ValueError):
        return None


def get_inventory_recommendations(
    hotel_lat: float,
    hotel_lng: float,
    audience_tags: List[str],
    city: str,
    all_places: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    city_norm = _norm_city(city)
    if not city_norm:
        return []

    tag_list = [t.strip().lower() for t in (audience_tags or []) if t and str(t).strip()]
    audience_columns = [
        AUDIENCE_TAG_TO_COLUMN[t]
        for t in tag_list
        if t in AUDIENCE_TAG_TO_COLUMN
    ]
    apply_audience = bool(tag_list) and bool(audience_columns)

    scored: List[Dict[str, Any]] = []
    for place in all_places:
        pcity = _norm_city(str(place.get("city", "")))
        if pcity != city_norm:
            continue

        coords = _place_coords(place)
        if coords is None:
            continue
        plat, plng = coords

        dist = haversine_distance(hotel_lat, hotel_lng, plat, plng)
        if dist > _MAX_RADIUS_M:
            continue

        if apply_audience:
            if not any(
                _truthy_audience(place.get(col)) for col in audience_columns
            ):
                continue

        row = dict(place)
        row["distance_meters"] = round(dist)
        row["walk_time"] = get_walk_time(dist)
        scored.append(row)

    scored.sort(key=lambda p: p["distance_meters"])
    return scored[:_MAX_RESULTS]
