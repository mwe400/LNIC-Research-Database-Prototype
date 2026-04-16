
import sqlite3
from pathlib import Path
import pandas as pd
import streamlit as st

BASE = Path(__file__).parent
DB_PATH = BASE / "lnic_research.db"

st.set_page_config(page_title="LNIC Research Database Prototype", layout="wide")

PRIMARY = "#0E4C92"
ACCENT = "#D7E6F7"
TEXT = "#1F2937"

st.markdown(f"""
<style>
html, body, [data-testid="stAppViewContainer"] {{
    background: #ffffff;
    color: {TEXT};
}}
.block-container {{
    padding-top: 1.2rem;
    padding-bottom: 2rem;
    max-width: 1250px;
}}
.hero {{
    background: linear-gradient(90deg, {PRIMARY} 0%, #1C6BB3 100%);
    color: white;
    border-radius: 14px;
    padding: 24px 28px;
    margin-bottom: 20px;
}}
.hero h1 {{
    margin: 0 0 8px 0;
    font-size: 2rem;
}}
.hero p {{
    margin: 0;
    font-size: 1rem;
    line-height: 1.5;
}}
.metric-strip {{
    background: #F7FAFD;
    border: 1px solid #E5EDF5;
    border-radius: 12px;
    padding: 12px 16px;
}}
.card {{
    border: 1px solid #E6ECF2;
    border-radius: 14px;
    padding: 18px 18px 10px 18px;
    margin-bottom: 14px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.03);
}}
.card h4 {{
    margin-top: 0;
    margin-bottom: 6px;
    color: {PRIMARY};
}}
.meta {{
    color: #5B6777;
    font-size: 0.92rem;
    margin-bottom: 10px;
}}
.tag {{
    display: inline-block;
    background: {ACCENT};
    color: {PRIMARY};
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.82rem;
    margin-right: 6px;
    margin-bottom: 6px;
}}
.smallcaps {{
    color: #6b7280;
    text-transform: uppercase;
    letter-spacing: .04em;
    font-size: .78rem;
    font-weight: 600;
}}
.stDownloadButton button, .stButton button {{
    border-radius: 8px;
}}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    conn = sqlite3.connect(DB_PATH)
    studies = pd.read_sql_query("SELECT * FROM studies", conn)
    methods = pd.read_sql_query("SELECT * FROM study_methods", conn)
    states = pd.read_sql_query("SELECT * FROM study_states", conn)
    cities = pd.read_sql_query("SELECT * FROM study_cities", conn)
    vendors = pd.read_sql_query("SELECT * FROM vendors", conn)
    conn.close()

    if not methods.empty:
        method_map = methods.groupby("study_id")["method"].apply(list).to_dict()
    else:
        method_map = {}
    if not states.empty:
        state_map = states.groupby("study_id")["state"].apply(list).to_dict()
    else:
        state_map = {}
    if not cities.empty:
        city_map = cities.groupby("study_id")["city_region"].apply(list).to_dict()
    else:
        city_map = {}

    studies["methods"] = studies["study_id"].map(method_map).apply(lambda x: x if isinstance(x, list) else [])
    studies["states"] = studies["study_id"].map(state_map).apply(lambda x: x if isinstance(x, list) else [])
    studies["cities"] = studies["study_id"].map(city_map).apply(lambda x: x if isinstance(x, list) else [])
    return studies, vendors, methods, states, cities

studies, vendors, methods, states, cities = load_data()

st.markdown("""
<div class="hero">
  <h1>LNIC Research Database Prototype</h1>
  <p>A searchable local research library and vendor directory, structured for easy demo use and styled to echo the Local News Impact Consortium site: clean blue branding, card-based browsing, and strong search/filter workflows.</p>
</div>
""", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
c1.markdown(f'<div class="metric-strip"><div class="smallcaps">Studies</div><div style="font-size:1.6rem;font-weight:700;">{len(studies)}</div></div>', unsafe_allow_html=True)
c2.markdown(f'<div class="metric-strip"><div class="smallcaps">Vendors</div><div style="font-size:1.6rem;font-weight:700;">{len(vendors)}</div></div>', unsafe_allow_html=True)
c3.markdown(f'<div class="metric-strip"><div class="smallcaps">States Tagged</div><div style="font-size:1.6rem;font-weight:700;">{states["state"].nunique() if len(states) else 0}</div></div>', unsafe_allow_html=True)
c4.markdown(f'<div class="metric-strip"><div class="smallcaps">Methods Tagged</div><div style="font-size:1.6rem;font-weight:700;">{methods["method"].nunique() if len(methods) else 0}</div></div>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Browse Studies", "Vendor Directory", "Data Explorer"])

with st.sidebar:
    st.header("Search & Filter")
    query = st.text_input("Keyword search", placeholder="Try: survey, Montana, Pew, audience...")
    years = sorted([int(y) for y in studies["year"].dropna().unique().tolist()])
    year_sel = st.multiselect("Year", years, default=[])
    geo_opts = sorted([g for g in studies["geographic_specialty"].dropna().unique().tolist()])
    geo_sel = st.multiselect("Geography", geo_opts, default=[])
    method_opts = sorted(methods["method"].dropna().unique().tolist()) if len(methods) else []
    method_sel = st.multiselect("Method", method_opts, default=[])
    state_opts = sorted(states["state"].dropna().unique().tolist()) if len(states) else []
    state_sel = st.multiselect("State", state_opts, default=[])

# Study filtering
filtered = studies.copy()
if query:
    q = query.lower()
    filtered = filtered[filtered["search_text"].fillna("").str.lower().str.contains(q)]
if year_sel:
    filtered = filtered[filtered["year"].isin(year_sel)]
if geo_sel:
    filtered = filtered[filtered["geographic_specialty"].isin(geo_sel)]
if method_sel:
    filtered = filtered[filtered["methods"].apply(lambda vals: any(v in vals for v in method_sel))]
if state_sel:
    filtered = filtered[filtered["states"].apply(lambda vals: any(v in vals for v in state_sel))]

filtered = filtered.sort_values(["year", "title"], ascending=[False, True])

with tab1:
    st.subheader("Studies")
    st.caption("Search across studies, methods, geography, and tagged locations.")
    st.download_button(
        "Download filtered studies (CSV)",
        filtered.drop(columns=["search_text"]).to_csv(index=False).encode("utf-8"),
        file_name="filtered_studies.csv",
        mime="text/csv"
    )

    if filtered.empty:
        st.info("No studies matched your filters.")
    else:
        for _, row in filtered.iterrows():
            tags = []
            for m in row["methods"][:4]:
                tags.append(f'<span class="tag">{m}</span>')
            for s in row["states"][:4]:
                tags.append(f'<span class="tag">{s}</span>')
            meta_parts = [str(int(row["year"])) if pd.notna(row["year"]) else None, row["source"], row["geographic_specialty"]]
            meta = " • ".join([m for m in meta_parts if m])
            notes = row["notes"] if pd.notna(row["notes"]) else ""
            notes_preview = notes[:280] + ("..." if len(notes) > 280 else "")
            link_html = f'<a href="{row["link"]}" target="_blank">Open source</a>' if pd.notna(row["link"]) and row["link"] else ""
            st.markdown(f"""
            <div class="card">
                <h4>{row["title"]}</h4>
                <div class="meta">{meta}</div>
                <div>{" ".join(tags)}</div>
                <p style="margin-top:10px;">{notes_preview or "No notes available."}</p>
                <div style="margin-top:8px;">{link_html}</div>
            </div>
            """, unsafe_allow_html=True)

with tab2:
    st.subheader("Vendor Directory")
    st.caption("Browse survey/research vendors separately from the study library.")
    vq = st.text_input("Vendor search", placeholder="Search vendors...", key="vendor_search")
    vg = st.multiselect("Vendor geography", sorted(vendors["geographic_specialty"].dropna().unique().tolist()), default=[], key="vendor_geo")
    vf = vendors.copy()
    if vq:
        vf = vf[vf["search_text"].fillna("").str.lower().str.contains(vq.lower())]
    if vg:
        vf = vf[vf["geographic_specialty"].isin(vg)]
    st.download_button(
        "Download filtered vendors (CSV)",
        vf.drop(columns=["search_text"]).to_csv(index=False).encode("utf-8"),
        file_name="filtered_vendors.csv",
        mime="text/csv",
        key="vendor_dl"
    )
    for _, row in vf.iterrows():
        link_html = f'<a href="{row["link"]}" target="_blank">Visit website</a>' if pd.notna(row["link"]) and row["link"] else ""
        example = row["example_work"] if pd.notna(row["example_work"]) else ""
        notes = row["notes"] if pd.notna(row["notes"]) else ""
        st.markdown(f"""
        <div class="card">
            <h4>{row["name"]}</h4>
            <div class="meta">{row["geographic_specialty"] or "Geography not tagged"}</div>
            <div><span class="tag">Vendor</span></div>
            <p style="margin-top:10px;"><strong>Example work:</strong> {example or "—"}</p>
            <p><strong>Notes:</strong> {notes or "—"}</p>
            <div style="margin-top:8px;">{link_html}</div>
        </div>
        """, unsafe_allow_html=True)

with tab3:
    st.subheader("Data Explorer")
    st.caption("Tables below are useful for QA and future database expansion.")
    st.markdown("**Studies table**")
    st.dataframe(filtered.drop(columns=["search_text"]), use_container_width=True, hide_index=True)
    st.markdown("**Methods lookup**")
    st.dataframe(methods, use_container_width=True, hide_index=True)
    st.markdown("**States lookup**")
    st.dataframe(states, use_container_width=True, hide_index=True)
    st.markdown("**Cities/regions lookup**")
    st.dataframe(cities, use_container_width=True, hide_index=True)
