# NSBI_smart_building_mapping_web_app
Web app to map and explore smart buildings around the world [NSBI project]

Multi-page [Dash](https://dash.plotly.com/) web app to map and explore smart building cases
(Smart Readiness Indicator and Smart by Powerhouse assessments) from an embedded Excel dataset.

[![CI](https://github.com/HichamJohra/NSBI_smart_building_mapping_web_app/actions/workflows/ci.yml/badge.svg)](https://github.com/HichamJohra/NSBI_smart_building_mapping_web_app/actions/workflows/ci.yml)

## Run locally

With [uv](https://docs.astral.sh/uv/) (Python 3.11–3.14):

```bash
uv sync                       # create .venv with the exact versions of uv.lock
uv run python app.py          # -> http://127.0.0.1:8050
uv run pytest                 # tests
uv run pre-commit run -a      # code checks (Ruff, mypy, ...)
```

See [docs/development.md](docs/development.md) for the full setup, the tests and the CI workflow.

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | App entry point, navigation bar, page container |
| `pages/home.py` | Overview (`/overview`, also the home page `/`): KPIs, add/remove filters, bubble map, statistics cards, parameter distribution (bars + ring chart), XY correlation explorer, full dataset table |
| `pages/building.py` | Building detail: characteristics, building performance indicators, location map, SRI key functionalities, impacts, domains, detailed matrix, SbP topics |
| `pages/compare.py` | Compare 2–6 buildings on radar and bar charts |
| `pages/contribute.py` | Contribute data: online form or Excel template upload, validated and stored for review |
| `pages/about.py` | Frameworks (SRI, Smart by Powerhouse), scales, sources, caveats |
| `components/data.py` | Excel loading (auto-reload on file change) and data-dictionary helpers |
| `components/figures.py` | Plotly figure builders |
| `components/submissions.py` | Data contributions: template, validation, anti-spam checks, storage |
| `tools/fetch_submissions.py` | Maintainer script: download (and delete) the contributions from the server |
| `tests/` | pytest suite: dataset integrity, data contributions, app pages and callbacks |
| `pyproject.toml`, `uv.lock`, `.python-version` | Dependencies (exact versions in `uv.lock`) and settings of Ruff, mypy, pytest |
| `.pre-commit-config.yaml`, `.github/workflows/ci.yml` | Code checks before each commit; CI on GitHub (checks + tests on Python 3.11–3.14 and Windows) |
| `Dockerfile`, `.dockerignore` | Container image for Docker / Google Cloud Run, built with uv (see `docs/deployment.md`) |
| `assets/style.css` | Styling (auto-loaded by Dash) |
| `assets/favicon.ico`, `assets/logos/` | SINTEF browser-tab icon; SINTEF and IBPSA Nordic logos (top right of every page, linked to their websites); NSBI logo (About page) |
| `data/smart_buildings_dataset.xlsx` | The dataset |
| `docs/` | Documentation: architecture, data model, development guide |
| `docs/project_graph_explorer/` | Interactive HTML map of the code + script to regenerate it |

## Documentation

See [docs/README.md](docs/README.md). For an interactive overview of files, imports, function calls and
callback inputs/outputs, open `docs/project_graph_explorer/NSBI_project_explorer.html` in a browser.
Regenerate it after code changes:

```bash
.venv\Scripts\python.exe docs/project_graph_explorer/build_project_explorer.py
```

## Dataset

`data/smart_buildings_dataset.xlsx` contains:

- `buildings` – one row per building (identity, location, characteristics, SRI and SbP results)
- `sri_detailed` – SRI score per technical domain × impact criterion (long format)
- `data_dictionary` – label, unit, group, dtype and description of each column. Every column appears in the
  dropdowns that fit its dtype (numeric or category); `hover` = `Y` shows it in all hover pop-ups
- `sources` – references

To add a parameter, add a column to `buildings` and a row to `data_dictionary`. To add a building, add a row
to `buildings`. Refresh the browser: the file is re-read automatically when it changes.

Current content: 7 EDISON pilot buildings (SINTEF Notes, EDISON D1.1a, 2026) and 10 municipal buildings in
Ålesund (Campodonico Avendaño et al., 2024, *Energy and Buildings* 314, 114234), and 3 pilot buildings of the
H2020 ARV project (Oslo, Trento, Karviná; ARV D8.4, 2026), 1 European Commission SRI case study (NeoBuild,
Luxembourg), 36 buildings of the H2020 TIMEPAC project (D2.4, 2023; Austria, Croatia, Cyprus, Italy, Slovenia,
Spain), 9 pilots of the Horizon Europe SmartLivingEPC project (D2.4; Greece, Cyprus, Estonia, Spain), and 92
buildings (42 non-residential, 50 residential) from the SRI datasets of Caracci et al. (2026, *Energy & Buildings*
358, 117215 and *Energies* 19, 4762), each referenced to its original study. Added from public web sources
(Dec 2026): 92 buildings of the Finnish SRI test phase (Motiva; Li, 2024), 27 of the Danish test phase
(Energistyrelsen, 2022), 8 of the Austrian test phase (AEE INTEC, 2022), 10 public buildings in Alicante province
(SRI-UMH reports), 3 LEED Platinum buildings (Delavar et al., CIB WBC 2025), 2 Helsinki buildings (ERKKI project),
3 education buildings in Kanta-Häme (Siponen, 2025), 1 Cardiff University zone (Mustafa et al., 2026, *Building
and Environment* 296) and EC SRI case study n°3 (Aix-en-Provence). Round 3: 59 high-performance buildings in South
Tyrol (Garzia et al., 2024, *Energy and Buildings* 321), 25 University of Zaragoza buildings (master's thesis,
2024), 18 buildings of the Cyprus SRI test phase (Mendeley dataset, 2025), 3 GUARDIANS case studies (Tuscany),
1 RE-SKIN deep retrofit (Milan) and 2 SMARTeeSTORY heritage buildings (expected scores). Round 4: 2 Bulgarian
SRI-ENACT examples, a nZEB residence in Turin and the Regione Lazio headquarters in Rome. Round 5: 20 buildings of
the Polish SRI test phase (AGH/OTE project, Kraków), the Via Nizza 26 retrofit (Turin), the Geotechnical Faculty in
Varaždin and the DEEC building in Coimbra. Round 6: a house near Venice and the UniZEB living lab (University of
Padova), and 5 University of Málaga buildings. EC SRI case studies n°5 (Paris) and n°6 (Roquefort-les-Pins) are
listed without scores until their factsheets are retrieved. EnergyVille I (Genk), the field case study of the 2019
draft SRI method, is the first Belgian building. Round 10: 5 Czech SRI-ENACT pilots (SEVEn), the Raimondi building
of Campus La Forgiatura (Milan), Eidet Omsorgssenter (COLLECTiEF; identified as Ålesund pilot B01 and merged) and
3 Greek commercial buildings known from an abstract only. Round 11: the renovated EIHP headquarters in Zagreb.
Round 12: block A of the CTU Faculty of Civil Engineering in Prague (Horák & Kabele 2019). Round 13: Monte Rosa 91
(Milan) and an anonymous Italian building from the Sustainable Places 2025 SRI session. 463 buildings in total.
