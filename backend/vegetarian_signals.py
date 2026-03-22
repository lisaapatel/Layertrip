"""Sheet column + keyword logic for vegetarian-friendly places (PDF + trip filters)."""

from typing import Any, Dict, Optional, Tuple

# Longer phrases first (substring match on specialty + personal_note)
_VEGETARIAN_KEYWORDS: Tuple[str, ...] = (
    "vegetarian-friendly",
    "vegetarian friendly",
    "plant-based",
    "plant based",
    "meat-free",
    "meat free",
    "vegetarian",
    "veggie",
    "vegan",
)


def _truthy_sheet_flag(value: Any) -> bool:
    if value is None:
        return False
    s = str(value).strip().upper()
    return s in ("TRUE", "1", "YES", "Y")


def _falsy_sheet_flag(value: Any) -> bool:
    if value is None:
        return False
    s = str(value).strip().lower()
    return s in ("no", "false", "0", "n")


def _vegetarian_from_sheet_column(value: Any) -> Optional[bool]:
    """None → fall back to keywords; True/False from explicit sheet values."""
    if value is None or str(value).strip() == "":
        return None
    if _truthy_sheet_flag(value):
        return True
    if _falsy_sheet_flag(value):
        return False
    return None


def _vegetarian_from_keywords(specialty: Optional[str], personal_note: Optional[str]) -> bool:
    hay = f"{specialty or ''} {personal_note or ''}".lower()
    return any(k in hay for k in _VEGETARIAN_KEYWORDS)


def place_dict_is_vegetarian_friendly(place: Dict[str, Any]) -> bool:
    col = _vegetarian_from_sheet_column(place.get("vegetarian_friendly"))
    if col is True:
        return True
    if col is False:
        return False
    return _vegetarian_from_keywords(
        str(place.get("specialty") or ""),
        str(place.get("personal_note") or ""),
    )
