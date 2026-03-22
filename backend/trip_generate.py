from typing import Any, Dict, List, Set

from categories import canonical_category, is_food_category
from explore_near_label import explore_anchor_label
from geocoding import geocode_address, get_coordinates
from itinerary_parser import parse_itinerary
from models import DayEnriched, DayInput, Place, TripEnriched, TripInput
from places import get_places_fallback
from recommender import get_inventory_recommendations
from sheets import get_all_places
from vegetarian_signals import place_dict_is_vegetarian_friendly


def _parsed_row_to_day_input(row: Dict[str, Any]) -> DayInput:
    en = row.get("explore_near")
    return DayInput(
        day_number=int(row["day_number"]),
        location=str(row.get("location") or ""),
        hotel_name=str(row.get("hotel_name") or ""),
        hotel_address=row.get("hotel_address"),
        explore_near=str(en).strip() if en else None,
    )


def _place_dedupe_key(p: Place) -> str:
    name = (p.place_name or "").strip().lower()
    addr = (p.address or "").strip().lower()[:48]
    if not name:
        return ""
    return f"{name}|{addr}" if addr else name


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
        vegetarian_friendly=d.get("vegetarian_friendly"),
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


def _apply_rec_filters(
    places: List[Place],
    food_only: bool,
    vegetarian_only: bool,
) -> List[Place]:
    out: List[Place] = []
    for p in places:
        if food_only and not is_food_category(canonical_category(p.category)):
            continue
        if vegetarian_only and not place_dict_is_vegetarian_friendly(p.model_dump()):
            continue
        out.append(p)
    return out


def _merge_with_fallback(
    inventory_places: List[Place],
    hotel_lat: float,
    hotel_lng: float,
    city: str,
    food_only: bool = False,
) -> List[Place]:
    combined = list(inventory_places)
    if len(combined) >= 4:
        return combined

    try:
        fallback_raw = get_places_fallback(
            hotel_lat, hotel_lng, city, food_only=food_only
        )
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


def _filter_new_places(places: List[Place], seen_keys: Set[str]) -> List[Place]:
    out: List[Place] = []
    for p in places:
        k = _place_dedupe_key(p)
        if not k:
            continue
        if k in seen_keys:
            continue
        seen_keys.add(k)
        out.append(p)
    return out


def _geocode_hotel(day: DayInput, destination: str) -> Dict[str, Any]:
    addr = day.hotel_address
    if addr and str(addr).strip():
        return geocode_address(str(addr).strip())
    hn = (day.hotel_name or "").strip() or "Hotel"
    loc = (day.location or "").strip()
    dest = (destination or "").strip()
    return get_coordinates(hn, loc, dest)


def _geocode_explore_anchor(
    explore_near: str, day: DayInput, destination: str
) -> Dict[str, Any]:
    parts = [explore_near.strip(), (day.location or "").strip(), (destination or "").strip()]
    q = ", ".join(p for p in parts if p)
    if not q:
        raise ValueError("explore_near is empty.")
    return geocode_address(q)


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
    seen_place_keys: Set[str] = set()

    for day in days_in:
        explore_val = (
            str(day.explore_near).strip() if day.explore_near else None
        ) or None

        try:
            if explore_val:
                rec_coords = _geocode_explore_anchor(
                    explore_val, day, trip.destination
                )
            else:
                rec_coords = _geocode_hotel(day, trip.destination)
            lat = rec_coords["latitude"]
            lng = rec_coords["longitude"]
        except Exception as e:
            enriched.append(
                DayEnriched(
                    day_number=day.day_number,
                    location=day.location,
                    hotel_name=day.hotel_name,
                    hotel_address=day.hotel_address,
                    explore_near=explore_val,
                    explore_near_label=explore_anchor_label(explore_val),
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
        combined = _merge_with_fallback(
            inv_places, lat, lng, day.location, food_only=trip.food_only
        )
        filtered = _filter_new_places(combined, seen_place_keys)
        # Same anchor + small pool: dedupe can remove everything; show full list instead of empty.
        if not filtered and combined:
            filtered = list(combined)

        filtered = _apply_rec_filters(
            filtered,
            bool(trip.food_only),
            bool(trip.vegetarian_only),
        )

        enriched.append(
            DayEnriched(
                day_number=day.day_number,
                location=day.location,
                hotel_name=day.hotel_name,
                hotel_address=day.hotel_address,
                explore_near=explore_val,
                explore_near_label=explore_anchor_label(explore_val),
                recommendations=filtered,
                error=None,
            )
        )

    return TripEnriched(
        client_name=trip.client_name,
        trip_type=trip.trip_type,
        destination=trip.destination,
        audience_tags=tags,
        days=enriched,
        emphasize_vegetarian=bool(trip.emphasize_vegetarian),
        food_only=bool(trip.food_only),
        vegetarian_only=bool(trip.vegetarian_only),
    )
