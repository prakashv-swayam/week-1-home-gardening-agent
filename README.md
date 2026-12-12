# Home Gardening Space, Setup & Lifecycle Planner

A locally backed Streamlit and Plotly application for planning, setting up, and maintaining home gardens across spaces such as balconies, terraces, and semi-open growing areas using local CSV datasets.

## Recommended Reading Order

If you are reviewing this repository for the first time, follow this sequence:

1. **Functional Requirements Specification First:** Read **`Agentic AI Home Gardening Solution - Functional Requirements Specification`** (the functional requirements PDF in the repository root) to understand the required user inputs (`1.1`–`1.8`), setup and layout planning features (`2.1.1`–`2.1.11`), and garden maintenance and lifecycle capabilities (`2.2.1`–`2.2.5`)[cite: 54, 55].
2. **Week 1 Submission Document Second:** Read **`Week 1 Submission - Home Gardening Space, Setup & Lifecycle Planner`** (the Week 1 submission PDF in the repository root) for the project overview, problem statement, dataset summary, tech stack, build workflow, and screenshots[cite: 48, 55].
3. **Optional / Ignorable Prompt History Files:** You can **ignore** `PROMPT_HISTORY_1.md`, `PROMPT_HISTORY_2.md`, and `Prompt History_with_coding_agent_screenshots.md.pdf` unless you want raw session-by-session vibe-coding transcripts[cite: 48, 55].

## Repository Structure

* `appv2.py` — Primary Week 1 Streamlit application (run this version)[cite: 48, 55]
* `appv1.py` — Earlier Week 1 version preserved for reference[cite: 48, 55]
* `data/garden_zones.csv` — Growing zone definitions (space type, area, sunlight hours, container count and depth, current crop)[cite: 48, 55]
* `data/plant_catalog.csv` — Starter plant catalog (sunlight and depth needs, seasons, harvest days, watering interval, soil mix, pests/remedies, companions, rotation rules)[cite: 48, 55]
* `data/care_and_rotation_log.csv` — Care, watering, pest check/spray, and harvest event history[cite: 48, 55]
* `requirements.txt` — Python package dependencies[cite: 48, 55]
* `Agentic AI Home Gardening Solution - Functional Requirements Specification` — Read first[cite: 54, 55]
* `Week 1 Submission - Home Gardening Space, Setup & Lifecycle Planner` — Read second[cite: 48, 55]
* `PROMPT_HISTORY_1.md`, `PROMPT_HISTORY_2.md`, `Prompt History_with_coding_agent_screenshots.md.pdf` — Raw prompt logs (can be ignored)[cite: 48, 55]

## Running `appv2.py`

Run the following commands in Windows Command Prompt (`cmd`) from the repository root[cite: 48, 55]:

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run appv2.py
