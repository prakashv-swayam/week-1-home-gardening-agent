# PROMPT_HISTORY.md
Week 1 Home Gardening Agent — Vibe-Coding Workflow Log (Session 1)
Project root: `d:\MavenGenAcademy\Week-1\week-1_git_project_1_home_gardening_agent`

Session transcript: `C:\Users\praka\.cline\data\sessions\1796911264583_zvv4z\1796911264583_zvv4z.messages.json`

---

## 1. Session Overview

- **Target file(s):** `app.py` (full Week 1 Streamlit + pandas + plotly app), then `appv2.py` (focused Week 1 app per v2 requirements); `app.py` was renamed to `appv1.py` during the session.
- **Data files used (in `data/`):** `garden_zones.csv`, `plant_catalog.csv`, `care_and_rotation_log.csv`.
- **Main goal achieved:** Built `app.py` (4-tab Streamlit app: Overview & Space/Sun Audit, Setup/Soil/Starter Plant Matcher, Care/Pest/Harvest Tracker, Crop Rotation & Next-Season Planner) with `@st.cache_data` CSV loaders, graceful missing-file/column handling, sidebar filters, and empty-state messages. Then, per a requirements change, renamed `app.py` → `appv1.py` and rebuilt a focused Week 1 app as `appv2.py` (~1,043 lines, 43 KB) aligned with the Week 1 Project Handout and Home Garden Requirements v2 PDF (3 tabs: Garden Layout & Setup Overview, Setup/Soil/Containers/Starter Plant Matcher, Care/Pest & Harvest Tracker; Week 1 inputs; everyday-nomenclature sidebar filters; `@st.cache_data` loaders with graceful error handling; extension hooks for RAG/agents/local models). Both files compile cleanly and passed a headless Streamlit smoke test on `localhost:8518`.

---

## 2. Prompt-by-Prompt Log

### Prompt 1

**Prompt text:** 
```
<user_input mode="act">Create a clean, modular, well-commented Streamlit data application in app.py using pandas and plotly for a Home Gardening Space, Setup & Lifecycle Planner backed by three CSV files in data/:
- data/garden_zones.csv
- data/plant_catalog.csv
- data/care_and_rotation_log.csv

Requirements:
1. Load each CSV using @st.cache_data and handle missing files or missing columns gracefully with clear st.error / st.warning messages instead of crashing.
2. Add global sidebar filters for Zone, Season, Sunlight Band (Low <4h, Partial 4-6h, Full 6h+), Crop Family, and Event Type. Ensure all views update consistently, display clear units (sq ft, hrs/day, inches, days, liters, grams), and show a clear, informative empty-state message when filters return no matching rows.
3. Build four tabs:
   - Overview & Space/Sun Audit: KPI cards (Total Zones, Total Area sq ft, Avg Sunlight hrs/day, Total Containers, Logged Events) plus Plotly charts comparing zone sunlight hours vs. planted crop sunlight requirements and space/container breakdown by zone (including space types like Balcony, Terrace, and Basement (Semi-Open)).
   - Setup, Soil & Starter Plant Matcher: Interactive zone & season selector that recommends matching plants from plant_catalog.csv based on zone sunlight_hours, container_depth_in, and selected season, showing recommended soil mix recipe, minimum pot depth, watering interval (days), water need level, common pests/organic remedy, and companion plants.
   - Care, Pest & Harvest Tracker: Time-series chart of care/watering/harvest activity from care_and_rotation_log.csv, pest incidence summary, and a searchable/filterable event log table with clear units.
   - Crop Rotation & Next-Season Planner: Shows current and prior crop_family history per zone, lets the user pick a proposed next-season crop/family, flags a clear warning if it repeats the consecutive crop_family or matches avoid_after_families, and outputs a structured next-season rotation & care blueprint for the selected zone.
4. Keep helper functions cleanly separated and well-commented so the app can later be extended with RAG, tool-calling agents, and local models.</user_input>
```

