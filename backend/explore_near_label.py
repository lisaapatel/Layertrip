"""Human-readable anchor label for PDF/UI (hotel vs landmark, junk guard, light fixes)."""

import re
from typing import Optional

# Normalized keys: lowercase alphanumerics only
_LANDMARKS = {
    "effieltower": "Eiffel Tower",
    "eiffeltower": "Eiffel Tower",
    "eiffeltour": "Eiffel Tower",
    "theeiffeltower": "Eiffel Tower",
    "toureiffel": "Eiffel Tower",
}


def _compact_alnum(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def _is_junk_explore_near(s: str) -> bool:
    if len(s) < 2:
        return True
    if re.fullmatch(r"[\d\s=\-\.\+\_\/\\]+", s):
        return True
    return False


def explore_anchor_label(raw: Optional[str]) -> str:
    if raw is None:
        return "your hotel"
    s = " ".join(str(raw).split())
    if not s:
        return "your hotel"
    if _is_junk_explore_near(s):
        return "your hotel"
    key = _compact_alnum(s)
    if key in _LANDMARKS:
        return _LANDMARKS[key]
    if "eiffel" in key and "tower" in key:
        return "Eiffel Tower"
    if key == "eiffel":
        return "Eiffel Tower"
    return s.title()
