from functools import lru_cache
from io import BytesIO
import os
import platform
import subprocess
from typing import Any, Dict, List, Optional, Tuple

from jinja2 import Environment, FileSystemLoader

import config
from models import TripEnriched

_WEASYPRINT_HINT = (
    "WeasyPrint needs system libraries on macOS. Install with: "
    "brew install pango cairo gdk-pixbuf libffi"
)

_CATEGORY_ORDER: Tuple[str, ...] = ("cafe", "eat", "do", "see")
_CATEGORY_TITLES = {
    "cafe": "Café",
    "eat": "Eat",
    "do": "Do",
    "see": "See",
}
_CATEGORY_ALIASES = {
    "restaurant": "eat",
    "food": "eat",
    "dining": "eat",
    "coffee": "cafe",
    "coffee_shop": "cafe",
    "bakery": "cafe",
    "breakfast": "eat",
    "bar": "eat",
    "tourist_attraction": "do",
    "attraction": "do",
    "activity": "do",
    "sightseeing": "see",
    "sight": "see",
    "landmark": "see",
    "museum": "see",
    "park": "see",
}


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


def _canonical_category(raw: str) -> str:
    c = (raw or "").strip().lower().replace(" ", "_")
    if c in _CATEGORY_ORDER:
        return c
    return _CATEGORY_ALIASES.get(c, "do")


def _group_recommendations(recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    buckets: Dict[str, List[Dict[str, Any]]] = {k: [] for k in _CATEGORY_ORDER}
    for p in recs:
        key = _canonical_category(str(p.get("category") or ""))
        buckets[key].append(p)
    out: List[Dict[str, Any]] = []
    for key in _CATEGORY_ORDER:
        places = buckets[key]
        if places:
            out.append({"title": _CATEGORY_TITLES[key], "places": places})
    return out


def _trip_context(trip: TripEnriched) -> Dict[str, Any]:
    data = trip.model_dump()
    for day in data.get("days") or []:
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
