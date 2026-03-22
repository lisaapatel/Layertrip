from functools import lru_cache
from io import BytesIO
import os
import platform
import re
import subprocess
from typing import Any, Dict, List, Optional, Tuple

from jinja2 import Environment, FileSystemLoader

import config
from categories import CATEGORY_ORDER, canonical_category
from explore_near_label import explore_anchor_label
from models import TripEnriched
from vegetarian_signals import place_dict_is_vegetarian_friendly

_WEASYPRINT_HINT = (
    "WeasyPrint needs system libraries on macOS. Install with: "
    "brew install pango cairo gdk-pixbuf libffi"
)

_CATEGORY_TITLES = {
    "cafe": "Café",
    "eat": "Eat",
    "do": "Do",
    "see": "See",
}
# (substring in haystack, display label): longer phrases first where order matters
_PDF_TAG_KEYWORDS: Tuple[Tuple[str, str], ...] = (
    ("bubble tea", "Tea"),
    ("tea room", "Tea"),
    ("wine bar", "Wine bar"),
    ("cocktail", "Cocktails"),
    ("aperitivo", "Aperitivo"),
    ("aperitif", "Cocktails"),
    ("happy hour", "Happy hour"),
    ("brunch", "Brunch"),
    ("breakfast", "Breakfast"),
    ("lunch", "Lunch"),
    ("dinner", "Dinner"),
    ("supper", "Dinner"),
    ("bakery", "Bakery"),
    ("pastry", "Pastry"),
    ("patisserie", "Pastry"),
    ("dessert", "Dessert"),
    ("gelato", "Gelato"),
    ("ice cream", "Dessert"),
    ("espresso", "Coffee"),
    ("coffee", "Coffee"),
    ("café", "Coffee"),
    ("cafe", "Coffee"),
    ("roastery", "Coffee"),
    ("pub", "Pub"),
    ("sports bar", "Bar"),
    ("wine", "Wine"),
    ("bistro", "Bistro"),
    ("tapas", "Tapas"),
    ("sushi", "Sushi"),
    ("ramen", "Ramen"),
    ("pizza", "Pizza"),
    ("steak", "Steakhouse"),
    ("seafood", "Seafood"),
    ("bbq", "BBQ"),
    ("barbecue", "BBQ"),
    ("street food", "Street food"),
    ("night market", "Night market"),
    ("museum", "Museum"),
    ("gallery", "Gallery"),
    ("temple", "Temple"),
    ("park", "Park"),
    ("hike", "Outdoors"),
    ("spa", "Spa"),
    ("shopping", "Shopping"),
    ("market", "Market"),
)

_CATEGORY_BADGE = {
    "cafe": "Café",
    "eat": "Dining",
    "do": "Experience",
    "see": "Sightseeing",
}

_MAX_TAGS = 8
_SPECIALTY_SPLIT = re.compile(
    r"\s*[,;/|·•]\s*|\s+[-–—]\s+|\s+/\s+",
)

def _specialty_fragments(specialty: str) -> List[str]:
    """Turn sheet `specialty` text into short labels for tag pills."""
    s = (specialty or "").strip()
    if not s:
        return []
    parts = [p.strip() for p in _SPECIALTY_SPLIT.split(s) if p.strip()]
    if not parts:
        return []
    if len(parts) == 1 and len(parts[0]) > 44:
        return [parts[0][:41].rstrip() + "…"]
    out: List[str] = []
    for p in parts:
        if 2 <= len(p) <= 44:
            out.append(p)
    return out[:4]


