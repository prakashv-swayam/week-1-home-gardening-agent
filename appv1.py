"""
Home Gardening Space, Setup & Lifecycle Planner
===============================================

A clean, modular Streamlit data application for planning a home gardening
space. It is backed by three CSV files in the ``data/`` folder:

- data/garden_zones.csv       : growing zones, area, sunlight, containers
- data/plant_catalog.csv      : plant catalog with soil, water & pest info
- data/care_and_rotation_log.csv : dated care / pest / harvest / rotation log

The app is intentionally split into small, well-commented helper functions so
it can later be extended with RAG, tool-calling agents, or local models (see
the ``# --- EXTENSION HOOKS ---`` section near the end of this file).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ---------------------------------------------------------------------------
# Constants & expected CSV schemas
# ---------------------------------------------------------------------------

APP_TITLE = "🌱 Home Gardening Space, Setup & Lifecycle Planner"

DATA_DIR = Path(__file__).resolve().parent / "data"
ZONES_FILE = DATA_DIR / "garden_zones.csv"
PLANTS_FILE = DATA_DIR / "plant_catalog.csv"
LOG_FILE = DATA_DIR / "care_and_rotation_log.csv"

# Expected column schema per CSV file. If a file is missing or is missing
# columns we return an empty DataFrame with this schema so downstream code
# never crashes on a missing key, and we surface st.error / st.warning
# messages instead of crashing.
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

# (label, inclusive_min_hrs, exclusive_max_hrs)
SUNLIGHT_BANDS = [
    ("Low (<4 hrs/day)", 0.0, 4.0),
    ("Partial (4-6 hrs/day)", 4.0, 6.0),
    ("Full (6+ hrs/day)", 6.0, float("inf")),
]

# Friendly unit labels used consistently in charts, metrics and tables.
UNIT_AREA = "sq ft"
UNIT_SUN = "hrs/day"
UNIT_DEPTH = "inches"
UNIT_WATER = "liters"
UNIT_YIELD = "grams"
UNIT_DAYS = "days"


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
# Global filters (applied identically to every tab)
# ---------------------------------------------------------------------------

def filter_universes(zones: pd.DataFrame, plants: pd.DataFrame, log: pd.DataFrame):
    """Derive the sidebar filter option lists from the loaded data."""
    zones_prepped = prepare_zones(zones)
    plants_prepped = prepare_plants(plants)
    log_prepped = prepare_log(log)

    season_options = sorted(
        set(log_prepped["season"].dropna().unique())
        | {s for lst in plants_prepped["ideal_seasons_list"] for s in lst}
    )
    family_options = sorted(
        set(zones_prepped["current_crop_family"].dropna().unique())
        | set(plants_prepped["crop_family"].dropna().unique())
        | set(log_prepped["crop_family"].dropna().unique())
    )
    event_options = sorted(log_prepped["event_type"].dropna().unique().tolist())
    band_options = [label for label, _, _ in SUNLIGHT_BANDS]
    zone_options = zones_prepped.sort_values("zone_name")["zone_id"].tolist()
    zone_label = dict(
        zip(
            zones_prepped["zone_id"],
            zones_prepped["zone_name"] + " (" + zones_prepped["zone_id"] + ")",
        )
    )
    return {
        "zones": zones_prepped,
        "plants": plants_prepped,
        "log": log_prepped,
        "zone_options": zone_options,
        "zone_label": zone_label,
        "band_options": band_options,
        "family_options": family_options,
        "season_options": season_options,
        "event_options": event_options,
    }


def apply_global_filters(
    zones: pd.DataFrame,
    plants: pd.DataFrame,
    log: pd.DataFrame,
    sel_zones: list[str],
    sel_bands: list[str],
    sel_families: list[str],
    sel_seasons: list[str],
    sel_events: list[str],
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Apply the same sidebar selections to all three datasets.

    Zone, sunlight band and crop family filter the zones (and therefore the
    plants matched to those zones). Season filters plants (ideal seasons) and
    the log. Event type filters the log only.
    """
    zones_f = zones.copy()
    if sel_zones:
        zones_f = zones_f[zones_f["zone_id"].isin(sel_zones)]
    if sel_bands:
        zones_f = zones_f[zones_f["sunlight_band"].isin(sel_bands)]
    if sel_families:
        zones_f = zones_f[zones_f["current_crop_family"].isin(sel_families)]

    plants_f = plants.copy()
    if sel_families:
        plants_f = plants_f[plants_f["crop_family"].isin(sel_families)]
    if sel_seasons:
        mask = plants_f["ideal_seasons_list"].apply(
            lambda lst: any(s in lst for s in sel_seasons)
        )
        plants_f = plants_f[mask]

    log_f = log.copy()
    if sel_zones:
        log_f = log_f[log_f["zone_id"].isin(sel_zones)]
    if sel_seasons:
        log_f = log_f[log_f["season"].isin(sel_seasons)]
    if sel_events:
        log_f = log_f[log_f["event_type"].isin(sel_events)]

    return zones_f, plants_f, log_f


