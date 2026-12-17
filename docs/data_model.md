# Data model

All data is in `data/smart_buildings_dataset.xlsx`. The app reads it with `components/data.py::get_data()`.

## Sheets

| Sheet | One row per | Purpose |
|---|---|---|
| `README` | – | Short instructions inside the workbook |
| `buildings` | building | Identity, location, characteristics, SRI and SbP results |
| `sri_detailed` | building × technical domain × impact criterion | Detailed SRI matrix (long format: `building_id, domain, impact, score_pct`) |
| `data_dictionary` | column of `buildings` | Label, unit, group, type (dtype), description and hover flag |
| `sources` | reference | Bibliographic sources |

## Column groups in `buildings`

| Group | Examples |
|---|---|
| Identity | `building_id` (unique key), `short_name`, `building_name`, `owner_partner` |
| Location | `address`, `city`, `municipality`, `county`, `country`, `latitude`, `longitude`, `location_precision`, `ashrae_climate_zone` |
| Building | `building_type`, `building_category`, `floor_area_category`, `floor_area_m2`, `construction_period`, `construction_year`, `latest_renovation_year`, `reference_year`, `reference_year_estimated`, `n_sri_domains_assessed`, `n_data_points`, `data_point_density` (computed), `epc_label`, `sustainability_certification`, `sustainability_certification_level`, `sustainability_certification_year` |
| Building performance (26) | `performance_reference_year`, energy use intensities (`primary_energy_kwh_m2yr`, `final_energy_kwh_m2yr`, `electricity_use_kwh_m2yr`, …), demands and peak loads (`…_w_m2`), renewables and grid exchange, carbon (`operational_carbon_kgco2e_m2yr`, `embodied_carbon_kgco2e_m2`, `whole_life_carbon_kgco2e_m2` with `whole_life_carbon_study_period_years`, …), water, U-value, operating cost, occupant satisfaction. Intensities are per m² of conditioned floor area |
| SRI | `sri_total_pct`, `sri_class`, `sri_kf1_building_pct`, `sri_kf2_user_pct`, `sri_kf3_grid_pct` |
| SRI impact criteria (7) | `sri_impact_<energy_efficiency, energy_flexibility, comfort, convenience, health_wellbeing, maintenance, information>_pct` |
| SRI technical domains (9) | `sri_domain_<heating, dhw, cooling, ventilation, lighting, envelope, electricity, ev_charging, monitoring_control>_pct` |
| Smart by Powerhouse | `sbp_level`, `sbp_<topic>_level`, `sbp_<topic>_pct` for 5 topics |
| Metadata | `smartness_assessment_year`, `sri_method`, `sbp_tool`, `detail_available`, `validation_status`, `notes` |
| References | `main_reference`, `main_reference_url`, `building_info_reference`, `building_info_reference_url`, `performance_info_reference`, `performance_info_reference_url` |

### BMS data points

- `n_data_points`: number of data points of the building management / automation system (BMS/BACS): sensors,
  meters, actuators and set points. Filled in only where a source reports it.
- `data_point_density`: data points per m² of floor area (`n_data_points` ÷ `floor_area_m2`). It is **computed when
  the dataset is loaded** (`components/data.py::_add_computed_columns`), so it is not a column of the Excel file and
  is not asked on the Contribute page; it has a `data_dictionary` row like any other parameter. Empty when either
  value is missing.

### Sustainability certification

- `sustainability_certification`: scheme (BREEAM, BREEAM-NOR, LEED, DGNB, WELL, HQE, Miljøbygg, Passivhaus, …);
  empty when unknown or not certified.
- `sustainability_certification_level`: the level as named by the scheme (e.g. BREEAM Excellent, LEED Platinum).
  Levels of different schemes are not comparable, so it is a category, not a score.
- `sustainability_certification_year`: year the certificate was awarded (scheme criteria change between versions).
- A level or year is only given together with a scheme (checked by `tests/test_dataset.py`). A building designed
  "to passive-house standard" or as nZEB without a certificate has no certification value.

### Climate zone and validation status