**What was achieved / changed in the code or workspace:** 
- Explored workspace; read `requirements.txt` (streamlit>=1.38.0, pandas>=2.2.0, plotly>=5.22.0) and all three CSV files in `data/`.
- Verified Python 3.13.0 and dependencies (streamlit 1.68.0, pandas 3.1.2, plotly 7.2.0) import cleanly.
- Created `app.py` (~41 KB) in ~50+ editor chunks (docstring/imports/constants/loaders, data prep + filters, UI helpers + charts, matcher + rotation, tabs + sidebar + main).
- `python -m py_compile app.py` → EXIT=0 (clean compile).
- Headless Streamlit smoke test launched on `localhost:8518` with no tracebacks.

**Errors, retries, or follow-up adjustments encountered:** 
- PowerShell `||` operator is invalid → commands failed; switched to PowerShell-compatible commands.
- User rejected a shell command: "I'm on Windows—use Windows commands or read the CSV files in data/ directly using your file-reading tool instead." → switched to `read_files` for data inspection.
- First `app.py` assembly produced "FRANKENSTEIN" code: `apply_global_filters` was split mid-function by a chunk inserted at the wrong line, breaking nesting (an `if sel_zones:` block swallowed comments and `def` statements).
- **Fix:** Deleted `app.py` and `check_dups.py`, then recreated `app.py` cleanly by appending each chunk at EOF (`insert_line = line_count + 1`). Verified order with `check_dups.py`, compiled cleanly, and passed the smoke test.
- Helper/validation scripts created during this phase: `check_dups.py`, `check_lines.py`, `validate_app.py` (all cleaned up by session end).

---

### Prompt 2 (requirements change)

**Prompt text:** 
```
<user_input mode="act">there is change of requirements and as per the new changes the requirements are as given below. Rename the current version of app.py to appv1.py and create the updated version with below requirements as appv2.py
Update app.py (building on the existing structure, @st.cache_data loaders, graceful missing-file/column handling, and extension hooks in this workspace) so it is a focused Week 1 Streamlit + CSV data application aligned with the Week 1 Project Handout and the Home Garden Requirements v2 PDF (deferring vision uploads, live weather/price APIs, automated notifications, and animated image generation to later cohort weeks).

1. Week 1 Inputs (Req 1.2, 1.3 text, 1.4, 1.5 region/season selection, 1.6, 1.7, 1.8):
   Provide clear Streamlit controls for the inputs that can be modeled cleanly with local CSV data and UI controls in Week 1:
   - [Req 1.2] Area dimensions: Inputs for length and width (with clear unit labels such as feet and sq ft) and automatic area calculation.
   - [Req 1.3 - text] Four sides (North, South, East, West): Text inputs for what is on each of the four sides (e.g., wall, open sky, neighbor building, grill/railing).
   - [Req 1.4] Sunlight exposure: Input for daily sunlight hours and/or sunlight band (Low <4h, Partial 4-6h, Full 6h+).
   - [Req 1.5 - region/season] Location & season context: Input/selector for location/region and season (so the app can map seasonal/climate guidance without external live weather APIs in Week 1).
   - [Req 1.6] Miscellaneous notes: Free-text input for preferences such as organic gardening without chemical fertilizers.
   - [Req 1.7] Plant/crop preferences: Controls for veggies, leafy greens, herbs, flowers, medicinal plants, or a combination.
   - [Req 1.8] Top cover & rain exposure: Inputs for top cover status (open, partially covered, covered) and expected rain exposure.

2. Sidebar Filters & Everyday Nomenclature (Supports Req 1.4, 1.5, 1.7, 2.1.4, 2.2.5):
   - Use everyday gardening terms in sidebar filters and throughout the UI (e.g., Spinach/Palak, Cherry Tomato, Brinjal, Mint, Tulsi, Marigold, Neem Oil Spray, Coco-peat + Compost + Garden Soil)—avoiding botanical family jargon.
   - Keep filters consistent across views and show a clear, helpful message when filters return no matching rows.
   - Avoid unnecessary generic analytics charts; focus on practical garden planning, layout, and care views.

3. Garden Layout & Setup Overview Tab (Req 2.1.1, 2.1.2.2, 2.1.2.3, 2.1.2.4, 2.1.3, 2.1.7, 2.1.8, 2.1.9.4, 2.1.10, 2.1.11 - static layout diagram):
   - [Req 2.1.1] Present tailored setup choices based on the user's inputs.
   - [Req 2.1.11 - static diagram] Render a visual layout diagram showing the garden space with dimensions, North/South/East/West sides, top cover/rain note, walkway/access path [Req 2.1.2.3], container arrangement [Req 2.1.2.2, 2.1.2.4], and plant placement [Req 2.1.3].
   - Directly below the diagram, show concise one-liners for details not shown in the diagram—such as watering method & frequency [Req 2.1.7], manure frequency [Req 2.1.8], last/next spray date note [Req 2.1.9.4], estimated start & maintenance budget [Req 2.1.10], and key notes like organic-only preference [Req 1.6].

4. Setup, Soil, Containers & Starter Plant Matcher Tab (Req 2.1.1 through 2.1.10 - CSV/rule-driven):
   - [Req 2.1.2, 2.1.2.1, 2.1.2.2, 2.1.2.3, 2.1.2.4, 2.1.2.5 - static/CSV notes] Offer 2-3 layout/container options (container types, single pots vs. multi-plant containers, walkway/access path consideration, container counts, and static/CSV procurement notes).
   - [Req 2.1.3] Show where to place plants in the space and which plants need trellis or support.
   - [Req 2.1.4] Show suitable planting seasons for each plant.
   - [Req 2.1.5] Show companion plants using everyday names.
   - [Req 2.1.6 - static/CSV mix & notes] Show recommended soil mix composition and CSV/static sourcing notes.
   - [Req 2.1.7, 2.1.7.1, 2.1.7.2, 2.1.7.3] Show watering needs, frequency, and methods (manual watering, drip system, or other automated option).
   - [Req 2.1.8] Show how frequently to add manure.
   - [Req 2.1.9, 2.1.9.1, 2.1.9.2, 2.1.9.3 - static/CSV notes, 2.1.9.4 - date tracking] Show pest spray frequency, target pests, organic vs. inorganic options, CSV/static procurement/price notes, and last spray date + next spray date calculation.
   - [Req 2.1.10] Compute and display estimated start budget and maintenance budget from the selected options and CSV/rule values.

5. Care, Pest & Harvest Tracker Tab (Req 2.1.9.4, 2.2.1 through 2.2.5):
   - [Req 2.2.1] Include guidance for harsh weather (severe summer, heavy rain, winter).
   - [Req 2.2.2] Include mulching guidance.
   - [Req 2.1.9.4] Display last pesticide spray date and next scheduled spray date.
   - [Req 2.2.3, 2.2.3.1, 2.2.3.2] Show typical harvest timing and parallel/staggered succession intervals (such as staggering spinach/palak patches every 2-3 days for steady supply).
   - [Req 2.2.4] Include 1-year garden and soil rejuvenation ideas.
   - [Req 2.2.5] Include crop rotation and next-season planning using everyday plant/category names, plus a searchable/filterable table with clear units.

6. Modularity & Extension Hooks:
   - Keep helper functions clean, modular, and well-commented, preserving extension hooks for RAG, tool-calling agents, and local models in later weeks.
```