# ---------------------------------------------------------------------------
# UI helpers: empty states and KPI cards
# ---------------------------------------------------------------------------

def render_empty_state(title: str, message: str, suggestion: str | None = None) -> None:
    """Show a clear, informative empty-state when filters match no rows."""
    body = f"## {title}\n\n{message}"
    if suggestion:
        body += f"\n\n💡 {suggestion}"
    st.warning(body)


def kpi_card(label: str, value: Any, caption: str | None = None) -> None:
    """Render one metric card with an optional caption/help text."""
    st.metric(label=label, value=value, help=caption)


# ---------------------------------------------------------------------------
# Chart builders
# ---------------------------------------------------------------------------

def build_sunlight_vs_requirement_chart(zones_f: pd.DataFrame, plants: pd.DataFrame):
    """Grouped bar: zone sunlight available vs. current crop min requirement."""
    merged = zones_f.merge(
        plants[["plant_name", "min_sun_hours", "max_sun_hours"]],
        left_on="current_crop",
        right_on="plant_name",
        how="left",
    )
    merged["min_sun_hours"] = merged["min_sun_hours"].fillna(0)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name=f"Zone sunlight available ({UNIT_SUN})",
            x=merged["zone_name"],
            y=merged["sunlight_hours"],
            marker_color="#2E8B57",
            hovertemplate="%{x}: %{y} " + UNIT_SUN + "<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name=f"Planted crop minimum requirement ({UNIT_SUN})",
            x=merged["zone_name"],
            y=merged["min_sun_hours"],
            marker_color="#F0A202",
            hovertemplate="%{x}: %{y} " + UNIT_SUN + "<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="group",
        title="Zone Sunlight vs. Planted Crop Sunlight Requirement",
        xaxis_title="Zone",
        yaxis_title=f"Sunlight ({UNIT_SUN})",
        legend_title_text="",
        height=460,
        margin=dict(t=60, b=50, l=60, r=20),
    )
    fig.update_yaxes(range=[0, None])
    return fig


def build_space_container_chart(zones_f: pd.DataFrame):
    """Two-panel breakdown: area by zone (colored by space type) and containers."""
    space_colors = {
        "Balcony": "#2E8B57",
        "Terrace": "#F0A202",
        "Basement (Semi-Open)": "#6A5ACD",
    }
    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            f"Growing Area by Zone ({UNIT_AREA})",
            "Container Count by Zone",
        ),
        horizontal_spacing=0.12,
    )
    fig.add_trace(
        go.Bar(
            x=zones_f["zone_name"],
            y=zones_f["area_sqft"],
            marker_color=zones_f["space_type"].map(space_colors).fillna("#888888"),
            text=zones_f["space_type"],
            hovertemplate=(
                "%{x}<br>Space type: %{text}<br>Area: %{y} " + UNIT_AREA + "<extra></extra>"
            ),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=zones_f["zone_name"],
            y=zones_f["container_count"],
            marker_color="#4A90E2",
            text=zones_f["container_type"],
            hovertemplate="%{x}<br>Container type: %{text}<br>Containers: %{y}<extra></extra>",
        ),
        row=1,
        col=2,
    )
    fig.update_xaxes(tickangle=-30)
    fig.update_yaxes(title_text=f"Area ({UNIT_AREA})", row=1, col=1)
    fig.update_yaxes(title_text="Container count", row=1, col=2)
    fig.update_layout(
        title="Space & Container Breakdown by Zone",
        showlegend=False,
        height=460,
        margin=dict(t=80, b=80, l=60, r=20),
    )
    return fig


