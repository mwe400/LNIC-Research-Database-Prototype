
from pathlib import Path
import re
import sqlite3
import pandas as pd
import shutil

BASE = Path(__file__).parent
xlsx_path = BASE / "LNIC audience working group research database.xlsx"

xl = pd.ExcelFile(xlsx_path)
vendors_raw = xl.parse("local news studies", header=1)
studies_raw = xl.parse("research vendors")

def clean_text(x):
    if pd.isna(x):
        return None
    s = str(x).strip()
    s = re.sub(r"\s+", " ", s)
    return s or None

state_corrections = {
    "Gerogia": "Georgia",
    "Deleware": "Delaware",
    "Massachusets": "Massachusetts",
    "Pensylvania": "Pennsylvania",
    "North California": "Northern California",
    "Herminston": "Hermiston",
    "Regonal": "Regional",
    "Regonial": "Regional",
    "Metros": "Metro",
    "USA and 99 markets": "National + 99 Markets",
}

def normalize_value(val):
    s = clean_text(val)
    if s is None:
        return None
    return state_corrections.get(s, s)

def split_multi(val):
    s = clean_text(val)
    if not s:
        return []
    s = s.replace(";", ",")
    return [normalize_value(p) for p in re.split(r"\s*,\s*", s) if clean_text(p)]

def split_methods(val):
    s = clean_text(val)
    if not s:
        return []
    s = s.lower().replace("direct interview", "interviews").replace("interview", "interviews")
    for token in ["/", ",", ";"]:
        s = s.replace(token, "|")
    parts = [p.strip() for p in s.split("|") if p.strip()]
    return sorted(set(p.title() for p in parts))

for col in studies_raw.columns:
    studies_raw[col] = studies_raw[col].map(clean_text)
studies_raw["Date"] = pd.to_datetime(studies_raw["Date"], errors="coerce")
studies_raw["year"] = studies_raw["Date"].dt.year
studies_raw["geographic_specialty_clean"] = studies_raw["Geographic Specialty"].map(normalize_value)

study_rows, method_rows, state_rows, city_rows = [], [], [], []
for idx, row in studies_raw.iterrows():
    study_id = idx + 1
    if not row["Name"]:
        continue
    study_rows.append({
        "study_id": study_id,
        "title": row["Name"],
        "source": row["Source"],
        "date": row["Date"].date().isoformat() if pd.notna(row["Date"]) else None,
        "year": int(row["year"]) if pd.notna(row["year"]) else None,
        "link": row["Link"],
        "method_raw": row["Method"],
        "geographic_specialty": row["geographic_specialty_clean"],
        "state_name_raw": row["State Name"],
        "city_region_raw": row["City/Region"],
        "notes": row["Notes"],
        "search_text": " ".join([x for x in [
            row["Name"], row["Source"], row["Method"], row["Geographic Specialty"],
            row["State Name"], row["City/Region"], row["Notes"]
        ] if x]),
    })
    for m in split_methods(row["Method"]):
        method_rows.append({"study_id": study_id, "method": m})
    for st in split_multi(row["State Name"]):
        state_rows.append({"study_id": study_id, "state": st})
    for c in split_multi(row["City/Region"]):
        city_rows.append({"study_id": study_id, "city_region": c})

studies_df = pd.DataFrame(study_rows)
methods_df = pd.DataFrame(method_rows).drop_duplicates()
states_df = pd.DataFrame(state_rows).drop_duplicates()
cities_df = pd.DataFrame(city_rows).drop_duplicates()

for col in vendors_raw.columns:
    vendors_raw[col] = vendors_raw[col].map(clean_text)
vendors_raw["Geographic Specialty"] = vendors_raw["Geographic Specialty"].map(normalize_value)
vendors_raw["vendor_id"] = range(1, len(vendors_raw) + 1)
vendors_raw["search_text"] = vendors_raw.apply(
    lambda r: " ".join([x for x in [
        r["Name"], r["Geographic Specialty"], r["Link"], r["Example of their work"], r["Notes"]
    ] if x]),
    axis=1
)
vendors_df = vendors_raw.rename(columns={
    "Name": "name",
    "Geographic Specialty": "geographic_specialty",
    "Link": "link",
    "Example of their work": "example_work",
    "Notes": "notes",
})[["vendor_id", "name", "geographic_specialty", "link", "example_work", "notes", "search_text"]]

studies_df.to_csv(BASE / "studies.csv", index=False)
methods_df.to_csv(BASE / "study_methods.csv", index=False)
states_df.to_csv(BASE / "study_states.csv", index=False)
cities_df.to_csv(BASE / "study_cities.csv", index=False)
vendors_df.to_csv(BASE / "vendors.csv", index=False)

db_path = BASE / "lnic_research.db"
if db_path.exists():
    db_path.unlink()
conn = sqlite3.connect(db_path)
studies_df.to_sql("studies", conn, if_exists="replace", index=False)
methods_df.to_sql("study_methods", conn, if_exists="replace", index=False)
states_df.to_sql("study_states", conn, if_exists="replace", index=False)
cities_df.to_sql("study_cities", conn, if_exists="replace", index=False)
vendors_df.to_sql("vendors", conn, if_exists="replace", index=False)
conn.execute("CREATE VIRTUAL TABLE studies_fts USING fts5(title, source, search_text, content='studies', content_rowid='study_id')")
for _, r in studies_df.iterrows():
    conn.execute("INSERT INTO studies_fts(rowid, title, source, search_text) VALUES (?, ?, ?, ?)",
                 (int(r["study_id"]), r["title"] or "", r["source"] or "", r["search_text"] or ""))
conn.execute("CREATE VIRTUAL TABLE vendors_fts USING fts5(name, geographic_specialty, search_text, content='vendors', content_rowid='vendor_id')")
for _, r in vendors_df.iterrows():
    conn.execute("INSERT INTO vendors_fts(rowid, name, geographic_specialty, search_text) VALUES (?, ?, ?, ?)",
                 (int(r["vendor_id"]), r["name"] or "", r["geographic_specialty"] or "", r["search_text"] or ""))
conn.commit()
conn.close()
print("Rebuilt prototype assets.")
