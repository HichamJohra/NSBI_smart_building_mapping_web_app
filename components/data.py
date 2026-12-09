"""Data access layer.

Reads data/smart_buildings_dataset.xlsx. The workbook is re-read automatically when
the file changes on disk, so editing the Excel file and refreshing the browser is
enough to see new data (no restart needed).

The sheet 'data_dictionary' drives the app: label, unit, group, dtype and description of every column.
All columns are offered in the dropdowns that fit their dtype (numeric / categorical); the 'hover' flag (Y)
marks the parameters always shown in hover pop-ups.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from dash import html

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "smart_buildings_dataset.xlsx"

SBP_LEVEL_NAMES = {
    -2: "No technological equipment",
    -1: "Pre-automated",
    0: "Automated",
    1: "Smart ready",
    2: "Smart standard",
    3: "Smart predictive",
    4: "Smart cognitive",
}

# ANSI/ASHRAE Standard 169 climate zones: (code, name, thermal criterion). HDD18 / CDD10 = heating / cooling
# degree-days with base 18 °C / 10 °C. Moisture letter: A Humid, B Dry, C Marine (zones 7 and 8 have no letter).
# Dataset values are written "code (name)", e.g. "6A (Cold – Humid)" (see ASHRAE_ZONE_LABELS).
ASHRAE_CLIMATE_ZONES = [
    ("0A", "Extremely Hot – Humid", "CDD10 > 6000"),
    ("0B", "Extremely Hot – Dry", "CDD10 > 6000"),
    ("1A", "Very Hot – Humid", "5000 < CDD10 ≤ 6000"),
    ("1B", "Very Hot – Dry", "5000 < CDD10 ≤ 6000"),
    ("2A", "Hot – Humid", "3500 < CDD10 ≤ 5000"),
    ("2B", "Hot – Dry", "3500 < CDD10 ≤ 5000"),
    ("3A", "Warm – Humid", "CDD10 ≤ 3500 and HDD18 ≤ 2000"),
    ("3B", "Warm – Dry", "CDD10 ≤ 3500 and HDD18 ≤ 2000"),
    ("3C", "Warm – Marine", "HDD18 ≤ 2000"),
    ("4A", "Mixed – Humid", "CDD10 ≤ 3500 and 2000 < HDD18 ≤ 3000"),
    ("4B", "Mixed – Dry", "CDD10 ≤ 3500 and 2000 < HDD18 ≤ 3000"),
    ("4C", "Mixed – Marine", "2000 < HDD18 ≤ 3000"),
    ("5A", "Cool – Humid", "3000 < HDD18 ≤ 4000"),
    ("5B", "Cool – Dry", "3000 < HDD18 ≤ 4000"),
    ("5C", "Cool – Marine", "3000 < HDD18 ≤ 4000"),
    ("6A", "Cold – Humid", "4000 < HDD18 ≤ 5000"),
    ("6B", "Cold – Dry", "4000 < HDD18 ≤ 5000"),
    ("7", "Very Cold", "5000 < HDD18 ≤ 7000"),
    ("8", "Subarctic/Arctic", "HDD18 > 7000"),
]
ASHRAE_ZONE_CODES = [z[0] for z in ASHRAE_CLIMATE_ZONES]
ASHRAE_ZONE_LABELS = [f"{code} ({name})" for code, name, _ in ASHRAE_CLIMATE_ZONES]  # values used in the dataset

# Information validation status of a building entry, from least to most checked: (value, meaning)
VALIDATION_STATUSES = [
    ("Incomplete", "Key information is missing; the entry needs to be completed."),
    (
        "Incorrect",
        "Known errors or deliberately altered data (e.g. anonymised name or shifted location); do not use as exact.",
    ),
    ("Extracted by AI", "Taken from the sources by an AI assistant; not yet checked."),
    ("Validated by AI", "Cross-checked against the sources by an AI assistant."),
    ("Validated by project/pilot owner", "Checked and confirmed by the building owner or project partner."),
    ("Validated by external human validator", "Checked by an independent person against the sources."),
]
VALIDATION_STATUS_VALUES = [s[0] for s in VALIDATION_STATUSES]

# Categorical parameters with a natural order (used for filter lists, legends and colours instead of A–Z)
CATEGORY_ORDER = {
    "ashrae_climate_zone": ASHRAE_ZONE_LABELS,
    "validation_status": VALIDATION_STATUS_VALUES,
    "construction_period": ["Before 1960", "1960–1990", "1990–2000", "2000–2010", "After 2010"],
    "floor_area_category": ["< 1 000 m²", "1 000 – 10 000 m²", "10 000 – 25 000 m²", "> 25 000 m²", "Not specified"],
}
# Categorical parameters whose A–Z order is already their natural order (e.g. Class 1 … Class 7, EPC A … G)
ORDINAL_AZ = {"sri_class", "epc_label"}


def sort_categories(col: str | None, values) -> list:
    """Sort category values: natural order for known parameters (climate zone, validation status), else A–Z."""
    order = {v: i for i, v in enumerate(CATEGORY_ORDER.get(col or "", []))}
    return sorted(values, key=lambda v: (order.get(str(v), len(order)), str(v)))


@dataclass
class Dataset:
    buildings: pd.DataFrame
    detailed: pd.DataFrame
    dictionary: pd.DataFrame
    sources: pd.DataFrame
    mtime: float


_cache: Dataset | None = None

# Columns computed from other columns when the dataset is loaded (not stored in the Excel file, not contributed)
COMPUTED_COLUMNS = {"data_point_density"}


def _add_computed_columns(b: pd.DataFrame) -> None:
    """Add the computed columns: data point density = BMS data points / floor area (empty when either is missing)."""
    if "n_data_points" in b.columns and "floor_area_m2" in b.columns:
        points = pd.to_numeric(b["n_data_points"], errors="coerce")
        area = pd.to_numeric(b["floor_area_m2"], errors="coerce")
        b["data_point_density"] = (points / area.where(area > 0)).astype(float)


def get_data() -> Dataset:
    """Return the dataset, reloading it if the Excel file was modified."""
    global _cache
    mtime = DATA_FILE.stat().st_mtime
    if _cache is None or _cache.mtime != mtime:
        sheets = pd.read_excel(DATA_FILE, sheet_name=None)
        b = sheets["buildings"]
        b = b[b["building_id"].notna()].copy()
        b["building_id"] = b["building_id"].astype(str)
        if "short_name" not in b.columns:
            b["short_name"] = b["building_id"]
        b["short_name"] = b["short_name"].fillna(b["building_id"]).astype(str)
        _add_computed_columns(b)
        d = sheets.get("data_dictionary", pd.DataFrame(columns=["column", "label", "unit", "group", "dtype"]))
        d = d[d["column"].isin(b.columns)].fillna("")
        _cache = Dataset(
            buildings=b.reset_index(drop=True),
            detailed=sheets.get("sri_detailed", pd.DataFrame(columns=["building_id", "domain", "impact", "score_pct"])),
            dictionary=d.reset_index(drop=True),
            sources=sheets.get("sources", pd.DataFrame()),
            mtime=mtime,
        )
    return _cache


# ----------------------------------------------------------------- dictionary helpers
def _meta(col: str) -> dict:
    d = get_data().dictionary
    row = d[d["column"] == col]
    return row.iloc[0].to_dict() if len(row) else {"column": col, "label": col, "unit": "", "group": "", "dtype": ""}


def label(col: str, with_unit: bool = True) -> str:
    m = _meta(col)
    lab = m.get("label") or col
    unit = m.get("unit") or ""
    return f"{lab} [{unit}]" if with_unit and unit else lab


def unit(col: str) -> str:
    return _meta(col).get("unit") or ""


def description(col: str) -> str:
    """Description of a column from the data dictionary ('' if none)."""
    return str(_meta(col).get("description") or "").strip()


def tooltip(col: str) -> str:
    """Hover text for a parameter: label, unit, description and data coverage."""
    lines = [label(col)]
    desc = description(col)
    if desc:
        lines.append(desc)
    b = get_data().buildings
    if col in b.columns:
        lines.append(f"Values available for {int(b[col].notna().sum())} of {len(b)} buildings.")
    return "\n".join(lines)


def is_numeric(col: str) -> bool:
    """True for numeric parameters. Uses the data-dictionary dtype when given (so an empty column declared
    'numeric' or 'categorical' is treated correctly), otherwise the pandas dtype of the column."""
    b = get_data().buildings
    if col not in b.columns:
        return False
    dtype = str(_meta(col).get("dtype") or "").strip().lower()
    if dtype == "numeric":
        return True
    if dtype in ("categorical", "text"):
        return False
    return pd.api.types.is_numeric_dtype(b[col])


def has_data(col: str) -> bool:
    b = get_data().buildings
    return col in b.columns and bool(b[col].notna().any())


def all_columns() -> list[str]:
    """All columns of the 'buildings' sheet: data-dictionary order first, then any undocumented columns."""
    data = get_data()
    cols = [c for c in data.dictionary["column"] if c in data.buildings.columns]
    return cols + [c for c in data.buildings.columns if c not in cols]


def columns_for(use: str, kind: str | None = None, include_empty: bool = False) -> list[str]:
    """Parameters offered for a given use.

    Every column of the dataset is offered, according to its type:
      - kind='numeric'      -> numeric parameters (bubble size, X/Y axes, numeric filters, statistics)
      - kind='categorical'  -> text / categorical parameters (category filters)
      - kind=None           -> all parameters (bubble colour, colour by)
    use='hover' is the exception: only columns flagged 'Y' in the 'hover' column of the data dictionary
    are always shown in the map / plot hover pop-ups.
    Columns without any value are skipped unless include_empty=True (dropdowns then show them disabled).
    """
    if use == "hover":
        d = get_data().dictionary
        if "hover" not in d.columns:
            return []
        cols = d.loc[d["hover"].astype(str).str.upper().str.strip() == "Y", "column"].tolist()
    else:
        cols = all_columns()
    out = []
    for c in cols:
        if not include_empty and not has_data(c):
            continue
        num = is_numeric(c)
        if (kind == "numeric" and not num) or (kind == "categorical" and num):
            continue
        out.append(c)
    return out


def hover_label(text: str, title: str) -> html.Span:
    """Option label with a hover description (browser tooltip). Used in dropdown menus: the tooltip
    shows when hovering an option in the open list and when hovering the selected value."""
    return html.Span(text, title=title, className="opt-label")


def dropdown_options(cols: list[str]) -> list[Any]:
    """Dropdown options shown as 'Group · Label', with the parameter description on hover.

    Labels are components (for the hover text), so 'search' holds the searchable text:
    group, label and column name.
    """
    opts = []
    for c in cols:
        m = _meta(c)
        grp = m.get("group") or ""
        text = f"{grp} · {label(c)}" if grp else label(c)
        empty = not has_data(c)
        if empty:
            text += " (no data yet)"
        opts.append(
            {"label": hover_label(text, tooltip(c)), "value": c, "search": f"{text} {c}", "disabled": empty}
        )  # empty parameters are listed but cannot be selected
    return opts


def fmt(col: str, value) -> str:
    """Human-readable value with unit."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    u = unit(col)
    if isinstance(value, (int, float)):
        if u == "%":
            return f"{value:.1f} %"
        if u.startswith("level"):
            return f"{value:.2f}"
        if u == "m²":
            return f"{value:,.0f} m²".replace(",", " ")
        if u == "°":
            return f"{value:.5f}°"
        if u == "points/m²":
            return f"{value:.3f} points/m²"
        if float(value).is_integer():
            return f"{int(value)}"
        return f"{value:.2f}"
    return str(value)


def sbp_level_name(level) -> str:
    if level is None or (isinstance(level, float) and math.isnan(level)):
        return "n/a"
    return SBP_LEVEL_NAMES.get(math.floor(level), "")


def building_options() -> list[Any]:
    b = get_data().buildings

    def title(r):
        parts = [
            str(x)
            for x in (
                getattr(r, "building_type", None),
                getattr(r, "city", None),
                getattr(r, "construction_period", None),
            )
            if isinstance(x, str) and x
        ]
        return " · ".join(parts)

    opts = []
    for r in b.itertuples():
        text = f"{r.short_name} — {r.building_name}"
        opts.append({"label": hover_label(text, title(r) or text), "value": r.building_id, "search": text})
    return opts


def get_building(building_id: str) -> pd.Series | None:
    b = get_data().buildings
    row = b[b["building_id"] == building_id]
    return row.iloc[0] if len(row) else None
