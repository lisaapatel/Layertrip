import config  # noqa: F401 — loads .env via python-dotenv

import anthropic
import re
from datetime import date
from typing import Optional
from urllib.parse import quote

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from geocoding import get_coordinates
from itinerary_parser import parse_itinerary
from models import TripEnriched, TripInput
from pdf_generator import generate_pdf
from places import get_places_fallback
from recommender import get_inventory_recommendations
from sheets import add_place, get_all_places
from trip_generate import generate_trip

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(127\.0\.0\.1|localhost)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "service": "Akshar Trip Tool API",
        "endpoints": {
            "health": "/health",
            "inventory": "/api/inventory",
            "geocode": "/api/geocode?hotel=...&city=...&country=...",
            "test_recommender": "/api/test-recommender?hotel=...&city=...&country=...&audience=couple",
            "test_places": "/api/test-places?hotel=...&city=...&country=...",
            "parse_itinerary": "POST /api/parse-itinerary JSON {itinerary_text}",
            "generate": "POST /api/generate JSON TripInput",
            "generate_pdf": "POST /api/generate-pdf JSON TripEnriched",
            "docs": "/docs",
        },
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/geocode")
def api_geocode(
    hotel: str = Query(..., description="Hotel or place name"),
    city: str = Query(...),
    country: str = Query(...),
):
    try:
        return get_coordinates(hotel, city, country)
    except ValueError as e:
        msg = str(e)
        if msg.startswith("Could not geocode:"):
            raise HTTPException(status_code=404, detail=msg) from e
        raise HTTPException(status_code=500, detail=msg) from e
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


@app.get("/api/test-recommender")
def api_test_recommender(
    hotel: str = Query(...),
    city: str = Query(...),
    country: str = Query(...),
    audience: Optional[str] = Query(
        None,
        description="Comma-separated tags: couple, family, gen_z, solo, luxury, budget",
    ),
):
    tags = (
        [t.strip().lower() for t in audience.split(",") if t.strip()]
        if audience
        else []
    )
    try:
        coords = get_coordinates(hotel, city, country)
        all_places = get_all_places()
        return get_inventory_recommendations(
            coords["latitude"],
            coords["longitude"],
            tags,
            city,
            all_places,
        )
    except ValueError as e:
        msg = str(e)
        if msg.startswith("Could not geocode:"):
            raise HTTPException(status_code=404, detail=msg) from e
        raise HTTPException(status_code=500, detail=msg) from e
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Test recommender failed: {e}",
        ) from e


@app.get("/api/test-places")
def api_test_places(
    hotel: str = Query(...),
    city: str = Query(...),
    country: str = Query(...),
):
    try:
        coords = get_coordinates(hotel, city, country)
        return get_places_fallback(
            coords["latitude"],
            coords["longitude"],
            city,
        )
    except ValueError as e:
        msg = str(e)
        if msg.startswith("Could not geocode:"):
            raise HTTPException(status_code=404, detail=msg) from e
        raise HTTPException(status_code=500, detail=msg) from e
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Test places failed: {e}",
        ) from e


@app.post("/api/parse-itinerary")
def api_parse_itinerary(body: dict = Body(...)):
    text = body.get("itinerary_text")
    if text is None or not str(text).strip():
        raise HTTPException(
            status_code=400,
            detail='JSON body must include non-empty "itinerary_text".',
        )
    try:
        return parse_itinerary(str(text))
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except anthropic.APIError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Parse itinerary failed: {e}",
        ) from e


@app.post("/api/generate", response_model=TripEnriched)
def api_generate(trip: TripInput):
    try:
        return generate_trip(trip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except anthropic.APIError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Generate trip failed: {e}",
        ) from e


def _pdf_filename_segment(raw: str, max_len: int) -> str:
    base = re.sub(r"[^\w\s-]", "", (raw or "").strip())[:max_len]
    base = re.sub(r"[-\s]+", "_", base).strip("_")
    return base


def _pdf_download_filename(client_name: str, destination: str) -> str:
    c = _pdf_filename_segment(client_name, 120) or "Client"
    d = _pdf_filename_segment(destination, 80) or "Destination"
    today = date.today()
    mon_day = f"{today.strftime('%b')}{today.day}"
    return f"{c}_{d}_{mon_day}_itinerary.pdf"


@app.post("/api/generate-pdf")
def api_generate_pdf(trip: TripEnriched):
    try:
        pdf_bytes = generate_pdf(trip)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"PDF generation failed: {e}",
        ) from e
    filename = _pdf_download_filename(trip.client_name, trip.destination)
    # ASCII fallback + UTF-8 filename for non-ASCII client names
    cd = (
        f'attachment; filename="{filename}"; '
        f"filename*=UTF-8''{quote(filename)}"
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": cd},
    )


@app.get("/api/inventory")
@app.get("/api/inventory/")
def api_inventory_list():
    try:
        return get_all_places()
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Could not load inventory from Google Sheets: {e}",
        ) from e


@app.post("/api/inventory")
@app.post("/api/inventory/")
def api_inventory_add(data: dict = Body(...)):
    try:
        add_place(data)
        return {"status": "added"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Could not add place to Google Sheets: {e}",
        ) from e
