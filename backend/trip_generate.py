from typing import Any, Dict, List

from geocoding import geocode_address, get_coordinates
from itinerary_parser import parse_itinerary
from models import DayEnriched, DayInput, Place, TripEnriched, TripInput
from places import get_places_fallback
from recommender import get_inventory_recommendations
from sheets import get_all_places


def _parsed_row_to_day_input(row: Dict[str, Any]) -> DayInput:
    return DayInput(
        day_number=int(row["day_number"]),
        location=str(row.get("location") or ""),
        hotel_name=str(row.get("hotel_name") or ""),
        hotel_address=row.get("hotel_address"),
    )


def _inventory_dict_to_place(d: Dict[str, Any]) -> Place:
    dm = d.get("distance_meters")
    if dm is not None and not isinstance(dm, int):
        try:
            dm = int(round(float(dm)))
        except (TypeError, ValueError):
            dm = None
    return Place(
        place_name=str(d.get("place_name") or ""),
        address=str(d.get("address") or ""),
        city=str(d.get("city") or ""),
        category=str(d.get("category") or ""),
        specialty=d.get("specialty"),
        source="inventory",
        personal_note=d.get("personal_note"),
        distance_meters=dm,
        walk_time=d.get("walk_time"),
    )


def _google_dict_to_place(d: Dict[str, Any]) -> Place:
    dm = d.get("distance_meters")
    if dm is not None and not isinstance(dm, int):
        try:
            dm = int(round(float(dm)))
        except (TypeError, ValueError):
            dm = None
    return Place(
        place_name=str(d.get("place_name") or ""),
        address=str(d.get("address") or ""),
        city=str(d.get("city") or ""),
        category=str(d.get("category") or ""),
        specialty=d.get("specialty") or None,
        source="google",
        personal_note=d.get("personal_note"),
        distance_meters=dm,
        walk_time=d.get("walk_time"),
    )


def _merge_with_fallback(
    inventory_places: List[Place],
    hotel_lat: float,
    hotel_lng: float,
    city: str,
) -> List[Place]:
    combined = list(inventory_places)
    if len(combined) >= 4:
        return combined

    try:
        fallback_raw = get_places_fallback(hotel_lat, hotel_lng, city)
    except Exception:
        fallback_raw = []

    seen = {p.place_name.strip().lower() for p in combined if p.place_name.strip()}
    for gd in fallback_raw:
        if len(combined) >= 6:
            break
        p = _google_dict_to_place(gd)
        key = p.place_name.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        combined.append(p)

    return combined


def generate_trip(trip: TripInput) -> TripEnriched:
    days_in: List[DayInput] = []
    if trip.days:
        days_in = list(trip.days)

    itin = (trip.itinerary_text or "").strip()
    if itin and not days_in:
        parsed = parse_itinerary(itin)
        days_in = [_parsed_row_to_day_input(p) for p in parsed]

    if not days_in:
        raise ValueError(
            "Provide non-empty itinerary_text or a non-empty days array."
        )

    try:
        all_places = get_all_places()
    except Exception:
        all_places = []

    enriched: List[DayEnriched] = []
    tags = [t.strip().lower() for t in (trip.audience_tags or []) if str(t).strip()]

    for day in days_in:
        try:
            addr = day.hotel_address
            if addr and str(addr).strip():
                coords = geocode_address(str(addr).strip())
            else:
                hn = (day.hotel_name or "").strip() or "Hotel"
                loc = (day.location or "").strip()
                coords = get_coordinates(hn, loc, "")
            lat = coords["latitude"]
            lng = coords["longitude"]
        except Exception as e:
            enriched.append(
                DayEnriched(
                    day_number=day.day_number,
                    location=day.location,
                    hotel_name=day.hotel_name,
                    hotel_address=day.hotel_address,
                    recommendations=[],
                    error=str(e),
                )
            )
            continue

        try:
            inv_raw = get_inventory_recommendations(
                lat, lng, tags, day.location, all_places
            )
        except Exception:
            inv_raw = []

        inv_places = [_inventory_dict_to_place(d) for d in inv_raw]
        combined = _merge_with_fallback(inv_places, lat, lng, day.location)

        enriched.append(
            DayEnriched(
                day_number=day.day_number,
                location=day.location,
                hotel_name=day.hotel_name,
                hotel_address=day.hotel_address,
                recommendations=combined,
                error=None,
            )
        )

    return TripEnriched(
        client_name=trip.client_name,
        trip_type=trip.trip_type,
        destination=trip.destination,
        days=enriched,
    )
