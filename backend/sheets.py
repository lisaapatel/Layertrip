from pathlib import Path
from typing import List

import gspread
from gspread.exceptions import APIError, SpreadsheetNotFound, WorksheetNotFound
from gspread.utils import rowcol_to_a1

import config

PLACE_COLUMNS = (
    "id",
    "place_name",
    "address",
    "city",
    "country",
    "latitude",
    "longitude",
    "category",
    "specialty",
    "source",
    "personal_note",
    "audience_couple",
    "audience_family",
    "audience_gen_z",
    "audience_solo",
    "audience_luxury",
    "audience_budget",
    "date_added",
    "added_by",
    "vegetarian_friendly",
)

_WORKSHEET_TITLE = "place_inventory"


def _service_account_path() -> Path:
    p = Path(config.SERVICE_ACCOUNT_FILE)
    if p.is_absolute():
        return p
    return config.ROOT / p


def get_sheet_client() -> gspread.Client:
    path = _service_account_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"Service account file not found at {path}. "
            "Set SERVICE_ACCOUNT_FILE in .env or place service_account.json in the project root."
        )
    return gspread.service_account(filename=str(path))


def _require_sheet_id() -> str:
    sid = config.GOOGLE_SHEET_ID
    if not sid or not str(sid).strip():
        raise ValueError(
            "GOOGLE_SHEET_ID is missing or empty in .env. Set it to your spreadsheet ID."
        )
    return str(sid).strip()


def _get_worksheet():
    client = get_sheet_client()
    try:
        sh = client.open_by_key(_require_sheet_id())
    except SpreadsheetNotFound as e:
        raise ValueError(
            "Google Sheet not found or the service account has no access. "
            "Share the spreadsheet with the service account email and check GOOGLE_SHEET_ID."
        ) from e
    except APIError as e:
        raise RuntimeError(
            f"Google Sheets API error while opening the spreadsheet: {e}"
        ) from e
    try:
        return sh.worksheet(_WORKSHEET_TITLE)
    except WorksheetNotFound as e:
        raise ValueError(
            f'Worksheet "{_WORKSHEET_TITLE}" not found in the spreadsheet.'
        ) from e


def _row_from_data(data: dict) -> list:
    return [data.get(k, "") if data.get(k, "") is not None else "" for k in PLACE_COLUMNS]


def get_all_places() -> List[dict]:
    ws = _get_worksheet()
    try:
        rows = ws.get_all_values()
    except APIError as e:
        raise RuntimeError(f"Could not read the worksheet: {e}") from e
    if len(rows) <= 1:
        return []
    out: List[dict] = []
    for row in rows[1:]:
        d = {}
        for i, key in enumerate(PLACE_COLUMNS):
            d[key] = row[i] if i < len(row) else ""
        out.append(d)
    return out


def add_place(data: dict) -> None:
    ws = _get_worksheet()
    row = _row_from_data(data)
    try:
        ws.append_row(row, value_input_option="USER_ENTERED")
    except APIError as e:
        raise RuntimeError(f"Could not append row to the sheet: {e}") from e


def update_place(row_id: int, data: dict) -> None:
    if row_id < 2:
        raise ValueError(
            "row_id must be >= 2 (row 1 is the header row; row 2 is the first data row)."
        )
    ws = _get_worksheet()
    try:
        existing = ws.row_values(row_id)
    except APIError as e:
        raise RuntimeError(f"Could not read row {row_id}: {e}") from e
    current = {
        PLACE_COLUMNS[i]: existing[i] if i < len(existing) else ""
        for i in range(len(PLACE_COLUMNS))
    }
    for k, v in data.items():
        if k in PLACE_COLUMNS:
            current[k] = "" if v is None else v
    row = _row_from_data(current)
    start = rowcol_to_a1(row_id, 1)
    end = rowcol_to_a1(row_id, len(PLACE_COLUMNS))
    try:
        ws.update(f"{start}:{end}", [row], value_input_option="USER_ENTERED")
    except APIError as e:
        raise RuntimeError(f"Could not update row {row_id}: {e}") from e
