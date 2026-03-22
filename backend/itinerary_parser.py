import json
import re
from typing import Any, Dict, List

import anthropic

import config

# Claude 3.5 Haiku snapshot IDs are retired on the API; use Haiku 4.5 (fast / low cost).
_MODEL = "claude-haiku-4-5"
_MAX_TOKENS = 4096

_SYSTEM_PROMPT = (
    "You are a travel data extractor. Parse travel itinerary text and return "
    "only valid JSON, no explanation, no markdown."
)


def _strip_markdown_fence(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.IGNORECASE)
        t = re.sub(r"\s*```\s*$", "", t)
    return t.strip()


def parse_itinerary(itinerary_text: str) -> List[Dict[str, Any]]:
    key = config.ANTHROPIC_API_KEY
    if not key or not str(key).strip():
        raise ValueError("ANTHROPIC_API_KEY is missing or empty in .env.")

    user_prompt = (
        "Parse the following travel itinerary and return a JSON array of days.\n"
        "For each day extract:\n"
        "- day_number (integer)\n"
        "- location (city or area name, string)\n"
        "- hotel_name (hotel name if mentioned, else null)\n"
        "- hotel_address (full address if mentioned, else null)\n"
        "- explore_near (string or null): a neighborhood, district, landmark, or "
        "area where the traveler will spend that day if DIFFERENT from the hotel "
        "location (e.g. Old Quarter while hotel is elsewhere). If not specified or "
        "same as hotel area, use null.\n"
        "\n"
        "If hotel address is not in the text set it to null.\n"
        "Return ONLY a valid JSON array, nothing else.\n"
        "\n"
        f"Itinerary:\n{itinerary_text}"
    )

    client = anthropic.Anthropic(api_key=str(key).strip())
    message = client.messages.create(
        model=_MODEL,
        max_tokens=_MAX_TOKENS,
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    block = message.content[0]
    if block.type != "text":
        raise ValueError(f"Unexpected response block type: {block.type}")
    raw = _strip_markdown_fence(block.text)

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Model did not return valid JSON: {e}"
        ) from e

    if not isinstance(parsed, list):
        raise ValueError("Expected a JSON array of days from the model.")

    return parsed
