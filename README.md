# LayerTrip - adds a layer to your trip.

> Turn any travel itinerary into a day-by-day local guide, built from your own curated recommendations.

[![GitHub](https://img.shields.io/badge/GitHub-lisaapatel%2FLayertrip-181717?logo=github)](https://github.com/lisaapatel/Layertrip)

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![React](https://img.shields.io/badge/React-19-61DAFB) ![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

## The problem

Every time I visit a city, I collect places. Instagram reels, friend recommendations, things I stumble on, spots I've actually been to. They end up scattered across Google Maps saved lists, notes apps, screenshots, and memory. When a friend says "I'm going to Paris, where should I eat?" I'm copy-pasting from five different places and still feeling like I'm forgetting something.

I wanted one place for all of it. And I wanted it to actually be useful, not just a list. Something that could take a trip itinerary and say: here's what's near your hotel on Day 1, here's what's near it on Day 3.

So I built it.

## What it does

Paste in a travel itinerary, hotel names, cities, day by day. LayerTrip parses it, geocodes every hotel, and pulls nearby recommendations for each day from your personal curated inventory. If the inventory doesn't have coverage for a city yet, it falls back to Google Places (4.0+ rated spots only).

The output is a clean PDF organized by day. Day 1 in Ho Chi Minh City gets cafes, restaurants, and things to do near Park Hyatt Saigon. Day 3 in Hoi An gets local spots within walking distance of Four Seasons Nam Hai.

Every recommendation shows walk time from the hotel. Places from your personal inventory are badged as **LayerTrip Picks**. Google-sourced ones are clearly labeled so you always know what's a personal rec versus an algorithm result.

> In this codebase, inventory picks are labeled **Akshar Pick** in the web UI and PDF (same idea: your curated sheet rows).

## The inventory

This is the core of the whole thing. A Google Sheet where you store places you've actually vetted: restaurants, cafes, hidden spots, things to do. Each entry has a category, a specialty note, the source (Instagram, friend, personal visit), and audience tags so recs filter by trip type: couple, family, solo, Gen Z, luxury, budget.

The idea is simple. The more you add, the more useful it gets. Over time the inventory becomes the asset.

## How it works

**Itinerary parsing** — paste raw text in any format. Claude (Anthropic API) extracts day number, city, hotel name, and address.

**Geocoding** — Google Geocoding API converts hotel names and addresses to coordinates.

**Inventory lookup** — finds places within 2.5km of each hotel, filtered by trip type and audience tags.

**Google Places fallback** — fills gaps when the inventory doesn't have enough coverage for a destination.

**PDF generation** — WeasyPrint renders a styled HTML template into a downloadable PDF, organized by day and grouped by category (cafe, eat, do, see).

## Tech stack

| Layer | Tool |
| --- | --- |
| Frontend | React + Tailwind CSS (Vite) |
| Backend | Python FastAPI |
| Inventory | Google Sheets API |
| Itinerary parsing | Anthropic API (`claude-haiku-4-5`) |
| Geocoding | Google Geocoding API |
| Recommendations | Google Places API |
| PDF | WeasyPrint |

## Running it locally

**Prerequisites:** Python 3.10+, Node 18+, Google Cloud project with Geocoding, Places, Maps Static, and Sheets APIs enabled, Anthropic API key.

**WeasyPrint (macOS):** native libraries are required for PDF export. If `import weasyprint` fails, install:

```bash
brew install pango cairo gdk-pixbuf libffi
```

```bash
git clone https://github.com/lisaapatel/Layertrip.git
cd Layertrip

# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --reload-dir .
```

The API serves at `http://127.0.0.1:8000` (see `/docs` for OpenAPI).

```bash
# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://127.0.0.1:5173`). The app expects the API on port 8000; adjust `frontend` env/proxy if you change that.

Create a `.env` file in the **project root** (the folder that contains `backend/` and `frontend/`, same level as `service_account.json`):

```env
GOOGLE_SHEET_ID=
GOOGLE_PLACES_API_KEY=
GOOGLE_MAPS_STATIC_API_KEY=
GOOGLE_GEOCODING_API_KEY=
ANTHROPIC_API_KEY=
SERVICE_ACCOUNT_FILE=service_account.json
```

Add your `service_account.json` to the project root. Share your Google Sheet with the service account email and give it Editor access.

The inventory sheet should have a worksheet named **`place_inventory`** with these columns:

```
id | place_name | address | city | country | latitude | longitude | category | specialty | source | personal_note | audience_couple | audience_family | audience_gen_z | audience_solo | audience_luxury | audience_budget | date_added | added_by
```

## Why I built this

I'm a PM, not a developer. I built this with AI-assisted development, which meant I could go from idea to working product faster than I would have solo. But I had to understand every architectural decision, debug everything, and figure out why the Google Places API kept throwing 403s at 11pm.

The interesting part wasn't really the code. It was designing a system where personal curation and algorithmic fallback work together. Where your own knowledge takes priority but the gaps get filled automatically. That's the problem I actually wanted to solve.

Full write-up on [Medium](#) including how I designed the inventory schema, the build order I used, and what I'd do differently.

## Commits and `git push`

Git records **your** name and email on each commit—whatever you configure locally. Your editor is not shown on GitHub unless you add it to the commit message yourself.

From the repo root, set this **once per machine** (or use `--global` for all repos):

```bash
git config user.name "Your Name"
git config user.email "you@example.com"
```

For a private email on GitHub, use your **noreply** address from [GitHub → Settings → Emails](https://github.com/settings/emails) (e.g. `12345678+username@users.noreply.github.com`).

Before pushing, check the author Git will use:

```bash
git config user.name
git config user.email
```

## What's next

Phase 2 is the feature I'm most excited about: screenshot-to-inventory. You see a place on Instagram or TikTok, screenshot it, and the tool extracts the name, looks it up, and adds it to your inventory. That's what makes curation feel instant instead of manual.

## License

MIT

*Built by [Lisa]*