**What was achieved / changed in the code or workspace:** 
- Renamed `app.py` → `appv1.py` (preserved the original Week 1 full-feature version).
- Created `appv2.py` (~1,043 lines, 43 KB) in ~25 editor chunks, aligned with the Week 1 Project Handout & Home Garden Requirements v2 PDF:
  - Week 1 Inputs sidebar: length/width (feet) with auto area calc (sq ft), four sides (N/S/E/W), daily sunlight hours + auto sunlight band, region/location + season selector, free-text notes, plant/crop preferences, top cover & rain exposure.
  - Sidebar filters with everyday nomenclature (no botanical family jargon), consistent across views, clear empty-state messages.
  - Tab 1: Garden Layout & Setup Overview — tailored setup choices, static Plotly layout diagram (dimensions, N/S/E/W sides, walkway/access path, container arrangement, plant placement, top cover/rain note), plus one-liners below (watering method/frequency, manure frequency, last/next spray date, start & maintenance budget, organic notes).
  - Tab 2: Setup, Soil, Containers & Starter Plant Matcher — 2-3 layout/container options with procurement notes, plant placement + trellis support, planting seasons, companion plants (everyday names), soil mix composition + sourcing notes, watering needs/frequency/methods, manure frequency, pest spray plan (organic vs inorganic, targets, procurement/price notes, last & next spray date), start/maintenance budget estimates.
  - Tab 3: Care, Pest & Harvest Tracker — harsh weather guidance (summer/rain/winter), mulching guidance, last & next spray dates, harvest timing + staggered succession intervals (e.g., palak every 2–3 days), 1-year garden & soil rejuvenation ideas, crop rotation & next-season planning (everyday names), searchable/filterable event log table with units.
  - Data layer: `@st.cache_data` loaders for all three CSVs with graceful missing-file/missing-column handling (`st.error`/`st.warning`, never crashes).
  - Modularity: clean, well-commented helper functions with documented extension hooks.

