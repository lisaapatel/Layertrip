import googlemaps
from googlemaps.exceptions import ApiError

import config


def get_coordinates(hotel_name: str, city: str, country: str) -> dict:
    query = f"{hotel_name}, {city}, {country}"
    key = config.GOOGLE_GEOCODING_API_KEY
    if not key or not str(key).strip():
        raise ValueError(
            "GOOGLE_GEOCODING_API_KEY is missing or empty in .env."
        )

    client = googlemaps.Client(key=str(key).strip())
    try:
        results = client.geocode(query)
    except ApiError as e:
        msg = e.message or str(e.status)
        raise RuntimeError(
            f"Google Geocoding API error ({e.status}): {msg}"
        ) from e

    if not results:
        raise ValueError(f"Could not geocode: {query}")

    loc = results[0]["geometry"]["location"]
    return {
        "latitude": float(loc["lat"]),
        "longitude": float(loc["lng"]),
        "formatted_address": results[0]["formatted_address"],
    }


def geocode_address(address: str) -> dict:
    """Geocode a single free-form address string."""
    q = (address or "").strip()
    if not q:
        raise ValueError("Address is empty.")
    key = config.GOOGLE_GEOCODING_API_KEY
    if not key or not str(key).strip():
        raise ValueError(
            "GOOGLE_GEOCODING_API_KEY is missing or empty in .env."
        )

    client = googlemaps.Client(key=str(key).strip())
    try:
        results = client.geocode(q)
    except ApiError as e:
        msg = e.message or str(e.status)
        raise RuntimeError(
            f"Google Geocoding API error ({e.status}): {msg}"
        ) from e

    if not results:
        raise ValueError(f"Could not geocode: {q}")

    loc = results[0]["geometry"]["location"]
    return {
        "latitude": float(loc["lat"]),
        "longitude": float(loc["lng"]),
        "formatted_address": results[0]["formatted_address"],
    }