- `ashrae_climate_zone`: ANSI/ASHRAE Standard 169 zone written as code and name, e.g. `6A (Cold – Humid)`,
  `5A (Cool – Humid)`, `7 (Very Cold)`: a thermal number 0–8 (from heating degree-days HDD18 and cooling
  degree-days CDD10) plus a moisture letter A Humid / B Dry / C Marine (none for zones 7 and 8). Values are taken
  from the nearest representative weather station of ASHRAE 169-2020, Addendum a (2021), Table A-6 (source S11).
  Mountain stations (station elevation ≥ 1300 m, e.g. Passo Rolle, Brenner, Lysá hora, Praděd) are skipped and the
  next nearest station is used; the notes name the skipped station. Allowed values: `components/data.py::ASHRAE_ZONE_LABELS`; contributors may also type only the code (e.g. `6a`).
- `validation_status`: one of `Incomplete`, `Incorrect`, `Extracted by AI`, `Validated by AI`,
  `Validated by project/pilot owner`, `Validated by external human validator`
  (`components/data.py::VALIDATION_STATUSES`). Set by the maintainer, not by contributors. Currently `Extracted by AI`
  for most buildings, `Incomplete` when key information is missing (e.g. only the region or country of the building
  is published), and `Incorrect` for the anonymised EDISON pilots (deliberately altered identity and location).

Both lists are shown on the About page and keep their natural order (not A–Z) in filters, legends and colours
(`components/data.py::sort_categories`).

Units: percentages are 0–100; SbP levels range from −2 (no technological equipment) to 4 (smart cognitive).
An empty cell means *not available / not assessed* (e.g. a technical domain absent from the building).

## References

Each building has three references, each with an optional URL/DOI:

| Column | Meaning |
|---|---|
| `main_reference` | Main source of the information on the building (short citation). Used as a category filter and colour grouping |
| `building_info_reference` | Where the building characteristics come from (type, size, year, location) |
| `performance_info_reference` | Where the SRI / Smart by Powerhouse results come from |

The three may be identical. Full bibliographic entries are listed in the `sources` sheet.

## `data_dictionary` and the app dropdowns

Every column of `buildings` is offered in the app, according to its `dtype` in `data_dictionary`:

| dtype | Where it appears |
|---|---|
| `numeric` | Bubble size, bubble colour, X / Y axes, colour by, numeric filters, statistics cards |
| `categorical` / `text` | Bubble colour, colour by, category filters |

Parameters without any value yet are listed with "(no data yet)" and cannot be selected until a building has a value.
The `hover` column (`Y`) marks the parameters that are always shown in the map and plot hover pop-ups.

The `label`, `unit` and `description` of each row are shown as hover text (with the number of buildings that
have a value) on the parameter options of every dropdown and on the column headers of the data table.
Write the description so that a user unfamiliar with the frameworks understands what the parameter measures.

## Adding data

- **New building:** add a row to `buildings` with a unique `building_id` and `latitude`/`longitude`.
  Optionally add its detailed matrix rows to `sri_detailed`.
- **New parameter:** add a column to `buildings` and a row to `data_dictionary` (column name, label, unit,
  group, dtype, description, optional hover flag).
- Save, close Excel (the `~$` lock file is git-ignored), refresh the browser.
- **Contributions from users** arrive through the *Contribute data* page and are collected with
  `tools/fetch_submissions.py` (see [deployment.md](deployment.md)); review them, then copy accepted rows here.
  The form and the downloadable template are generated from this workbook, so new parameters appear there too.

## Current content

- 7 EDISON pilot buildings (anonymised: generic names "EDISON pilot 1–7", owner "EDISON project partner", no street
  address, position shifted at random by 0.8–2 km) – SINTEF Notes, EDISON D1.1a SRI/SbP assessment (2026):
  full SRI and SbP detail.
- 10 municipal buildings in Ålesund (anonymised) – Campodonico Avendaño et al. (2024), *Energy and Buildings*
  314, 114234, and REHVA Journal 05/2024: SRI total, key functionalities, SbP level, year.
- 3 ARV pilot buildings (H2020 ARV, D8.4 Evaluation results reports, 2026), no SbP:
  - ARV-01 Voldsløkka school S-building, Oslo: full SRI detail (EC sheet v4.5) and 2024 PV indicators;
  - ARV-02 ex-Zuffo service hub, Trento: SRI total, key functionalities, 3 domains, 1 impact (method A);
  - ARV-03 Karviná Mizerov Health Care Centre: SRI total and monitored values after renovation.
  The `notes` column gives baselines, site totals and values that could not be normalised per m².