def build_activity_chart(log_f: pd.DataFrame):
    """Daily event counts stacked by event type (care / watering / harvest)."""
    if log_f.empty:
        return None
    daily = (
        log_f.groupby(["date", "event_type"])
        .size()
        .reset_index(name="event_count")
        .sort_values("date")
    )
    fig = px.bar(
        daily,
        x="date",
        y="event_count",
        color="event_type",
        title="Care / Watering / Harvest Activity Over Time",
        labels={
            "date": "Date",
            "event_count": "Number of events",
            "event_type": "Event type",
        },
    )
    fig.update_layout(height=420, margin=dict(t=60, b=50, l=60, r=20))
    return fig


def build_water_yield_chart(log_f: pd.DataFrame):
    """Daily water (liters) and harvest yield (grams) over time."""
    if log_f.empty:
        return None
    agg = (
        log_f.groupby("date", as_index=False)
        .agg(water_liters=("water_liters", "sum"), yield_grams=("yield_grams", "sum"))
        .sort_values("date")
    )
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=agg["date"],
            y=agg["water_liters"],
            name=f"Water ({UNIT_WATER})",
            mode="lines+markers",
            line=dict(color="#2E8B57", width=2),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=agg["date"],
            y=agg["yield_grams"],
            name=f"Yield ({UNIT_YIELD})",
            marker_color="#F0A202",
            opacity=0.7,
        ),
        secondary_y=True,
    )
    fig.update_xaxes(title_text="Date")
    fig.update_yaxes(title_text=f"Water ({UNIT_WATER})", secondary_y=False)
    fig.update_yaxes(title_text=f"Yield ({UNIT_YIELD})", secondary_y=True)
    fig.update_layout(
        title=f"Watering ({UNIT_WATER}) & Harvest Yield ({UNIT_YIELD}) Over Time",
        height=420,
        margin=dict(t=60, b=50, l=60, r=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def build_pest_summary_chart(log_f: pd.DataFrame):
    """Horizontal bar chart of pest incidence counts."""
    if log_f.empty:
        return None
    pests = log_f[
        log_f["pest_issue"].notna()
        & (log_f["pest_issue"].str.strip().str.lower() != "none")
        & (log_f["pest_issue"].str.strip() != "")
    ]
    if pests.empty:
        return None
    counts = pests["pest_issue"].value_counts().reset_index()
    counts.columns = ["pest_issue", "incidents"]
    fig = px.bar(
        counts.sort_values("incidents"),
        x="incidents",
        y="pest_issue",
        orientation="h",
        title="Pest Incidence Summary",
        labels={"incidents": "Number of incidents", "pest_issue": "Pest"},
    )
    fig.update_layout(height=400, margin=dict(t=60, b=50, l=120, r=20))
    return fig


# ---------------------------------------------------------------------------
# Tab 2: Setup, Soil & Starter Plant Matcher
# ---------------------------------------------------------------------------

def recommend_plants_for_zone(
    zone_row: pd.Series, plants_f: pd.DataFrame, season: str | None
) -> pd.DataFrame:
    """Recommend plants matching zone sunlight, pot depth, space and season.

    Matching rules:
      * zone sunlight_hours within [min_sun_hours, max_sun_hours]
      * zone container_depth_in >= plant min_pot_depth_in
      * zone area_sqft >= plant min_space_sqft
      * selected season (if any) present in plant ideal_seasons
    """
    zone_sun = (
        float(zone_row["sunlight_hours"])
        if pd.notna(zone_row["sunlight_hours"])
        else 0.0
    )
    zone_depth = (
        float(zone_row["container_depth_in"])
        if pd.notna(zone_row["container_depth_in"])
        else 0.0
    )
    zone_area = (
        float(zone_row["area_sqft"]) if pd.notna(zone_row["area_sqft"]) else 0.0
    )

    matched = []
    for _, plant in plants_f.iterrows():
        seasons = plant["ideal_seasons_list"] or []
        if season and season not in seasons:
            continue
        if (
            plant["min_sun_hours"] <= zone_sun <= plant["max_sun_hours"]
            and plant["min_pot_depth_in"] <= zone_depth
            and plant["min_space_sqft"] <= zone_area
        ):
            matched.append(plant)
    if not matched:
        return pd.DataFrame(columns=plants_f.columns)
    return pd.DataFrame(matched)


def render_plant_card(plant: pd.Series) -> None:
    """Render one matched plant as a detail card with units."""
    with st.container(border=True):
        st.subheader(plant["plant_name"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Crop family", plant["crop_family"])
        c1.metric("Category", plant["category"])
        c2.metric(
            "Sun range",
            f"{plant['min_sun_hours']}–{plant['max_sun_hours']} " + UNIT_SUN,
        )
        c2.metric("Min pot depth", f"{plant['min_pot_depth_in']} " + UNIT_DEPTH)
        c3.metric("Days to harvest", f"{plant['days_to_harvest']} " + UNIT_DAYS)
        c3.metric(
            "Watering interval", f"{plant['watering_interval_days']} " + UNIT_DAYS
        )
        st.markdown(f"**Water need:** {plant['water_need_level']}")
        st.markdown(f"**Soil mix:** {plant['recommended_soil_mix']}")
        st.markdown(f"**Common pests:** {plant['common_pests']}")
        st.markdown(f"**Organic remedy:** {plant['organic_remedy']}")
        st.markdown(f"**Companion plants:** {plant['companion_plants']}")


# ---------------------------------------------------------------------------
# Tab 4: Crop Rotation & Next-Season Planner
# ---------------------------------------------------------------------------

def zone_crop_history(log_f: pd.DataFrame, zone_id: str) -> pd.DataFrame:
    """Prior crop history for a zone, newest first."""
    return log_f[log_f["zone_id"] == zone_id].sort_values("date", ascending=False)


def check_rotation_suitability(
    zone_row: pd.Series,
    proposed_plant: pd.Series,
    history: pd.DataFrame,
    current_plant: pd.Series | None,
) -> Tuple[bool, list[str], list[str]]:
    """Check whether a proposed next-season crop is a sound rotation.

    Flags (1) a repeat of the consecutive crop family and (2) a proposed
    family listed in the current crop's avoid_after_families.
    Returns (is_suitable, warnings, suggestions).
    """
    warnings: list[str] = []
    suggestions: list[str] = []
    current_family = zone_row["current_crop_family"]
    proposed_family = proposed_plant["crop_family"]

    # Consecutive-family repeat check against the most recently logged family.
    last_family = None
    if not history.empty:
        last_family = history.iloc[0]["crop_family"]
    if last_family and proposed_family == last_family:
        warnings.append(
            f"⚠️ Repeats consecutive crop family '{proposed_family}' "
            f"(last grown in this zone: {last_family}). Rotate to a different "
            f"family to break pest cycles and replenish soil."
        )
        suggestions.append(
            "Choose a plant from a different family (e.g. Fabaceae after "
            "Solanaceae) before returning to this family."
        )

    # avoid_after_families check on the current crop.
    if current_plant is not None:
        avoid = current_plant["avoid_after_families_list"] or []
        if proposed_family in avoid:
            warnings.append(
                f"⚠️ '{proposed_family}' is in the avoid-after list of the "
                f"current crop '{zone_row['current_crop']}' ({current_family})."
            )
            suggestions.append(
                "Pick a family not listed under avoid_after_families."
            )

    if not warnings:
        suggestions.append(
            f"✅ '{proposed_family}' is a suitable next-season rotation after "
            f"'{current_family}'."
        )
    return (len(warnings) == 0), warnings, suggestions


def render_rotation_blueprint(
    zone_row: pd.Series, proposed_plant: pd.Series
) -> None:
    """Render a structured next-season rotation & care blueprint."""
    st.markdown("### 🗺️ Next-Season Rotation & Care Blueprint")
    blueprint = {
        "Zone": f"{zone_row['zone_name']} ({zone_row['zone_id']})",
        "Space type": zone_row["space_type"],
        "Area": f"{zone_row['area_sqft']} {UNIT_AREA}",
        "Sunlight": f"{zone_row['sunlight_hours']} {UNIT_SUN}",
        "Current crop": f"{zone_row['current_crop']} ({zone_row['current_crop_family']})",
        "Proposed next-season crop": (
            f"{proposed_plant['plant_name']} ({proposed_plant['crop_family']})"
        ),
        "Category": proposed_plant["category"],
        "Target season": proposed_plant["ideal_seasons"] or "—",
        "Min pot depth": f"{proposed_plant['min_pot_depth_in']} {UNIT_DEPTH}",
        "Min space": f"{proposed_plant['min_space_sqft']} {UNIT_AREA}",
        "Days to harvest": f"{proposed_plant['days_to_harvest']} {UNIT_DAYS}",
        "Watering interval": f"{proposed_plant['watering_interval_days']} {UNIT_DAYS}",
        "Water need": proposed_plant["water_need_level"],
        "Soil mix": proposed_plant["recommended_soil_mix"],
        "Common pests": proposed_plant["common_pests"],
        "Organic remedy": proposed_plant["organic_remedy"],
        "Companion plants": proposed_plant["companion_plants"],
    }
    for key, val in blueprint.items():
        st.markdown(f"**{key}:** {val}")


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
#              "why this plant?" questions.
#
#   2. Tool-calling agent:
#        def agentic_plant_recommendation(zone: pd.Series, plants: pd.DataFrame) -> dict
#           -> an LLM agent that calls these helper functions as tools
#              (e.g. recommend_plants_for_zone, check_rotation_suitability)
#              and returns a reasoned recommendation.
#
#   3. Local model:
#        def local_rotation_predict(zone_id: str, history: pd.DataFrame) -> str
#           -> a scikit-learn / transformers model trained on
#              care_and_rotation_log.csv to predict the best next-season family.
#
# All three hooks receive pure pandas inputs and return plain Python objects,
# so they can be swapped in without touching the UI layout code.


# ---------------------------------------------------------------------------
# Tab renderers
# ---------------------------------------------------------------------------

def render_tab_overview(
    zones_f: pd.DataFrame, plants_f: pd.DataFrame, log_f: pd.DataFrame
) -> None:
    """Tab 1: Overview & Space/Sun Audit — KPIs and audit charts."""
    st.header("📊 Overview & Space/Sun Audit")

    if zones_f.empty:
        render_empty_state(
            "No zones match your filters",
            "Adjust the global sidebar filters (Zone, Sunlight Band, Crop Family).",
            "Try clearing filters or selecting a broader sunlight band.",
        )
        return

    total_zones = len(zones_f)
    total_area = float(zones_f["area_sqft"].sum())
    avg_sun = float(zones_f["sunlight_hours"].mean())
    total_containers = int(zones_f["container_count"].sum())
    logged_events = len(log_f)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Zones", total_zones)
    c2.metric(f"Total Area ({UNIT_AREA})", f"{total_area:g}")
    c3.metric(f"Avg Sunlight ({UNIT_SUN})", f"{avg_sun:.1f}")
    c4.metric("Total Containers", total_containers)
    c5.metric("Logged Events", logged_events)

    st.markdown("---")

    st.subheader("☀️ Zone Sunlight vs. Planted Crop Requirement")
    st.caption(
        "Compares each zone's available sunlight against its currently planted "
        "crop's minimum sunlight requirement. Green = zone supply, orange = crop "
        "minimum requirement."
    )
    fig_sun = build_sunlight_vs_requirement_chart(zones_f, plants_f)
    st.plotly_chart(fig_sun, use_container_width=True)

    st.subheader("🏡 Space & Container Breakdown by Zone")
    st.caption(
        "Left panel shows growing area by zone colored by space type "
        "(Balcony, Terrace, Basement (Semi-Open)); right panel shows container "
        "count by zone with container type on hover."
    )
    fig_space = build_space_container_chart(zones_f)
    st.plotly_chart(fig_space, use_container_width=True)

    with st.expander("📋 Zone detail table"):
        show_cols = [
            "zone_id", "zone_name", "space_type", "area_sqft", "sunlight_hours",
            "sunlight_band", "container_type", "container_count",
            "container_depth_in", "current_crop", "current_crop_family",
        ]
        st.dataframe(
            zones_f[show_cols].sort_values("zone_name"),
            use_container_width=True,
            hide_index=True,
            column_config={
                "area_sqft": st.column_config.NumberColumn(f"Area ({UNIT_AREA})"),
                "sunlight_hours": st.column_config.NumberColumn(
                    f"Sunlight ({UNIT_SUN})"
                ),
                "container_depth_in": st.column_config.NumberColumn(
                    f"Pot depth ({UNIT_DEPTH})"
                ),
            },
        )


def render_tab_matcher(
    zones_f: pd.DataFrame, plants_f: pd.DataFrame, matcher_season: str | None
) -> None:
    """Tab 2: Setup, Soil & Starter Plant Matcher."""
    st.header("🌿 Setup, Soil & Starter Plant Matcher")

    if zones_f.empty:
        render_empty_state(
            "No zones match your filters",
            "Adjust the global sidebar filters to reveal at least one zone.",
        )
        return

    col_sel, col_info = st.columns([1, 2])

    with col_sel:
        st.subheader("🔧 Select zone & season")
        zone_label_map = dict(
            zip(
                zones_f["zone_id"],
                zones_f["zone_name"] + " (" + zones_f["zone_id"] + ")",
            )
        )
        sel_zone_id = st.selectbox(
            "Zone",
            options=list(zone_label_map),
            format_func=lambda k: zone_label_map[k],
        )
        season_options = sorted(
            {s for lst in plants_f["ideal_seasons_list"] for s in lst}
        )
        sel_season_label = st.selectbox(
            "Target season",
            options=["Any"] + season_options,
            index=0
            if matcher_season is None
            else (season_options.index(matcher_season) + 1)
            if matcher_season in season_options
            else 0,
        )
        sel_season = None if sel_season_label == "Any" else sel_season_label

        zone_row = zones_f[zones_f["zone_id"] == sel_zone_id].iloc[0]
        st.markdown("**Zone snapshot**")
        st.markdown(f"- Space type: {zone_row['space_type']}")
        st.markdown(f"- Area: {zone_row['area_sqft']} {UNIT_AREA}")
        st.markdown(
            f"- Sunlight: {zone_row['sunlight_hours']} {UNIT_SUN} "
            f"({zone_row['sunlight_band']})"
        )
        st.markdown(
            f"- Container: {zone_row['container_type']} × "
            f"{int(zone_row['container_count'])}"
        )
        st.markdown(f"- Pot depth: {zone_row['container_depth_in']} {UNIT_DEPTH}")

    with col_info:
        st.subheader("Recommended starter plants")
        matches = recommend_plants_for_zone(zone_row, plants_f, sel_season)
        if matches.empty:
            render_empty_state(
                "No matching plants",
                (
                    f"No catalog plant fits this zone "
                    f"({zone_row['sunlight_hours']} {UNIT_SUN}, "
                    f"{zone_row['container_depth_in']} {UNIT_DEPTH}, "
                    f"{zone_row['area_sqft']} {UNIT_AREA})"
                    + (f" for season '{sel_season}'." if sel_season else ".")
                ),
                "Try a different zone or season, or add grow lights for "
                "low-light (<4 hrs/day) zones.",
            )
        else:
            st.caption(f"{len(matches)} plant(s) match this zone & season.")
            for _, plant in matches.iterrows():
                render_plant_card(plant)


def render_tab_tracker(log_f: pd.DataFrame) -> None:
    """Tab 3: Care, Pest & Harvest Tracker."""
    st.header("💧 Care, Pest & Harvest Tracker")

    if log_f.empty:
        render_empty_state(
            "No logged events match your filters",
            "Adjust the global sidebar filters (Zone, Season, Event Type).",
        )
        return

    st.subheader("📈 Activity Over Time")
    fig_act = build_activity_chart(log_f)
    if fig_act is not None:
        st.plotly_chart(fig_act, use_container_width=True)

    st.subheader(
        f"💧 Watering ({UNIT_WATER}) & Harvest Yield ({UNIT_YIELD}) Over Time"
    )
    fig_wy = build_water_yield_chart(log_f)
    if fig_wy is not None:
        st.plotly_chart(fig_wy, use_container_width=True)

    st.subheader("🐛 Pest Incidence Summary")
    fig_pest = build_pest_summary_chart(log_f)
    if fig_pest is not None:
        st.plotly_chart(fig_pest, use_container_width=True)
    else:
        st.info("No pest issues recorded in the current filter selection.")

    st.subheader("📋 Event Log (searchable & filterable)")
    st.caption(f"Units: water = {UNIT_WATER}, yield = {UNIT_YIELD}.")
    search = st.text_input("Search plant, action taken, or notes").strip().lower()
    disp = log_f.copy()
    if search:
        mask = disp.astype(str).apply(
            lambda col: col.str.lower().str.contains(search, na=False)
        ).any(axis=1)
        disp = disp[mask]

    show_cols = [
        "date", "zone_id", "plant_name", "crop_family", "season", "event_type",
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


def render_tab_rotation(
    zones_f: pd.DataFrame, plants_f: pd.DataFrame, log_f: pd.DataFrame,
    rotation_season: str | None,
) -> None:
    """Tab 4: Crop Rotation & Next-Season Planner."""
    st.header("🔄 Crop Rotation & Next-Season Planner")

    if zones_f.empty:
        render_empty_state(
            "No zones match your filters",
            "Adjust the global sidebar filters to reveal at least one zone.",
        )
        return

    st.subheader("🏷️ Select zone")
    zone_label_map = dict(
        zip(
            zones_f["zone_id"],
            zones_f["zone_name"] + " (" + zones_f["zone_id"] + ")",
        )
    )
    sel_zone_id = st.selectbox(
        "Zone",
        options=list(zone_label_map),
        format_func=lambda k: zone_label_map[k],
        key="rotation_zone",
    )
    zone_row = zones_f[zones_f["zone_id"] == sel_zone_id].iloc[0]

    st.subheader("📜 Current & prior crop family history")
    history = zone_crop_history(log_f, sel_zone_id)
    if history.empty:
        st.info("No rotation history logged for this zone yet.")
    else:
        hist_disp = history[
            ["date", "plant_name", "crop_family", "season", "event_type",
             "next_season_plan"]
        ]
        st.dataframe(
            hist_disp,
            use_container_width=True,
            hide_index=True,
            column_config={"date": st.column_config.DateColumn("Date")},
        )

    st.markdown("---")
    st.subheader("🌱 Propose next-season crop")

    season_options = sorted(
        {s for lst in plants_f["ideal_seasons_list"] for s in lst}
    )
    sel_season_label = st.selectbox(
        "Target season",
        options=["Any"] + season_options,
        index=0
        if rotation_season is None
        else (season_options.index(rotation_season) + 1)
        if rotation_season in season_options
        else 0,
        key="rotation_season",
    )
    season_pool = (
        plants_f
        if sel_season_label == "Any"
        else plants_f[
            plants_f["ideal_seasons_list"].apply(lambda lst: sel_season_label in lst)
        ]
    )
    plant_label_map = dict(
        zip(
            season_pool["plant_id"],
            season_pool["plant_name"] + " (" + season_pool["crop_family"] + ")",
        )
    )
    sel_plant_id = st.selectbox(
        "Proposed crop",
        options=list(plant_label_map),
        format_func=lambda k: plant_label_map[k],
    )
    proposed_plant = season_pool[season_pool["plant_id"] == sel_plant_id].iloc[0]

    current_plant = plants_f[plants_f["plant_name"] == zone_row["current_crop"]]
    current_plant = (
        current_plant.iloc[0] if not current_plant.empty else None
    )

    suitable, warnings, suggestions = check_rotation_suitability(
        zone_row, proposed_plant, history, current_plant
    )

    for w in warnings:
        st.warning(w)
    if suitable:
        st.success("✅ Rotation looks sound — no consecutive-family repeat or "
                   "avoid-after conflict.")

    st.markdown("### 💡 Rotation notes")
    for s in suggestions:
        st.markdown(f"- {s}")

    render_rotation_blueprint(zone_row, proposed_plant)


def render_sidebar(zones, plants, log, univ) -> Tuple[
    list[str], list[str], list[str], list[str], list[str]
]:
    """Render the global sidebar filters and return the current selections."""
    st.sidebar.header("🔧 Global Filters")
    st.sidebar.caption("Filters apply consistently to all four tabs.")

    sel_zone_labels = st.sidebar.multiselect(
        "Zone",
        options=[univ["zone_label"][z] for z in univ["zone_options"]],
        default=[univ["zone_label"][z] for z in univ["zone_options"]],
        key="f_zone",
    )
    sel_zones = [
        z for z in univ["zone_options"]
        if univ["zone_label"][z] in set(sel_zone_labels)
    ]

    sel_bands = st.sidebar.multiselect(
        "Sunlight Band",
        options=univ["band_options"],
        default=univ["band_options"],
        key="f_band",
        help="Low <4 hrs/day | Partial 4-6 hrs/day | Full 6+ hrs/day",
    )
    sel_families = st.sidebar.multiselect(
        "Crop Family",
        options=univ["family_options"],
        default=univ["family_options"],
        key="f_family",
    )
    sel_seasons = st.sidebar.multiselect(
        "Season",
        options=univ["season_options"],
        default=univ["season_options"],
        key="f_season",
    )
    sel_events = st.sidebar.multiselect(
        "Event Type",
        options=univ["event_options"],
        default=univ["event_options"],
        key="f_event",
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("📦 Data status")
    st.sidebar.caption(f"garden_zones.csv: {len(zones)} row(s)")
    st.sidebar.caption(f"plant_catalog.csv: {len(plants)} row(s)")
    st.sidebar.caption(f"care_and_rotation_log.csv: {len(log)} row(s)")

    if st.sidebar.button("Reset all filters", key="f_reset"):
        for key in ["f_zone", "f_band", "f_family", "f_season", "f_event"]:
            st.session_state.pop(key, None)
        st.rerun()

    return sel_zones, sel_bands, sel_families, sel_seasons, sel_events


def main() -> None:
    """App entry point: load data, render sidebar, run the four tabs."""
    st.set_page_config(page_title="Home Gardening Planner", layout="wide")
    st.title(APP_TITLE)
    st.caption(
        "Home Gardening Space, Setup & Lifecycle Planner — backed by "
        "data/garden_zones.csv, data/plant_catalog.csv and "
        "data/care_and_rotation_log.csv"
    )

    zones = load_zones()
    plants = load_plants()
    log = load_log()

    univ = filter_universes(zones, plants, log)
    zones_p, plants_p, log_p = univ["zones"], univ["plants"], univ["log"]

    sel_zones, sel_bands, sel_families, sel_seasons, sel_events = render_sidebar(
        zones, plants, log, univ
    )

    zones_f, plants_f, log_f = apply_global_filters(
        zones_p, plants_p, log_p,
        sel_zones, sel_bands, sel_families, sel_seasons, sel_events,
    )

    # Season used by the matcher/rotation tabs: only when exactly one season
    # is chosen, otherwise "Any" (no season constraint).
    matcher_season = sel_seasons[0] if len(sel_seasons) == 1 else None

    tabs = st.tabs([
        "📊 Overview & Space/Sun Audit",
        "🌿 Setup, Soil & Starter Plant Matcher",
        "💧 Care, Pest & Harvest Tracker",
        "🔄 Crop Rotation & Next-Season Planner",
    ])

    with tabs[0]:
        render_tab_overview(zones_f, plants_f, log_f)
    with tabs[1]:
        render_tab_matcher(zones_f, plants_f, matcher_season)
    with tabs[2]:
        render_tab_tracker(log_f)
    with tabs[3]:
        render_tab_rotation(zones_f, plants_f, log_f, matcher_season)


if __name__ == "__main__":
    main()