def _pdf_tags_for_place(place: Dict[str, Any]) -> List[str]:
    raw_cat = str(place.get("category") or "")
    spec_raw = str(place.get("specialty") or "").strip()
    hay = " ".join(
        [
            raw_cat,
            spec_raw,
            str(place.get("place_name") or ""),
            str(place.get("personal_note") or ""),
        ]
    ).lower()
    canon = canonical_category(raw_cat)
    tags: List[str] = []

    for needle, label in _PDF_TAG_KEYWORDS:
        if needle in hay:
            tags.append(label)

    badge = _CATEGORY_BADGE.get(canon)
    if badge:
        tags.append(badge)

    if canon == "cafe" and not any(
        t in tags for t in ("Coffee", "Tea", "Bakery", "Brunch", "Breakfast", "Pastry", "Gelato")
    ):
        tags.insert(0, "Coffee")

    # Sheet specialty: comma / slash / dash separated phrases become their own pills.
    for frag in _specialty_fragments(spec_raw):
        tags.append(frag)

    out: List[str] = []
    seen_tag: set = set()
    for t in tags:
        k = t.lower()
        if k not in seen_tag:
            seen_tag.add(k)
            out.append(t)
    return out[:_MAX_TAGS]


def _pdf_show_specialty(place: Dict[str, Any]) -> bool:
    """Hide the italic specialty line when tag pills already repeat the same phrases."""
    spec = str(place.get("specialty") or "").strip()
    if not spec:
        return False
    tags: List[str] = list(place.get("pdf_tags") or [])
    if not tags:
        return True
    if len(spec) > 100:
        return True
    hay = " ".join(tags).lower()
    parts = [x.strip() for x in re.split(r"[,;/|]", spec) if x.strip()]
    if not parts:
        return True
    significant = [x for x in parts if len(x) >= 4]
    if not significant:
        return len(spec) > 60
    hits = sum(1 for x in significant if x.lower() in hay)
    thresh = max(1, int(len(significant) * 0.6 + 0.5))
    return hits < thresh


@lru_cache(maxsize=1)
def _homebrew_lib_dir() -> Optional[str]:
    if platform.system() != "Darwin":
        return None
    try:
        prefix = subprocess.check_output(
            ["brew", "--prefix"], text=True, timeout=5
        ).strip()
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    lib = os.path.join(prefix, "lib")
    return lib if os.path.isdir(lib) else None


def _ensure_homebrew_dyld_path() -> None:
    lib = _homebrew_lib_dir()
    if not lib:
        return
    cur = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    parts = [p for p in cur.split(":") if p]
    if lib not in parts:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join([lib, *parts]) if parts else lib


def _group_recommendations(recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    buckets: Dict[str, List[Dict[str, Any]]] = {k: [] for k in CATEGORY_ORDER}
    for p in recs:
        key = canonical_category(str(p.get("category") or ""))
        buckets[key].append(p)
    out: List[Dict[str, Any]] = []
    for key in CATEGORY_ORDER:
        places = buckets[key]
        if places:
            out.append({"title": _CATEGORY_TITLES[key], "places": places})
    return out


def _trip_context(trip: TripEnriched) -> Dict[str, Any]:
    data = trip.model_dump()
    for day in data.get("days") or []:
        if isinstance(day, dict):
            day["explore_near_label"] = explore_anchor_label(day.get("explore_near"))
        for p in day.get("recommendations") or []:
            if isinstance(p, dict):
                p["pdf_tags"] = _pdf_tags_for_place(p)
                p["pdf_vegetarian_friendly"] = place_dict_is_vegetarian_friendly(p)
                p["pdf_show_specialty"] = _pdf_show_specialty(p)
        day["grouped_recommendations"] = _group_recommendations(
            day.get("recommendations") or []
        )
    return data


def generate_pdf(trip: TripEnriched) -> bytes:
    _ensure_homebrew_dyld_path()
    try:
        from weasyprint import HTML
    except (OSError, ImportError) as e:
        raise RuntimeError(f"{_WEASYPRINT_HINT} (original error: {e})") from e

    templates_dir = config.ROOT / "pdf_templates"
    env = Environment(loader=FileSystemLoader(str(templates_dir)))
    template = env.get_template("template.html")
    html_str = template.render(trip=_trip_context(trip))

    base_url = templates_dir.as_uri() + "/"
    buf = BytesIO()
    try:
        HTML(string=html_str, base_url=base_url).write_pdf(target=buf)
    except (OSError, ImportError) as e:
        raise RuntimeError(f"{_WEASYPRINT_HINT} (original error: {e})") from e
    return buf.getvalue()