- 1 European Commission SRI case study (ECS-01, NeoBuild Innovation Centre, Bettembourg, Luxembourg): SRI total,
  7 impact criteria and 8 domains (detailed method, assessed by LIST); key functionalities computed from the impacts.
- 36 TIMEPAC buildings (TPC-*; H2020 TIMEPAC D2.4, 2023) in Austria, Croatia, Cyprus, Italy, Slovenia and Spain:
  SRI total and key functionalities with method B as main values (method A in `notes`). Where the source does not
  publish the location (Austria, Croatia, Spain, Slovenia except SI-02) the building is placed at random within the
  country (`Anonymised (country only)`, status `Incomplete`, no climate zone). TPC-SI02 is also the EC SRI case
  study n°4 (health centre, Western Slovenia), which adds its impact and domain scores.
- 9 SmartLivingEPC pilots (SLE-01…09; Horizon Europe SmartLivingEPC D2.4, section 2.6) in Greece, Cyprus, Estonia
  and Leitza (Navarre, Spain): SRI total, key functionalities, 7 impacts and 9 domains read from charts. Private
  dwellings in Leitza are anonymised (random position within about 1.5 km).
- 42 non-residential buildings (CEB-001…042) and 50 residential buildings (CEN-001…050) from the SRI datasets of
  Caracci et al. (2026): *Energy & Buildings* 358, 117215 and *Energies* 19, 4762 (main references). The building
  and performance references point to the original study of each building (papers, theses, SRI-ENACT, ENEA, VITO,
  EC case study n°2). Buildings already in the dataset, theoretical/typical reference buildings and averaged values
  were not added. Private dwellings and buildings whose location is not published are anonymised (random position
  around the town, or within the region or country; status `Incomplete` when only the region, city or country is known).
- The same datasets and the TIMEPAC D2.4 Annex A2 factsheets completed AVE-B01…B10 (floor area, energy label,
  impact and domain scores) and TPC-AT09, HR01, CY03, IT15, SI02, ES03 (region, floor area, energy, impacts, domains).
