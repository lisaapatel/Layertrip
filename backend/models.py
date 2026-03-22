from typing import List, Optional

from pydantic import BaseModel, Field


class DayInput(BaseModel):
    day_number: int
    location: str
    hotel_name: str
    hotel_address: Optional[str] = None
    explore_near: Optional[str] = None


class TripInput(BaseModel):
    client_name: str
    trip_type: str  # honeymoon | couple | family | group | solo
    audience_tags: List[str]  # e.g. ["couple", "luxury"]
    destination: str
    itinerary_text: Optional[str] = None
    days: Optional[List[DayInput]] = None
    emphasize_vegetarian: bool = False
    food_only: bool = False
    vegetarian_only: bool = False


class Place(BaseModel):
    place_name: str
    address: str
    city: str
    category: str
    specialty: Optional[str] = None
    source: str  # "inventory" or "google"
    personal_note: Optional[str] = None
    distance_meters: Optional[int] = None
    walk_time: Optional[str] = None
    vegetarian_friendly: Optional[str] = None  # sheet column: yes/no; empty → keyword fallback


class DayEnriched(BaseModel):
    day_number: int
    location: str
    hotel_name: str
    hotel_address: Optional[str] = None
    explore_near: Optional[str] = None
    explore_near_label: str = "your hotel"
    recommendations: List[Place]
    error: Optional[str] = None


class TripEnriched(BaseModel):
    client_name: str
    trip_type: str
    destination: str
    audience_tags: List[str] = Field(default_factory=list)
    days: List[DayEnriched]
    emphasize_vegetarian: bool = False
    food_only: bool = False
    vegetarian_only: bool = False
