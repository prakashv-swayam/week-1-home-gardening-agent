# PROMPT_HISTORY.md
Week 1 Home Gardening Agent — Vibe-Coding Workflow Log
Project root: `d:\MavenGenAcademy\Week-1\week-1_git_project_1_home_gardening_agent`

---

## 1. Session Overview

- **Target file(s):** `appv2.py` (the Week 1 Streamlit + CSV data app).
- **Data files used (in `data/`):** `garden_zones.csv`, `plant_catalog.csv`, `care_and_rotation_log.csv`.
- **Main goal achieved:** Iteratively refined the sidebar layout and labels of `appv2.py` while keeping the v2 layout, tabs, everyday plant names, helper functions, and data pipeline intact. Each change was compiled (`py_compile` → SYNTAX OK) and the Streamlit UI was relaunched on `http://localhost:8501` after every edit.

---

## 2. Prompt-by-Prompt Log

### Prompt 1
**Prompt text:**  
`In appv2.py, move the Garden Zone filter so it appears first at the top of the left sidebar filters, keep the rest of the v2 layout, tabs, everyday plant names, and helper functions intact, and save the updated appv2.py.`

**What was achieved / changed in the code or workspace:**  
- Read `appv2.py` to understand structure (constants, loaders, prep functions, `render_week1_inputs`, `render_sidebar_filters`, tabs, `main`).
- Initially attempted to move the Garden zone block to first position *within* the existing Filters section (swapping adjacent Sunlight band / Garden zone blocks).
- **Error / follow-up:** The edit was denied by the user with feedback: `No garden zone should come ahead of Area dimensions`.
- After clarification, the requirement became: Garden zone must be the **very first filter in the entire sidebar**, appearing **above** the `🏡 Your Garden Inputs (Week 1)` header (which includes Area dimensions).
- Implemented:
  - New function `render_garden_zone_filter(zones) -> list[str]` extracting the Garden zone multiselect UI.
  - Modified `render_sidebar_filters(...)` to accept a `sel_zones: list[str] | None = None` parameter and removed the Garden zone block from inside it (Sunlight band, Plant/crop, Season, Event type remain).
  - Updated `main()` to call `render_garden_zone_filter(zones)` first, then `render_week1_inputs()`, then `render_sidebar_filters(..., sel_zones=sel_zones)`.
- **Verification:** `python -m py_compile appv2.py` → SYNTAX OK. Streamlit launched on port 8501 (PID 18536).

### Prompt 2 (clarification from user)
**Prompt text:**  
`Garden zone should be the very first filter in the entire sidebar, appearing above the Week 1 inputs header.`

**What was achieved / changed in the code or workspace:**  
- Confirmed arrangement: Garden zone first at top of sidebar; Area dimensions / Week 1 inputs stay below it.  
- No further code change beyond Prompt 1 implementation (already matched this requirement).

### Prompt 3
**Prompt text:**  
`can you run the appv2.py and launch the UI`

**What was achieved / changed in the code or workspace:**  
- Verified Streamlit 1.68.0 installed in `.venv`.
- Launched `streamlit run appv2.py --server.headless true --server.port 8501`.
- Confirmed server listening on `*:8501` (PID 18536, TCP Listen state).
- UI could not be content-scraped directly (Streamlit renders via JavaScript in browser), but server process was confirmed running.

### Prompt 4
**Prompt text:**  
`the heading Your Garden Inputs (Week 1) should be above garden zone filter. can you do this change in appv2.py and do not change anything else in appv2.py and after doing this change relaunch the application`