**Errors, retries, or follow-up adjustments encountered:** 
- `python -m py_compile appv2.py` → Compile OK (EXIT=0).
- Headless Streamlit smoke test → app launched successfully on port 8518 with no errors.
- One validation "FAIL" was a false positive (detecting the internal CSV schema column name `crop_family`, required to match actual `plant_catalog.csv` headers).
- Cleanup: stopped Streamlit processes and removed temp/helper files.




---

### Prompt 3

**Prompt text:** 
```
<user_input mode="act">area length and width what is the unit of measurement its not clear till the total area is calculated. can this be made more inutitive ?
```

**What was achieved / changed in the code or workspace:** 
- None — no code changes were made.

**Errors, retries, or follow-up adjustments encountered:** 
- Model inference failed: "Failed to create stream: inference request failed: failed to generate stream from Vercel: failed to invoke model 'private/nvidia-nemotron-3.5-super-vl-120b-a12b' with streaming: failed to send request: POST https://ai-gateway.vercel.sh/v1/chat/completions giving up after 4 attempt(s)."
- The unit-of-measurement clarification for length/width inputs was NOT applied to `appv2.py`.

---

### Prompt 4

**Prompt text:** 
```
<user_input mode="act">[TASK RESUMPTION] Please continue where you left off.
```

**What was achieved / changed in the code or workspace:** 
- None — no code changes were made.

**Errors, retries, or follow-up adjustments encountered:** 
- Same model inference failure as Prompt 3 ("failed to create stream… giving up after 4 attempt(s)").

---

### Prompt 5

**Prompt text:** 
```
<user_input mode="act">in filters garden zone should come first. can you realign it and generate appv2.py again
```

**What was achieved / changed in the code or workspace:** 
- None — no code changes were made.

**Errors, retries, or follow-up adjustments encountered:** 
- Same model inference failure as Prompts 3–4 ("failed to create stream… giving up after 4 attempt(s)").
- The garden-zone-filter realignment was NOT applied to `appv2.py`.

---

## 3. Final State & Remaining Items

### What is currently in place

- `appv1.py` (41 KB) — original Week 1 full-feature app (4 tabs), preserved.
- `appv2.py` (~1,043 lines, 43 KB) — focused Week 1 app per v2 requirements (3 tabs, Week 1 inputs, everyday-nomenclature sidebar filters, `@st.cache_data` loaders, extension hooks).
- `data/garden_zones.csv`, `data/plant_catalog.csv`, `data/care_and_rotation_log.csv` — unchanged.
- `requirements.txt` — `streamlit>=1.38.0`, `pandas>=2.2.0`, `plotly>=5.22.0`.
- `appv2.py` compiles cleanly (`py_compile` → EXIT=0).
- Headless Streamlit smoke test passed on `localhost:8518` (no tracebacks).
- Temp/helper scripts (`check_dups.py`, `check_lines.py`, `validate_app.py`) cleaned up; workspace contains only `appv1.py`, `appv2.py`, `requirements.txt`, and `data/`.

### Small items still pending before running and submitting

- **Prompts 3–5 changes were NOT applied** due to model inference failures (stream errors from the Vercel AI gateway). These remain outstanding:
  - Make length/width unit of measurement more intuitive in `appv2.py` (Prompt 3).
  - Realign sidebar filters so Garden Zone comes first and regenerate `appv2.py` (Prompt 5).
- Manually open `http://localhost:8518` in a browser to visually confirm the UI renders as expected (Streamlit is JS-rendered; could not be content-scraped in this session).
- If submitting via Google Doc, copy the contents of `PROMPT_HISTORY_1.md` into the submission document.
- Optionally run `git status` / `git diff` to review all changes before commit.

