"""
Home Garden Requirements v2 - Week 1 Streamlit + CSV Data App
==============================================================

Focused Week 1 application aligned with the Week 1 Project Handout and the
Home Garden Requirements v2 PDF. Backed by local CSV data:

- data/garden_zones.csv       : growing zones, area, sunlight, containers
- data/plant_catalog.csv      : plant catalog with soil, water & pest info
- data/care_and_rotation_log.csv : dated care / pest / harvest / rotation log

Week 1 scope: local CSV data + Streamlit UI controls only. Vision uploads,
live weather/price APIs, automated notifications, and animated image
generation are deferred to later cohort weeks.

Design notes:
  * Everyday gardening terms are used throughout (Spinach/Palak, Cherry
    Tomato, Brinjal, Mint, Tulsi, Marigold, Neem Oil Spray, etc.). Botanical
    family jargon (Solanaceae, Fabaceae, ...) is avoided in the UI.
  * Helper functions are clean, modular, and well-commented so the app can
    later be extended with RAG, tool-calling agents, and local models.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Tuple

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Constants & expected CSV schemas
# ---------------------------------------------------------------------------

APP_TITLE = "🌱 Home Garden Planner — Week 1"

DATA_DIR = Path(__file__).resolve().parent / "data"
ZONES_FILE = DATA_DIR / "garden_zones.csv"
PLANTS_FILE = DATA_DIR / "plant_catalog.csv"
LOG_FILE = DATA_DIR / "care_and_rotation_log.csv"

ZONES_COLUMNS = [
    "zone_id", "zone_name", "space_type", "area_sqft", "sunlight_hours",
    "sun_window", "container_type", "container_count", "container_depth_in",
    "soil_mix_recipe", "drainage_status", "current_crop",
    "current_crop_family", "status",
]

PLANTS_COLUMNS = [
    "plant_id", "plant_name", "crop_family", "category", "min_sun_hours",
    "max_sun_hours", "min_space_sqft", "min_pot_depth_in",
    "recommended_soil_mix", "ideal_seasons", "days_to_harvest",
    "watering_interval_days", "water_need_level", "common_pests",
    "organic_remedy", "companion_plants", "avoid_after_families",
]

LOG_COLUMNS = [
    "log_id", "date", "zone_id", "plant_name", "crop_family", "season",
    "event_type", "water_liters", "pest_issue", "action_taken",
    "yield_grams", "next_season_plan", "notes",
]
PLANT_CATEGORY_LABELS = {
    "Fruiting": "Veggies (fruiting)",
    "Leafy Greens": "Leafy greens (e.g. Spinach/Palak, Lettuce)",
    "Herb": "Herbs (e.g. Mint, Tulsi, Curry Leaf)",
    "Herb & Greens": "Herbs & greens (e.g. Coriander)",
    "Medicinal Herb": "Medicinal herbs (e.g. Tulsi)",
    "Pollinator Flower": "Flowers (e.g. Marigold)",
    "Rhizome Spice": "Spice rhizomes (e.g. Ginger, Turmeric)",
    "Perennial Herb": "Perennial herbs (e.g. Curry Leaf)",
    "Allium Greens": "Allium greens (e.g. Spring Onion)",
}

PEST_EVERYDAY = {
    "Whiteflies;Hornworms;Spider Mites": "Whiteflies, hornworms, spider mites",
    "Shoot & Fruit Borer;Aphids;Mealybugs": "Shoot & fruit borer, aphids, mealybugs",
    "Thrips;Mites;Aphids": "Thrips, mites, aphids",
    "Jassids (Leafhoppers);Aphids": "Jassids (leafhoppers), aphids",
    "Aphids;Bean Beetle;Leaf Miner": "Aphids, bean beetle, leaf miner",
    "Aphids;Powdery Mildew": "Aphids, powdery mildew",
    "Leaf Miner;Aphids": "Leaf miner, aphids",
    "Snails & Slugs;Leaf Spot": "Snails & slugs, leaf spot",
    "Aphids;Whiteflies": "Aphids, whiteflies",
    "Spider Mites;Rust;Aphids": "Spider mites, rust, aphids",
    "Japanese Beetle;Aphids;Downy Mildew": "Japanese beetle, aphids, downy mildew",
    "Mealybugs;Spider Mites;Scale": "Mealybugs, spider mites, scale",
    "Citrus Leaf Miner;Psyllids;Scale": "Citrus leaf miner, psyllids, scale",
    "Rhizome Rot;Shoot Borer": "Rhizome rot, shoot borer",
    "Leaf Blotch;Rhizome Scale": "Leaf blotch, rhizome scale",
    "Thrips;Onion Fly": "Thrips, onion fly",
    "Spider Mites;Aphids;Budworm": "Spider mites, aphids, budworm",
    "Aphids;Slugs & Snails": "Aphids, slugs & snails",
}

UNIT_AREA = "sq ft"
UNIT_SUN = "hrs/day"
UNIT_DEPTH = "inches"
UNIT_WATER = "liters"
UNIT_YIELD = "grams"
UNIT_DAYS = "days"
UNIT_FEET = "feet"

SUNLIGHT_BANDS = [
    ("Low (<4 hrs/day)", 0.0, 4.0),
    ("Partial (4-6 hrs/day)", 4.0, 6.0),
    ("Full (6+ hrs/day)", 6.0, float("inf")),
]

# Map raw event_type values to everyday care-activity labels.
EVENT_TYPE_LABELS = {
    "pest_check": "Pest Check / Spray",
    "rotation_plan": "Rotation Plan",
}


def _event_display_label(raw: str) -> str:
    """Return an everyday label for a raw event_type value."""
    if raw in EVENT_TYPE_LABELS:
        return EVENT_TYPE_LABELS[raw]
    return raw.replace("_", " ").title()

REGION_OPTIONS = [
    "Bengaluru (Karnataka)",
    "Mumbai (Maharashtra)",
    "Delhi NCR",
    "Pune (Maharashtra)",
    "Hyderabad (Telangana)",
    "Chennai (Tamil Nadu)",
    "Kolkata (West Bengal)",
    "Other",
]

SEASON_OPTIONS = ["Monsoon", "Winter", "Summer"]
TOP_COVER_OPTIONS = ["Open", "Partially covered", "Covered"]
RAIN_EXPOSURE_OPTIONS = ["Low", "Moderate", "High"]
WATERING_METHOD_OPTIONS = [
    "Manual watering (can / hose)",
    "Drip irrigation system",
    "Other automated option",
]


def _empty_df(columns: list[str]) -> pd.DataFrame:
    """Return an empty DataFrame with the given column schema."""
    return pd.DataFrame({col: pd.Series(dtype=object) for col in columns})


@st.cache_data(show_spinner=False)
def load_zones() -> pd.DataFrame:
    """Load ``data/garden_zones.csv``; never raise on missing file/columns."""
    return _load_csv_with_schema(ZONES_FILE, ZONES_COLUMNS, "garden zones")


@st.cache_data(show_spinner=False)
def load_plants() -> pd.DataFrame:
    """Load ``data/plant_catalog.csv``; never raise on missing file/columns."""
    return _load_csv_with_schema(PLANTS_FILE, PLANTS_COLUMNS, "plant catalog")


@st.cache_data(show_spinner=False)
def load_log() -> pd.DataFrame:
    """Load ``data/care_and_rotation_log.csv``; never raise on missing file/columns."""
    return _load_csv_with_schema(LOG_FILE, LOG_COLUMNS, "care & rotation log")


def _load_csv_with_schema(
    path: Path, expected_columns: list[str], label: str
) -> pd.DataFrame:
    """Internal loader: read CSV, fill missing columns, surface clear errors."""
    try:
        df = pd.read_csv(path)
    except FileNotFoundError:
        st.error(
            "❌ Data file not found: "
            f"`{path}`. Place `{label}` data in the `data/` folder."
        )
        return _empty_df(expected_columns)
    except pd.errors.EmptyDataError:
        st.warning(f"⚠️ Data file is empty: `{path}`. View will show no rows.")
        return _empty_df(expected_columns)
    except Exception as exc:  # noqa: BLE001 - surface any parse error gracefully
        st.error(f"❌ Failed to read `{path}`: {exc}")
        return _empty_df(expected_columns)

    missing = [c for c in expected_columns if c not in df.columns]
    if missing:
        st.warning(
            "⚠️ `%s` is missing columns: %s. Some views may be limited."
            % (path, ", ".join(missing))
        )
        for col in missing:
            df[col] = pd.NA
    return df[expected_columns]


# ---------------------------------------------------------------------------
# Data preparation (type coercion + derived columns)
# ---------------------------------------------------------------------------

def classify_sunlight_band(hours: float | None) -> str:
    """Map sunlight hours to a band: Low (<4h), Partial (4-6h), Full (6h+)."""
    if hours is None or pd.isna(hours):
        return "Unknown"
    for label, lo, hi in SUNLIGHT_BANDS:
        if lo <= float(hours) < hi:
            return label
    return "Unknown"


def _split_pipe(value: Any) -> list[str]:
    """Split a pipe-separated cell into a clean list of strings."""
    if pd.isna(value):
        return []
    return [part.strip() for part in str(value).split("|") if part.strip()]


@st.cache_data(show_spinner=False)
def prepare_zones(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce numeric zone columns and add the ``sunlight_band`` derived column."""
    df = df.copy()
    for col in ["area_sqft", "sunlight_hours", "container_count", "container_depth_in"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["sunlight_band"] = df["sunlight_hours"].apply(classify_sunlight_band)
    return df


@st.cache_data(show_spinner=False)
def prepare_plants(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce numeric plant columns and pre-split pipe-separated list columns."""
    df = df.copy()
    for col in [
        "min_sun_hours", "max_sun_hours", "min_space_sqft", "min_pot_depth_in",
        "days_to_harvest", "watering_interval_days",
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["ideal_seasons_list"] = df["ideal_seasons"].apply(_split_pipe)
    df["avoid_after_families_list"] = df["avoid_after_families"].apply(_split_pipe)
    df["companion_list"] = df["companion_plants"].apply(_split_pipe)
    df["pests_list"] = df["common_pests"].apply(_split_pipe)
    return df


@st.cache_data(show_spinner=False)
def prepare_log(df: pd.DataFrame) -> pd.DataFrame:
    """Parse dates and coerce numeric columns in the care/rotation log."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in ["water_liters", "yield_grams"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["pest_issue"] = df["pest_issue"].fillna("None").astype(str)
    return df


# ---------------------------------------------------------------------------
# Week 1 input controls (Req 1.2 - 1.8)
# ---------------------------------------------------------------------------

def render_week1_inputs(zones: pd.DataFrame) -> tuple[dict, list[str]]:
    """Render the Week 1 input panel and return the collected user inputs.

    Covers Req 1.2 (area), 1.3 (four sides), 1.4 (sunlight), 1.5 (region /
    season), 1.6 (notes), 1.7 (plant preferences), 1.8 (top cover / rain).

    The Garden zone filter is rendered right after the "Your Garden Inputs
    (Week 1)" header. Returns ``(inputs, sel_zones)``.
    """
    st.sidebar.header("🏡 Your Garden Inputs (Week 1)")

    # Garden zone filter right after the Week 1 inputs header.
    sel_zones = render_garden_zone_filter(zones)

    st.sidebar.subheader("Area dimensions (Req 1.2)")
    length_ft = st.sidebar.number_input(
        "Length (ft)", min_value=0.0, value=10.0, step=0.5, help="Length of the garden space in feet."
    )
    width_ft = st.sidebar.number_input(
        "Width (ft)", min_value=0.0, value=8.0, step=0.5, help="Width of the garden space in feet."
    )
    area_sqft = length_ft * width_ft
    st.sidebar.caption(f"Calculated area: **{area_sqft:g} {UNIT_AREA}**")

    st.sidebar.subheader("Four sides (Req 1.3)")
    side_north = st.sidebar.text_input("North side", value="Wall")
    side_south = st.sidebar.text_input("South side", value="Open sky")
    side_east = st.sidebar.text_input("East side", value="Neighbor building")
    side_west = st.sidebar.text_input("West side", value="Grill / railing")

    st.sidebar.subheader("Sunlight exposure (Req 1.4)")
    sunlight_hours = st.sidebar.number_input(
        "Daily sunlight hours", min_value=0.0, max_value=12.0, value=6.0, step=0.5
    )
    sunlight_band = classify_sunlight_band(sunlight_hours)
    st.sidebar.caption(f"Sunlight band: **{sunlight_band}**")

    st.sidebar.subheader("Location & season (Req 1.5)")
    region = st.sidebar.selectbox("Region / location", REGION_OPTIONS, index=0)
    season = st.sidebar.selectbox("Current season", SEASON_OPTIONS, index=0)

    st.sidebar.subheader("Miscellaneous notes (Req 1.6)")
    notes = st.sidebar.text_area(
        "Gardening preferences / notes",
        value="Prefer organic gardening without chemical fertilizers.",
        height=80,
    )

    st.sidebar.subheader("Plant / crop preferences (Req 1.7)")
    raw_categories = sorted(PLANT_CATEGORY_LABELS.keys())
    category_labels = [PLANT_CATEGORY_LABELS[c] for c in raw_categories]
    label_to_cat = dict(zip(category_labels, raw_categories))
    selected_labels = st.sidebar.multiselect(
        "What would you like to grow?",
        options=category_labels,
        default=[PLANT_CATEGORY_LABELS["Leafy Greens"], PLANT_CATEGORY_LABELS["Herb"]],
    )
    selected_categories = [label_to_cat[l] for l in selected_labels]

    st.sidebar.subheader("Top cover & rain exposure (Req 1.8)")
    top_cover = st.sidebar.selectbox("Top cover status", TOP_COVER_OPTIONS, index=0)
    rain_exposure = st.sidebar.selectbox("Expected rain exposure", RAIN_EXPOSURE_OPTIONS, index=1)

    return {
        "length_ft": length_ft,
        "width_ft": width_ft,
        "area_sqft": area_sqft,
        "side_north": side_north,
        "side_south": side_south,
        "side_east": side_east,
        "side_west": side_west,
        "sunlight_hours": sunlight_hours,
        "sunlight_band": sunlight_band,
        "region": region,
        "season": season,
        "notes": notes,
        "selected_categories": selected_categories,
        "top_cover": top_cover,
        "rain_exposure": rain_exposure,
    }, sel_zones


# ---------------------------------------------------------------------------
# Everyday-name helpers (avoid botanical family jargon in the UI)
# ---------------------------------------------------------------------------

def everyday_pest_label(pest_cell: Any) -> str:
    """Return a plain-language pest label for a pipe-separated pests cell."""
    if pd.isna(pest_cell):
        return "None listed"
    key = str(pest_cell).strip()
    return PEST_EVERYDAY.get(key, key.replace(";", ", "))

def everyday_category_label(category: Any) -> str:
    """Map a catalog category to an everyday gardening label."""
    if pd.isna(category):
        return "Plants"
    return PLANT_CATEGORY_LABELS.get(str(category).strip(), str(category))

def filter_plants_by_inputs(
    plants: pd.DataFrame,
    sunlight_hours: float,
    area_sqft: float,
    container_depth_in: float,
    selected_categories: list[str],
    season: str,
) -> pd.DataFrame:
    """Rule-driven plant matching for Week 1 inputs (no botanical jargon).

    Matches plants whose sunlight range, space need, pot-depth need, category,
    and ideal season fit the user's garden inputs.
    """
    df = plants.copy()
    if selected_categories:
        df = df[df["category"].isin(selected_categories)]
    if season and season != "Any":
        df = df[df["ideal_seasons_list"].apply(lambda lst: season in lst)]
    mask = (
        df["min_sun_hours"].fillna(0).astype(float) <= sunlight_hours
    ) & (
        df["max_sun_hours"].fillna(99).astype(float) >= sunlight_hours
    ) & (
        df["min_space_sqft"].fillna(0).astype(float) <= area_sqft
    ) & (
        df["min_pot_depth_in"].fillna(0).astype(float) <= container_depth_in
    )
    return df[mask]

def needs_trellis(plant_name: Any) -> bool:
    """Heuristic: climbing / vining plants typically need a trellis or support."""
    name = str(plant_name).lower() if pd.notna(plant_name) else ""
    trellis_crops = ["cherry tomato", "brinjal", "bean", "pea", "cucumber", "gourd", "malabar"]
    return any(crop in name for crop in trellis_crops)

# ---------------------------------------------------------------------------
# Sidebar filters (everyday nomenclature; consistent across tabs)
# ---------------------------------------------------------------------------

def render_garden_zone_filter(zones: pd.DataFrame) -> list[str]:
    """Render the Garden zone filter (everyday nomenclature).

    Returns the selected zone IDs. Placed at the very top of the sidebar,
    above the Week 1 inputs header.
    """
    zones_p = prepare_zones(zones)
    zone_options = zones_p.sort_values("zone_name")["zone_id"].tolist()
    zone_label = dict(
        zip(
            zones_p["zone_id"],
            zones_p["zone_name"] + " (" + zones_p["zone_id"] + ")",
        )
    )
    sel_zone_labels = st.sidebar.multiselect(
        "Garden zone",
        options=[zone_label[z] for z in zone_options],
        default=[zone_label[z] for z in zone_options],
        key="v2_zone",
    )
    sel_zones = [z for z in zone_options if zone_label[z] in set(sel_zone_labels)]
    return sel_zones


def render_sidebar_filters(
    zones: pd.DataFrame,
    plants: pd.DataFrame,
    log: pd.DataFrame,
    sel_zones: list[str] | None = None,
) -> dict:
    """Render global sidebar filters using everyday terms. Returns selections.

    ``sel_zones`` is the Garden zone selection already rendered at the top of
    the sidebar (above the Week 1 inputs). It is threaded through the returned
    dict so the tabs keep consuming ``filters["zones"]`` unchanged.
    """
    st.sidebar.header("🔍 Filters (apply to all views)")
    zones_p = prepare_zones(zones)
    plants_p = prepare_plants(plants)
    log_p = prepare_log(log)

    band_options = [label for label, _, _ in SUNLIGHT_BANDS]
    sel_bands = st.sidebar.multiselect(
        "Sunlight band",
        options=band_options,
        default=band_options,
        key="v2_band",
        help="Low <4 hrs/day | Partial 4-6 hrs/day | Full 6+ hrs/day",
    )

    plant_options = plants_p.sort_values("plant_name")["plant_name"].tolist()
    sel_plants = st.sidebar.multiselect(
        "Plant / crop",
        options=plant_options,
        default=plant_options,
        key="v2_plant",
    )

    season_options = sorted(
        set(log_p["season"].dropna().unique())
        | {s for lst in plants_p["ideal_seasons_list"] for s in lst}
    )
    sel_seasons = st.sidebar.multiselect(
        "Season",
        options=season_options,
        default=season_options,
        key="v2_season",
    )

    event_options_raw = sorted(log_p["event_type"].dropna().unique().tolist())
    event_options = [_event_display_label(e) for e in event_options_raw]
    display_to_raw = {_event_display_label(e): e for e in event_options_raw}
    sel_event_labels = st.sidebar.multiselect(
        "Care Activity",
        options=event_options,
        default=event_options,
        key="v2_event",
    )
    sel_events = [display_to_raw[l] for l in sel_event_labels]

    st.sidebar.markdown("---")
    st.sidebar.caption(f"Zones: {len(zones)} | Plants: {len(plants)} | Log events: {len(log)}")

    if st.sidebar.button("Reset filters", key="v2_reset"):
        for key in ["v2_band", "v2_zone", "v2_plant", "v2_season", "v2_event"]:
            st.session_state.pop(key, None)
        st.rerun()

    return {
        "zones": sel_zones,
        "bands": sel_bands,
        "plants": sel_plants,
        "seasons": sel_seasons,
        "events": sel_events,
    }


# ---------------------------------------------------------------------------
# Static layout diagram (Req 2.1.11)
# ---------------------------------------------------------------------------

def build_layout_diagram(
    length_ft: float,
    width_ft: float,
    sides: dict,
    top_cover: str,
    rain_exposure: str,
    walkway_ft: float = 1.5,
    container_cols: int = 2,
) -> go.Figure:
    """Render a static garden layout diagram with Plotly shapes.

    Shows the garden rectangle with dimensions, N/S/E/W side labels, top cover
    / rain note, a walkway / access path, container arrangement, and plant
    placement markers.
    """
    fig = go.Figure()

    # Garden boundary rectangle.
    fig.add_shape(
        type="rect",
        x0=0, y0=0, x1=length_ft, y1=width_ft,
        line=dict(color="#2E8B57", width=3),
        fillcolor="rgba(46, 139, 87, 0.08)",
    )

    # Walkway / access path along the bottom edge.
    fig.add_shape(
        type="rect",
        x0=0, y0=0, x1=length_ft, y1=walkway_ft,
        line=dict(color="#8B7355", width=1, dash="dot"),
        fillcolor="rgba(139, 115, 85, 0.25)",
    )

    # Side labels (North top, South bottom, West left, East right).
    fig.add_annotation(x=length_ft / 2, y=width_ft + 0.6, text=f"North: {sides.get('north','')}",
                       showarrow=False, font=dict(size=11, color="#1F4E2D"))
    fig.add_annotation(x=length_ft / 2, y=-0.9, text=f"South: {sides.get('south','')}",
                       showarrow=False, font=dict(size=11, color="#1F4E2D"))
    fig.add_annotation(x=-0.6, y=width_ft / 2, text=f"West: {sides.get('west','')}",
                       showarrow=False, font=dict(size=11, color="#1F4E2D"), textangle=270)
    fig.add_annotation(x=length_ft + 0.9, y=width_ft / 2, text=f"East: {sides.get('east','')}",
                       showarrow=False, font=dict(size=11, color="#1F4E2D"), textangle=90)

    # Dimension labels.
    fig.add_annotation(x=length_ft / 2, y=width_ft / 2,
                       text=f"{length_ft:g} ft × {width_ft:g} ft",
                       showarrow=False, font=dict(size=13, color="#2E8B57", family="Arial Black"))
    fig.add_annotation(x=length_ft / 2, y=walkway_ft / 2,
                       text=f"Walkway / access path ({walkway_ft:g} ft)",
                       showarrow=False, font=dict(size=10, color="#8B7355"))

    # Top cover / rain note at top-right inside.
    fig.add_annotation(x=length_ft - 0.5, y=width_ft - 0.6,
                       text=f"Cover: {top_cover} | Rain: {rain_exposure}",
                       showarrow=False, font=dict(size=10, color="#B22222"),
                       xanchor="right")

    # Container arrangement markers (simple grid within planting area).
    plant_y = width_ft - walkway_ft - 1.0
    col_w = (length_ft - 1.0) / max(container_cols, 1)
    for c in range(container_cols):
        cx = 0.5 + c * col_w + col_w / 2
        fig.add_shape(
            type="circle", x0=cx - 0.45, y0=plant_y - 0.45,
            x1=cx + 0.45, y1=plant_y + 0.45,
            line=dict(color="#F0A202", width=2),
            fillcolor="rgba(240, 162, 2, 0.2)",
        )
        fig.add_annotation(x=cx, y=plant_y, text="Pot", showarrow=False,
                           font=dict(size=9, color="#B8860B"))

    fig.update_xaxes(range=[-2, length_ft + 2], showgrid=False, zeroline=False,
                     showticklabels=False, title_text="Length (ft)")
    fig.update_yaxes(range=[-2, width_ft + 2], showgrid=False, zeroline=False,
                     showticklabels=False, scaleanchor="x", title_text="Width (ft)")
    fig.update_layout(
        title="Garden layout diagram (static)",
        width=700, height=520,
        margin=dict(l=60, r=60, t=60, b=60),
        plot_bgcolor="white",
    )
    return fig


# ---------------------------------------------------------------------------
# Tab 1: Garden Layout & Setup Overview
# ---------------------------------------------------------------------------

def estimate_budgets(area_sqft: float, container_count: int) -> dict:
    """Rule-driven start and maintenance budget estimates (Req 2.1.10).

    Values are indicative Week 1 estimates in local currency (₹).
    """
    pot_cost = 180  # per container/pot
    soil_cost = 90  # per container fill
    seedling_cost = 35  # per plant
    tool_cost = 450  # one-time basic tools

    start_budget = (
        container_count * pot_cost
        + container_count * soil_cost
        + container_count * seedling_cost
        + tool_cost
    )
    # Monthly maintenance: manure + neem oil + water top-up.
    monthly_manure = 60 * (container_count / 4)
    monthly_neem = 40
    monthly_water = 30 * (area_sqft / 50)
    monthly_maintenance = monthly_manure + monthly_neem + monthly_water
    yearly_maintenance = monthly_maintenance * 12

    return {
        "start": start_budget,
        "monthly_maintenance": monthly_maintenance,
        "yearly_maintenance": yearly_maintenance,
        "assumptions": (
            f"Assumes ~{container_count} containers at ₹{pot_cost} pot + "
            f"₹{soil_cost} soil + ₹{seedling_cost} seedlings each, plus ₹{tool_cost} "
            "basic tools. Maintenance assumes organic manure, neem-oil spray and "
            "water top-ups."
        ),
    }

def render_empty_state(title: str, message: str, suggestion: str | None = None) -> None:
    """Show a clear, informative empty-state when filters match no rows."""
    body = f"## {title}\n\n{message}"
    if suggestion:
        body += f"\n\n💡 {suggestion}"
    st.warning(body)

def render_tab_overview(
    inputs: dict,
    zones: pd.DataFrame,
    plants: pd.DataFrame,
    filters: dict,
) -> None:
    """Tab 1: Garden Layout & Setup Overview (Req 2.1.1, 2.1.11 static diagram)."""
    st.header("📐 Garden Layout & Setup Overview")

    zones_f = prepare_zones(zones)
    if filters["zones"]:
        zones_f = zones_f[zones_f["zone_id"].isin(filters["zones"])]

    if zones_f.empty:
        render_empty_state(
            "No zones match your filters",
            "Adjust the global sidebar filters to reveal at least one zone.",
        )
        return

    # ---- Req 2.1.1: tailored setup choices based on user inputs ----
    st.subheader("🧭 Tailored setup choices")
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"- **Space:** {inputs['length_ft']:g} ft × {inputs['width_ft']:g} ft "
                    f"= **{inputs['area_sqft']:g} {UNIT_AREA}**")
        st.markdown(f"- **Sunlight:** {inputs['sunlight_hours']} {UNIT_SUN} "
                    f"({inputs['sunlight_band']})")
        st.markdown(f"- **Region / season:** {inputs['region']} — {inputs['season']}")
    with col_b:
        st.markdown(f"- **Sides:** N: {inputs['side_north']} | S: {inputs['side_south']} | "
                    f"E: {inputs['side_east']} | W: {inputs['side_west']}")
        st.markdown(f"- **Cover / rain:** {inputs['top_cover']} / {inputs['rain_exposure']}")
        st.markdown(f"- **Preference:** {inputs['notes']}")

    # ---- Req 2.1.11: static layout diagram ----
    st.subheader("🗺️ Garden layout diagram")
    sides = {
        "north": inputs["side_north"],
        "south": inputs["side_south"],
        "east": inputs["side_east"],
        "west": inputs["side_west"],
    }
    fig = build_layout_diagram(
        inputs["length_ft"], inputs["width_ft"], sides,
        inputs["top_cover"], inputs["rain_exposure"],
    )
    st.plotly_chart(fig, use_container_width=True)

    # ---- Req 2.1.7, 2.1.8, 2.1.9.4, 2.1.10: one-liner details below diagram ----
    st.subheader("📋 Setup & care details (not shown in diagram)")

    # Container count suggestion: one pot per ~4 sq ft of plantable area.
    plantable_area = inputs["area_sqft"] * 0.6
    suggested_pots = max(1, int(plantable_area // 4))
    water_method = WATERING_METHOD_OPTIONS[0]
    water_freq = "Every 2 days (adjust in monsoon)"
    manure_freq = "Once every 3-4 weeks"
    budgets = estimate_budgets(inputs["area_sqft"], suggested_pots)

    # Last / next spray date (Req 2.1.9.4): compute from today's date.
    import datetime
    today = datetime.date.today()
    next_spray = today + datetime.timedelta(days=14)

    detail_col1, detail_col2 = st.columns(2)
    with detail_col1:
        st.markdown(f"- **Watering method & frequency:** {water_method} — {water_freq} "
                    f"(Req 2.1.7)")
        st.markdown(f"- **Manure frequency:** {manure_freq} (Req 2.1.8)")
        st.markdown(f"- **Last pesticide spray:** Not yet logged — log first spray in Tracker tab")
    with detail_col2:
        st.markdown(f"- **Next scheduled spray:** {next_spray.strftime('%d %b %Y')} "
                    f"(approx. 14 days from today) (Req 2.1.9.4)")
        st.markdown(f"- **Estimated start budget:** ₹{budgets['start']:,.0f} "
                    f"(Req 2.1.10)")
        st.markdown(f"- **Estimated yearly maintenance:** ₹{budgets['yearly_maintenance']:,.0f} "
                    f"(~₹{budgets['monthly_maintenance']:,.0f}/mo) (Req 2.1.10)")

    st.info(
        f"🌿 **Key note:** {inputs['notes']} "
        f"Suggested container count: {suggested_pots} pots across "
        f"{plantable_area:g} {UNIT_AREA} plantable area."
    )

    with st.expander("💰 Budget assumptions"):
        st.caption(budgets["assumptions"])


# ---------------------------------------------------------------------------
# Tab 2: Setup, Soil, Containers & Starter Plant Matcher
# ---------------------------------------------------------------------------

CONTAINER_OPTION_A = {
    "name": "Option A — Single pots (flexible)",
    "desc": "One plant per pot. Easy to move, ideal for balconies and terraces.",
    "container_type": "Grow bag / HDPE pot",
    "pots_per_plant": 1,
    "procurement": "Local nursery / online garden store — ₹150–₹220 per 12–14 in pot.",
}
CONTAINER_OPTION_B = {
    "name": "Option B — Multi-plant containers (space-efficient)",
    "desc": "2–3 compatible plants in one large container. Good for herbs + leafy greens.",
    "container_type": "Large planter box / trough",
    "pots_per_plant": 0.4,
    "procurement": "Local hardware / nursery — ₹600–₹900 per 3 ft trough.",
}
CONTAINER_OPTION_C = {
    "name": "Option C — Tiered stand (vertical, basement/semi-open)",
    "desc": "Stacked pots on a stand. Best for low-light corners and walkways.",
    "container_type": "Tiered plastic stand + planters",
    "pots_per_plant": 0.5,
    "procurement": "Online / home store — ₹1,200–₹2,000 per 3-tier stand.",
}

def render_tab_matcher(
    inputs: dict,
    zones: pd.DataFrame,
    plants: pd.DataFrame,
    filters: dict,
) -> None:
    """Tab 2: Setup, Soil, Containers & Starter Plant Matcher (Req 2.1.2 - 2.1.10)."""
    st.header("🪴 Setup, Soil, Containers & Starter Plant Matcher")

    plants_p = prepare_plants(plants)
    if filters["plants"]:
        plants_p = plants_p[plants_p["plant_name"].isin(filters["plants"])]
    if filters["seasons"]:
        plants_p = plants_p[
            plants_p["ideal_seasons_list"].apply(
                lambda lst: any(s in lst for s in filters["seasons"])
            )
        ]

    matched = filter_plants_by_inputs(
        plants_p,
        inputs["sunlight_hours"],
        inputs["area_sqft"],
        12,
        inputs["selected_categories"],
        inputs["season"],
    )

    st.subheader("📦 Layout & container options (Req 2.1.2)")
    opt_cols = st.columns(3)
    for i, opt in enumerate([CONTAINER_OPTION_A, CONTAINER_OPTION_B, CONTAINER_OPTION_C]):
        with opt_cols[i]:
            st.markdown(f"**{opt['name']}**")
            st.caption(opt["desc"])
            st.markdown(f"Container: {opt['container_type']}")
            st.markdown(f"Procurement: {opt['procurement']}")

    suggested_pots = max(1, int((inputs["area_sqft"] * 0.6) // 4))
    st.caption(
        f"Suggested container count for your space: **{suggested_pots} pots** "
        f"(≈1 pot per 4 {UNIT_AREA} plantable area, leaving a walkway/access path)."
    )

    st.subheader("🌿 Plant placement & support (Req 2.1.3)")
    st.markdown(
        "- Place **sun-loving fruiting veggies** (Cherry Tomato, Brinjal) on the south-facing side "
        "where sunlight is strongest.\n"
        "- Place **leafy greens & herbs** (Spinach/Palak, Mint, Coriander) toward partial-shade edges "
        "or the north side.\n"
        "- Keep the walkway/access path clear (≈1.5 ft) along one edge."
    )
    trellis_plants = [p for p in matched["plant_name"].tolist() if needs_trellis(p)]
    if trellis_plants:
        st.markdown(
            f"🪄 **Needs trellis / support:** {', '.join(trellis_plants)} "
            "(use bamboo stakes or a small trellis)."
        )
    else:
        st.markdown("No trellis-dependent plants in the current match set.")

    st.subheader("🗓️ Suitable planting seasons (Req 2.1.4)")
    if matched.empty:
        render_empty_state(
            "No matching plants",
            "No catalog plant fits your current sunlight, space, depth, category and season inputs.",
            "Try a different season, broaden plant preferences, or add grow lights for low-light areas.",
        )
        return

    st.dataframe(
        matched[["plant_name", "ideal_seasons", "days_to_harvest"]]
        .rename(columns={
            "plant_name": "Plant",
            "ideal_seasons": "Planting season",
            "days_to_harvest": "Days to harvest (days)",
        }),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("🤝 Companion plants (Req 2.1.5)")
    for _, plant in matched.iterrows():
        companions = plant["companion_list"]
        comp_text = ", ".join(companions) if companions else "None listed"
        st.markdown(f"- **{plant['plant_name']}:** grows well with {comp_text}.")

    st.subheader("🏞️ Recommended soil mix (Req 2.1.6)")
    soil_examples = matched["recommended_soil_mix"].dropna().unique()[:3]
    for mix in soil_examples:
        st.markdown(f"- {mix}")
    st.caption(
        "Sourcing: Coco-peat, compost and garden soil from local nurseries; "
        "neem cake and perlite from garden/agri supply stores (CSV/static notes)."
    )

    st.subheader("💧 Watering needs (Req 2.1.7)")
    wm = st.selectbox("Watering method", WATERING_METHOD_OPTIONS, index=0, key="matcher_water")
    for _, plant in matched.iterrows():
        st.markdown(
            f"- **{plant['plant_name']}:** {plant['watering_interval_days']} days interval, "
            f"{plant['water_need_level']} water need — {wm}."
        )

    st.subheader("💩 Manure frequency (Req 2.1.8)")
    st.markdown("- Add organic manure (vermicompost / cow dung compost) once every 3–4 weeks.")
    st.markdown("- Top-dress lightly after each harvest round for leafy greens.")

    st.subheader("🐛 Pest spray plan (Req 2.1.9)")
    for _, plant in matched.iterrows():
        pests = everyday_pest_label(plant["common_pests"])
        remedy = plant["organic_remedy"]
        st.markdown(
            f"- **{plant['plant_name']}:** target pests — {pests}; "
            f"organic remedy — {remedy}; spray every 10–14 days or on first sight of pests."
        )
    st.markdown(
        "**Organic vs inorganic:** Prefer neem-oil spray, garlic-chili spray, and sticky traps "
        "(organic). Use inorganic only as a last resort and follow label instructions."
    )
    st.caption(
        "Procurement / price notes: Neem oil ₹180–₹250 per litre; yellow sticky traps "
        "₹40–₹60 per pack (local agri store / online)."
    )

    import datetime
    today = datetime.date.today()
    next_spray = today + datetime.timedelta(days=14)
    st.markdown(
        f"- **Last spray date:** Not yet logged (log in Tracker tab). "
        f"**Next scheduled spray:** {next_spray.strftime('%d %b %Y')} (≈14 days)."
    )

    st.subheader("💰 Estimated budget (Req 2.1.10)")
    budgets = estimate_budgets(inputs["area_sqft"], suggested_pots)
    bc1, bc2, bc3 = st.columns(3)
    bc1.metric("Start budget (₹)", f"{budgets['start']:,.0f}")
    bc2.metric("Monthly maintenance (₹)", f"{budgets['monthly_maintenance']:,.0f}")
    bc3.metric("Yearly maintenance (₹)", f"{budgets['yearly_maintenance']:,.0f}")
    st.caption(budgets["assumptions"])


# ---------------------------------------------------------------------------
# Tab 3: Care, Pest & Harvest Tracker
# ---------------------------------------------------------------------------

HARSH_WEATHER = {
    "Severe summer": (
        "Water early morning or late evening; mulch heavily to retain moisture; "
        "use shade cloth for leafy greens; avoid fertilizing during heatwaves."
    ),
    "Heavy rain": (
        "Ensure pots have drainage holes; raise containers on risers; "
        "cover young seedlings; avoid watering during/after heavy rain."
    ),
    "Winter": (
        "Water less frequently (soil stays moist longer); protect tender herbs "
        "from cold winds; move pots to sunnier spots if possible."
    ),
}

SUCCESSION_GUIDE = {
    "Spinach/Palak": "Sow a new patch every 2–3 days for a steady cut-and-come-again supply.",
    "Coriander": "Sow small batches every 7–10 days to avoid a single glut.",
    "Lettuce": "Start a new tray every week for continuous leaves.",
}

def render_tab_tracker(log: pd.DataFrame, plants: pd.DataFrame) -> None:
    """Tab 3: Care, Pest & Harvest Tracker (Req 2.1.9.4, 2.2.1 - 2.2.5)."""
    st.header("📒 Care, Pest & Harvest Tracker")

    log_p = prepare_log(log)
    plants_p = prepare_plants(plants)

    # ---- Req 2.2.1: harsh weather guidance ----
    st.subheader("🌤️ Harsh weather guidance (Req 2.2.1)")
    for condition, advice in HARSH_WEATHER.items():
        st.markdown(f"- **{condition}:** {advice}")

    # ---- Req 2.2.2: mulching guidance ----
    st.subheader("🌾 Mulching guidance (Req 2.2.2)")
    st.markdown(
        "Apply a 1–2 inch layer of dry leaves, straw, or cocopeat around plants "
        "to retain soil moisture, suppress weeds, and keep roots cool. "
        "Refresh mulch every 4–6 weeks."
    )

    # ---- Req 2.1.9.4: last / next spray date ----
    import datetime
    today = datetime.date.today()
    next_spray = today + datetime.timedelta(days=14)
    st.subheader("🌿 Pesticide spray dates (Req 2.1.9.4)")
    sc1, sc2 = st.columns(2)
    sc1.metric("Last spray date", "Not yet logged", help="Log a pest_check event in the table below.")
    sc2.metric("Next scheduled spray", next_spray.strftime("%d %b %Y"), help="≈14 days from today.")

    st.markdown("---")

    # ---- Req 2.2.3: harvest timing + succession intervals ----
    st.subheader("🍅 Harvest timing & staggered planting (Req 2.2.3)")
    st.markdown("Typical harvest windows from the catalog:")
    harvest_df = plants_p[["plant_name", "days_to_harvest"]].copy()
    harvest_df.columns = ["Plant", "Days to harvest (days)"]
    st.dataframe(harvest_df.sort_values("Days to harvest (days)"), use_container_width=True, hide_index=True)

    st.markdown("**Succession planting (steady supply):**")
    for plant, guide in SUCCESSION_GUIDE.items():
        st.markdown(f"- {plant}: {guide}")

    # ---- Req 2.2.4: 1-year garden & soil rejuvenation ideas ----
    st.subheader("♻️ 1-year garden & soil rejuvenation ideas (Req 2.2.4)")
    st.markdown(
        "- **Months 1–3:** Grow leafy greens + herbs; add vermicompost monthly.\n"
        "- **Months 4–6:** Fruiting veggies (tomato, brinjal); stake/trellis; neem-oil spray fortnightly.\n"
        "- **Months 7–9:** Rest beds with marigold (pest repellent) + light mulching.\n"
        "- **Months 10–12:** Soil rejuvenation — grow beans (fixes nitrogen), add cow-dung compost, "
        "then prepare for next season."
    )

    # ---- Req 2.2.5: crop rotation + next-season planning (everyday names) ----
    st.subheader("🔄 Crop rotation & next-season plan (Req 2.2.5)")
    st.markdown(
        "- Avoid growing the same crop family back-to-back in the same pot.\n"
        "- Example rotation: **Tomato → Spinach/Palak → Beans → Marigold → Tomato**.\n"
        "- After heavy feeders (tomato/brinjal), plant light feeders (spinach/herbs) next."
    )

    # ---- Searchable/filterable log table with units ----
    st.subheader("📋 Garden Care, Spray & Harvest Log (Req 2.1.9.4, Req 2.2.3, Req 2.2.5)")
    st.caption(f"Units: water = {UNIT_WATER}, yield = {UNIT_YIELD}.")
    search = st.text_input("Search plant, action, pests, or notes").strip().lower()
    disp = log_p.copy()
    if search:
        mask = disp.astype(str).apply(
            lambda col: col.str.lower().str.contains(search, na=False)
        ).any(axis=1)
        disp = disp[mask]

    show_cols = [
        "date", "zone_id", "plant_name", "season", "event_type",
        "water_liters", "pest_issue", "yield_grams", "action_taken", "notes",
    ]
    if disp.empty:
        render_empty_state(
            "No events match your search",
            "Try a different search term or loosen the sidebar filters.",
        )
    else:
        st.caption(f"{len(disp)} event(s) listed below.")
        st.dataframe(
            disp[show_cols].sort_values("date", ascending=False),
            use_container_width=True,
            hide_index=True,
            column_config={
                "date": st.column_config.DateColumn("Date"),
                "water_liters": st.column_config.NumberColumn(
                    f"Water ({UNIT_WATER})", format="%.1f"
                ),
                "yield_grams": st.column_config.NumberColumn(
                    f"Yield ({UNIT_YIELD})", format="%d"
                ),
            },
        )


# ---------------------------------------------------------------------------
# EXTENSION HOOKS: RAG / tool-calling agents / local models
# ---------------------------------------------------------------------------
#
# The hooks below are intentional, well-documented placeholders. Wire them
# into the tabs above when you are ready to add AI capabilities:
#
#   1. RAG over garden knowledge:
#        def rag_gardening_answer(query: str, context_df: pd.DataFrame) -> str
#           -> retrieve relevant rows from plant_catalog / care log, build a
#              prompt, and ask a local or remote LLM. Use in Tab 2 to answer
#              "why this plant?" or "what soil mix?" questions.
#
#   2. Tool-calling agent:
#        def agentic_garden_planner(inputs: dict, plants: pd.DataFrame) -> dict
#           -> an LLM agent that calls these helpers as tools
#              (filter_plants_by_inputs, estimate_budgets, build_layout_diagram)
#              and returns a reasoned garden plan.
#
#   3. Local model:
#        def local_harvest_predict(plant: str, history: pd.DataFrame) -> str
#           -> a scikit-learn / transformers model trained on
#              care_and_rotation_log.csv to predict harvest timing.
#
# All three hooks receive pure pandas inputs and return plain Python objects,
# so they can be swapped in without touching the UI layout code.


def main() -> None:
    """App entry point: load data, render inputs + sidebar filters, run tabs."""
    st.set_page_config(page_title="Home Garden Planner — Week 1", layout="wide")
    st.title(APP_TITLE)
    st.caption(
        "Week 1 Home Garden Planner — backed by data/garden_zones.csv, "
        "data/plant_catalog.csv and data/care_and_rotation_log.csv. "
        "Vision uploads, live weather/price APIs, notifications and animated "
        "image generation are deferred to later cohort weeks."
    )

    zones = load_zones()
    plants = load_plants()
    log = load_log()

    # Week 1 user inputs (Req 1.2 - 1.8). Garden zone filter appears right
    # after the "Your Garden Inputs (Week 1)" header.
    inputs, sel_zones = render_week1_inputs(zones)

    # Sidebar filters (everyday nomenclature, consistent across tabs).
    filters = render_sidebar_filters(zones, plants, log, sel_zones=sel_zones)

    # Apply zone/band/plant/season/event filters to plants for matching tabs.
    plants_f = prepare_plants(plants)
    if filters["plants"]:
        plants_f = plants_f[plants_f["plant_name"].isin(filters["plants"])]
    if filters["seasons"]:
        plants_f = plants_f[
            plants_f["ideal_seasons_list"].apply(
                lambda lst: any(s in lst for s in filters["seasons"])
            )
        ]

    tabs = st.tabs([
        "📐 Garden Layout & Setup Overview",
        "🪴 Setup, Soil, Containers & Starter Plant Matcher",
        "📒 Care, Pest & Harvest Tracker",
    ])

    with tabs[0]:
        render_tab_overview(inputs, zones, plants_f, filters)
    with tabs[1]:
        render_tab_matcher(inputs, zones, plants_f, filters)
    with tabs[2]:
        render_tab_tracker(log, plants_f)


if __name__ == "__main__":
    main()

