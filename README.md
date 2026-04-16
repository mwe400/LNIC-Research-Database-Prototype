# LNIC Research Database Prototype

This prototype converts the workbook **LNIC audience working group research database.xlsx** into a searchable local web app and normalized SQLite database.

## Included files
- `app.py` — Streamlit web interface
- `lnic_research.db` — SQLite database
- `studies.csv` — cleaned study records
- `study_methods.csv` — exploded methods lookup
- `study_states.csv` — exploded state lookup
- `study_cities.csv` — exploded city/region lookup
- `vendors.csv` — cleaned vendor directory
- `rebuild_database.py` — rerun the normalization pipeline
- `requirements.txt`

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Design approach
The interface is styled to feel similar to localnewsimpact.org:
- strong blue hero/header
- clean white background
- card-based browsing
- simple search + filters
- lightweight, demo-friendly navigation

## Data model
### studies
One row per study/report entry.

### study_methods
One row per study-method pair so filtering works cleanly.

### study_states
One row per study-state pair.

### study_cities
One row per study-city/region pair.

### vendors
One row per vendor/research organization.

## Notes on cleanup
This prototype normalizes obvious inconsistencies from the workbook, including:
- `Gerogia` → `Georgia`
- `Deleware` → `Delaware`
- `Metros` → `Metro`
- `Regonal` / `Regonial` → `Regional`
- mixed comma-separated state and city lists split into lookup tables

## Recommended next version
For a production build, convert this into:
- a Postgres/Supabase backend
- dedicated detail pages per study/vendor
- user-facing taxonomy management
- admin data entry forms
- optional map view by state