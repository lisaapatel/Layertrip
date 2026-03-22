from typing import Dict, List, Tuple

import httpx

import config
from recommender import get_walk_time, haversine_distance

_SEARCH_NEARBY_URL = "https://places.googleapis.com/v1/places:searchNearby"

_TYPE_TO_CATEGORY = {
    "restaurant": "eat",
    "cafe": "cafe",
    "tourist_attraction": "do",
}

_SEARCH_TYPES: Tuple[str, ...] = ("restaurant", "cafe", "tourist_attraction")
_SEARCH_TYPES_FOOD_ONLY: Tuple[str, ...] = ("restaurant", "cafe")
_RADIUS_M = 2000
_MAX_RESULTS = 10
_MIN_RATING = 4.0

# Required field mask for Places API (New)
_FIELD_MASK = (
    "places.id,places.displayName,places.shortFormattedAddress,"
    "places.formattedAddress,places.location,places.rating,places.types"
)


def _place_name(p: dict) -> str:
    dn = p.get("displayName")
    if isinstance(dn, dict):
        return (dn.get("text") or "").strip()
    return ""


def _vicinity_like(p: dict) -> str:
    return (
        p.get("shortFormattedAddress")
        or p.get("formattedAddress")
        or ""
    ).strip()


def _search_nearby(
    api_key: str,
    lat: float,
    lng: float,
    radius_m: int,
    included_type: str,
) -> List[dict]:
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": _FIELD_MASK,
    }
    body = {
        "includedTypes": [included_type],
        "maxResultCount": 20,
        "rankPreference": "DISTANCE",
        "locationRestriction": {
            "circle": {
                "center": {"latitude": lat, "longitude": lng},
                "radius": float(radius_m),
            }
        },
    }
    with httpx.Client(timeout=30.0) as client:
        r = client.post(_SEARCH_NEARBY_URL, json=body, headers=headers)

    if r.status_code != 200:
        try:
            err = r.json()
            msg = err.get("error", {}).get("message", r.text)
        except Exception:
            msg = r.text
        raise RuntimeError(
            f"Places API (New) searchNearby HTTP {r.status_code}: {msg}"
        )

    data = r.json()
    return data.get("places") or []


def get_places_fallback(
    hotel_lat: float,
    hotel_lng: float,
    city: str,
    food_only: bool = False,
) -> List[dict]:
    key = config.GOOGLE_PLACES_API_KEY
    if not key or not str(key).strip():
        raise ValueError("GOOGLE_PLACES_API_KEY is missing or empty in .env.")

    api_key = str(key).strip()
    by_id: Dict[str, Tuple[dict, str]] = {}

    search_types = _SEARCH_TYPES_FOOD_ONLY if food_only else _SEARCH_TYPES
    for google_type in search_types:
        places = _search_nearby(api_key, hotel_lat, hotel_lng, _RADIUS_M, google_type)
        for p in places:
            pid = p.get("id")
            if not pid:
                continue
            rating = p.get("rating")
            if rating is None or float(rating) < _MIN_RATING:
                continue
            loc = p.get("location") or {}
            if loc.get("latitude") is None or loc.get("longitude") is None:
                continue

            if pid not in by_id:
                by_id[pid] = (p, google_type)
            else:
                _, old_type = by_id[pid]
                if search_types.index(google_type) < search_types.index(old_type):
                    by_id[pid] = (p, google_type)

    out: List[dict] = []
    for _pid, (p, google_type) in by_id.items():
        loc = p["location"]
        plat = float(loc["latitude"])
        plng = float(loc["longitude"])
        dist = haversine_distance(hotel_lat, hotel_lng, plat, plng)
        out.append(
            {
                "place_name": _place_name(p),
                "address": _vicinity_like(p),
                "city": city,
                "country": "",
                "latitude": plat,
                "longitude": plng,
                "category": _TYPE_TO_CATEGORY[google_type],
                "specialty": "",
                "source": "google",
                "personal_note": "",
                "distance_meters": round(dist),
                "walk_time": get_walk_time(dist),
            }
        )

    out.sort(key=lambda row: row["distance_meters"])
    return out[:_MAX_RESULTS]
