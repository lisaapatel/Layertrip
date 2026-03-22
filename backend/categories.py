"""Canonical place categories (inventory sheet + Google) for grouping and filters."""

from typing import Tuple

CATEGORY_ORDER: Tuple[str, ...] = ("cafe", "eat", "do", "see")

_CATEGORY_ALIASES = {
    "restaurant": "eat",
    "food": "eat",
    "dining": "eat",
    "coffee": "cafe",
    "coffee_shop": "cafe",
    "bakery": "cafe",
    "breakfast": "eat",
    "bar": "eat",
    "brunch": "eat",
    "lunch": "eat",
    "dinner": "eat",
    "cocktail_bar": "eat",
    "wine_bar": "eat",
    "tourist_attraction": "do",
    "attraction": "do",
    "activity": "do",
    "sightseeing": "see",
    "sight": "see",
    "landmark": "see",
    "museum": "see",
    "park": "see",
}


def canonical_category(raw: str) -> str:
    c = (raw or "").strip().lower().replace(" ", "_")
    if c in CATEGORY_ORDER:
        return c
    return _CATEGORY_ALIASES.get(c, "do")


def is_food_category(canon: str) -> bool:
    return canon in ("cafe", "eat")