**What was achieved / changed in the code or workspace:**  
- `render_week1_inputs()` now accepts `zones: pd.DataFrame`, renders the Garden zone filter immediately **after** the `🏡 Your Garden Inputs (Week 1)` header, and returns a `(inputs, sel_zones)` tuple instead of just `inputs`.
- `main()` updated to `inputs, sel_zones = render_week1_inputs(zones)` and pass `sel_zones=sel_zones` into `render_sidebar_filters(...)`.
- Removed the separate top-of-sidebar `render_garden_zone_filter(zones)` call from `main()` (Garden zone now lives under the Week 1 inputs heading, satisfying "heading above Garden zone").
- Everything else (tabs, helper functions, filter return dict `filters["zones"]`) left intact.
- **Verification:** `python -m py_compile appv2.py` → SYNTAX OK. Old Streamlit process (PID 27436) stopped; new instance launched on port 8501 (PID 54276).

### Prompt 5
**Prompt text:**  
`Rename length and width in the UI can we also mention the unit of measurement. Can you do only this change in appv2.py, keep everything else as it is and regenerate appv2.py and then relaunch the UI`

**What was achieved / changed in the code or workspace:**  
- Sidebar `number_input` labels changed only:
  - `"Length"` → `"Length (ft)"`
  - `"Width"` → `"Width (ft)"`
- Help text already mentioned feet; no other changes made.
- **Verification:** `python -m py_compile appv2.py` → SYNTAX OK. Old process (PID 54276) stopped; new instance launched on port 8501.

### Prompt 6
**Prompt text:**  
`Rename Event type in the sidebar to Care Activity (and format values like pest_check → Pest Check / Spray, rotation_plan → Rotation Plan). Rename Event log (searchable & filterable) to Garden Care, Spray & Harvest Log so it ties directly to Req 2.1.9.4, Req 2.2.3, and Req 2.2.5. give these requirement numbers next to the name - Garden Care, Spray & Harvest Log Make only above changes keep everything else intact in appv2.py generate updated appv2.py and relaunch the application`

**What was achieved / changed in the code or workspace:**  
- Added constant `EVENT_TYPE_LABELS = {"pest_check": "Pest Check / Spray", "rotation_plan": "Rotation Plan"}` and helper `_event_display_label(raw)` after `SUNLIGHT_BANDS` (title-cases other raw values like `setup → Setup`, `harvested → Harvested`, etc.).
- Sidebar filter renamed: `"Event type"` → `"Care Activity"`. Options now display everyday labels; selected labels mapped back to raw values via `display_to_raw` so `filters["events"]` return-contract is unchanged.
- Tracker tab subheader renamed: `"📋 Event log (searchable & filterable)"` → `"📋 Garden Care, Spray & Harvest Log (Req 2.1.9.4, Req 2.2.3, Req 2.2.5)"`.
- Everything else left intact.
- **Verification:** `python -m py_compile appv2.py` → SYNTAX OK. Old process (PID 45476) stopped; new instance launched on port 8501.

---

## 3. Final State & Remaining Items

### What is currently in place
- `appv2.py` compiles cleanly (`SYNTAX OK`).
- Sidebar order (top to bottom):
  1. `🏡 Your Garden Inputs (Week 1)` header
  2. Garden zone filter (right after the header)
  3. Area dimensions (Length (ft) / Width (ft)), Four sides, Sunlight exposure, Location & season, Notes, Plant/crop preferences, Top cover & rain exposure
  4. `🔍 Filters (apply to all views)` header → Sunlight band, Plant/crop, Season, Care Activity (formerly Event type), Reset filters button
- Tabs, everyday plant names, helper functions, data loaders, and all requirement mappings unchanged.
- Streamlit UI running on `http://localhost:8501` (headless, port 8501).
- `PROMPT_HISTORY.md` created in project root.

### Small items still pending before running and submitting
- Manually open `http://localhost:8501` in a browser to visually confirm the sidebar order, unit labels, Care Activity formatting, and renamed log subheader render as expected (Streamlit UI is JS-rendered; could not be content-scraped in this session).
- If submitting via Google Doc, copy the contents of `PROMPT_HISTORY.md` into the submission document.
- Optionally run `git status` / `git diff` to review all changes before commit.