- 147 buildings from public web sources and reports (Dec 2026, status `Extracted by AI`, or `Incomplete` when only
  the country, region or city is known):
  - FIM-01…93 (without 27), Finnish SRI test phase run by Motiva (2023), from Appendix A of Li (2024, Aalto
    master's thesis): building type, area and construction-period bins, condition, town, SRI total, 7 impacts and
    9 domains. Positions spread around the town centre (status `Incomplete`). Case NO. 27 is Tripla (CIB-03).
  - DKT-01…27, Danish SRI test phase (Teknologisk Institut for Energistyrelsen, 2022): SRI total (method B; method A
    for single-family houses in `sri_method`), construction year and systems from Annex 1, floor area estimated from
    the published bins. Placed at random within Denmark; ASHRAE zone 5A (Copenhagen; all Danish stations are 5A).
  - AEE-01…08, Austrian SRI test phase (AEE INTEC et al., 2022): offices and education buildings with year, gross
    floor area and systems; SRI EC total and 7 impacts read from charts. Placed at random within Austria (no zone).
  - UMH-01…10, SRI-UMH reports (Universidad Miguel Hernández, 2022–2023): 10 public buildings in Alicante province
    with address, area, year, EPC, SRI total, key functionalities, 7 impacts and 9 domains; the SRI after the
    proposed improvements is in `notes`.
  - CIB-01…03, Delavar et al. (2025, CIB World Building Congress): David Brower Center (Berkeley), Sello (Espoo),
    Tripla (Helsinki), all LEED Platinum, with the impact and domain scores given as numbers in the paper.
  - ERK-01, ERK-02, ERKKI project (Forum Virium Helsinki, 2026): Yrjönkatu Swimming Hall (after renovation) and
    Maunula House, totals only.
  - SIP-01…03, Siponen (2025, Xamk thesis): three anonymised education buildings in Kanta-Häme; key functionalities,
    impacts, domains and the domain × impact matrix (`sri_detailed`).
  - CDF-01, Mustafa et al. (2026, *Building and Environment* 296, 114496): one zone of Cardiff University's Queen's
    Buildings.
  - ECS-03, EC SRI case study n°3 (office and research centre, Aix-en-Provence).
  - CEB-041: floor area set to 10 252 m² and notes give the earlier assessment of the same building by Vigna et al.
    (2020, *Energies* 13, 2796).
- 108 buildings of round 3 (Dec 2026). Missing location, age or size are filled with best estimates and the
  limitation is stated in `notes` (status `Incomplete`):
  - STY-01…59, Garzia et al. (2024): SRI v4.4 per building read from the vector data of Fig. 6 (v2.0 value in
    `sri_method`); category known, floor area, construction period and position estimated from the published
    sample statistics (random town in South Tyrol, split by Italian climate zone E/F as in the paper).
  - UZA-01…25, University of Zaragoza master's thesis (2024): named buildings with year, floor area, SRI (method A),
    key functionalities, impacts and domains; positions at campus level.
  - CYT-*, Cyprus SRI test phase (Smart-Ready-Go, 2024): 18 of 20 cases (case 5 has no score, case 14 is CEB-005,
    added as a note); location at town, district or country level.
  - GDN-01…03 (GUARDIANS, Tuscany), RSK-01 (RE-SKIN, Milan, after retrofit) and SMS-01/02 (SMARTeeSTORY, expected
    scores after the interventions; CEB-029 notes give the expected Delft score).
- Round 4: BGE-01/02 (Bulgarian SRI-ENACT examples, REHVA Journal 01/2025), TOR-01 (nZEB residence, Turin, full
  detail incl. domain × impact matrix; Di Rosa 2025 thesis) and ROM-01 (Regione Lazio headquarters, Rome; Mennin 2025
  thesis).
- Round 5: PLT-1xx / PLT-2xx (Polish SRI test phase, Kwasnowski 2024: 8 buildings of phase 1 around Kraków and 12 of
  the Jagiellonian University campus; bins only, area and year estimated; two phase-1 buildings identical to campus
  buildings dropped), TOR-02 (Via Nizza 26, Turin, after the 2023 retrofit), VAR-01 (Geotechnical Faculty, Varaždin)
  and COI-01 (DEEC, Coimbra; earlier version of the method).
- Round 6: PDV-01 (detached house, province of Venice, anonymised) and PDV-02 (UniZEB living lab, Padova), totals
  only (Zampieri 2026); UMA-01…05 (University of Málaga, Teatinos campus, totals only; Reyes Clemente 2025).
- ECS-05 (office, Paris, April 2026) and ECS-06 (office and manufacturing, Roquefort-les-Pins, June 2026): EC SRI case
  studies identified from the communication kit; scores, area and year to be completed from the factsheets.
- EVL-01 (EnergyVille I, Genk): field case study of the 2nd EU SRI technical study (2019 draft method, 77 %); impact
  scores kept in the notes only because their order is not legible in the source; floor-area category estimated.
- Round 10: CZS-01…05 (SRI-ENACT pilots assessed by SEVEn, 2024, totals only; CZS-01 and CZS-03 are design states
  after planned modernisation), FGM-01 (Raimondi building, La Forgiatura, Milan, 25 → 39 %), COL-01 (Eidet
  Omsorgssenter, COLLECTiEF D5.2) merged into AVE-B01 (same building: identity, address and the default-weight
  SRI 38 % with impacts and domains from COLLECTiEF; the Norway-weighted 30.6 % and SbP kept in the notes) and
  GRB-01…03 (Greek commercial buildings, abstract of Balaras et al. 2026 only; GRB-03 may be CEB-027).
- Round 11: EIH-01 (EIHP headquarters, Zagreb, 31 → 60 % after the 2021–2024 nZEB renovation; HO CIRED 2025);
  FGM-01 completed from R2M seminar slides (method B, classes F → E, campus redeveloped 2013–2016).
- Round 12: CTU-01 (CTU Faculty of Civil Engineering block A, Prague; building 3 of Horák & Kabele 2019, 2019 draft
  method, full impact and domain scores). CEN-012…014 corrected from the same paper: the year stored as construction
  year was the renovation period, floor-area classes added, CEN-014 is a post-2010 new build.
- Round 13: MR91-01 (Monte Rosa 91, Milan; method B per unit, aggregated 'Smart Ready Community' score 56 % stored)
  and ITA-SROI-01 (anonymous 8000 m² Italian building, 20.4 % before retrofit), Sustainable Places 2025 slides.
  - Country-level positions get no ASHRAE zone, except when one zone covers the whole country (Denmark); the notes
    then say so (checked by `test_country_level_positions_have_no_climate_zone`).

Map positions marked *approximate* or *anonymised* in `location_precision` are not exact building locations.
