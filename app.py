from pathlib import Path

import pandas as pd
import streamlit as st

# ---------------- Settings ----------------
BASE_DIR = Path(__file__).parent
CHECKLIST_FILE = BASE_DIR / "57629434.xlsx"
NA_FILE = BASE_DIR / "NA List.xlsx"

PASS_VALUES = {"OK", "PASS", "PASSED", "YES"}
FAIL_VALUES = {"NOK", "NOT OK", "NG", "FAIL", "FAILED", "NO"}
NA_VALUES = {"NA", "N/A", "NOT APPLICABLE"}

st.set_page_config(page_title="Checklist (RSL-60)", page_icon="✅", layout="wide")


# ---------------- Helpers ----------------
@st.cache_data(show_spinner="Reading Excel file...")
def load_excel(path: str, modified: float) -> pd.DataFrame:
    """Read an Excel file. 'modified' refreshes the cache when the file changes."""
    # keep_default_na=False keeps the text "NA" instead of turning it into a blank
    data = pd.read_excel(path, keep_default_na=False, na_values=[""])
    data.columns = data.columns.astype(str).str.strip()
    return data.dropna(how="all")


def read_file(path: Path) -> pd.DataFrame:
    if not path.exists():
        st.error(f"File not found: **{path.name}**. Keep it in the same folder as this app.")
        st.stop()
    try:
        return load_excel(str(path), path.stat().st_mtime)
    except Exception as error:
        st.error(f"Could not read **{path.name}**: {error}")
        st.stop()


def status_of(value) -> str:
    text = "" if pd.isna(value) else str(value).strip().upper()
    if text in PASS_VALUES:
        return "OK"
    if text in FAIL_VALUES:
        return "Not OK"
    if text in NA_VALUES:
        return "NA"
    return "Pending" if not text else "Other"


def colour_result(value) -> str:
    colours = {
        "OK": "background-color: #d1fae5; color: #065f46",
        "Not OK": "background-color: #fee2e2; color: #991b1b",
        "NA": "background-color: #e5e7eb; color: #374151",
        "Pending": "background-color: #fef3c7; color: #92400e",
    }
    return colours.get(status_of(value), "")


def show_table(data: pd.DataFrame, file_name: str, highlight: str | None = None):
    if data.empty:
        st.info("No records match the selected filters.")
        return

    # Mixed number/text columns can break the table display, so show them as text
    view = data.copy()
    for col in view.columns:
        if pd.api.types.is_object_dtype(view[col]):
            view[col] = view[col].map(lambda v: "" if pd.isna(v) else str(v))

    table = view
    if highlight in view.columns and view.size <= 250_000:
        table = view.style.map(colour_result, subset=[highlight])

    st.dataframe(table, hide_index=True, width="stretch", height=480)
    st.download_button(
        "⬇️ Download CSV",
        data=data.to_csv(index=False).encode("utf-8-sig"),
        file_name=file_name,
        mime="text/csv",
        key=file_name,
    )


# ---------------- Load data ----------------
df = read_file(CHECKLIST_FILE)
na_df = read_file(NA_FILE)

missing = [c for c in ("Model", "Result") if c not in df.columns]
if missing:
    st.error(f"Missing column(s) in {CHECKLIST_FILE.name}: {', '.join(missing)}")
    st.stop()

# ---------------- Header and filters ----------------
st.subheader("✅ Checklist (RSL-60)")

models = sorted(df["Model"].dropna().unique(), key=str)
selected_model = st.selectbox("Select Model", ["All", *models])

status = df["Result"].map(status_of)
with st.expander("🔎 More filters"):
    selected_status = st.multiselect(
        "Result status", sorted(status.unique()), placeholder="All statuses"
    )
    search = st.text_input("Search", placeholder="Type any keyword...").strip()

# Model and search filters
mask = pd.Series(True, index=df.index)
if selected_model != "All":
    mask &= df["Model"] == selected_model
if search:
    text = df.fillna("").astype(str)
    mask &= text.apply(lambda c: c.str.contains(search, case=False, regex=False)).any(axis=1)

summary = status[mask]  # cards show all statuses for this model and search
if selected_status:
    mask &= status.isin(selected_status)
filtered = df[mask]

# ---------------- Compact summary (one row, also on mobile) ----------------
counts = summary.value_counts()
ok, not_ok = int(counts.get("OK", 0)), int(counts.get("Not OK", 0))
checked = ok + not_ok

kpis = [
    ("Total", len(summary), "#3b82f6"),
    ("OK", ok, "#10b981"),
    ("Not OK", not_ok, "#ef4444"),
    ("NA", int(counts.get("NA", 0)), "#9ca3af"),
    ("Pass", f"{ok / checked:.0%}" if checked else "–", "#8b5cf6"),
]
boxes = "".join(
    f'<div style="flex:1;min-width:0;text-align:center;padding:4px 2px;'
    f'border-top:3px solid {colour};border-radius:6px;background:rgba(128,128,128,.1)">'
    f'<div style="font-size:1.05rem;font-weight:700">{value}</div>'
    f'<div style="font-size:.7rem;opacity:.75;white-space:nowrap">{label}</div></div>'
    for label, value, colour in kpis
)
st.markdown(f'<div style="display:flex;gap:4px">{boxes}</div>', unsafe_allow_html=True)
st.caption(f"Showing {len(filtered)} of {len(df)} records")

# ---------------- Tabs ----------------
# Same three columns as before: 1st column, Result, 3rd column (no duplicates)
main_cols = list(dict.fromkeys(
    [df.columns[0], "Result", *df.columns[2:3]]
))
tower_cols = [c for c in df.columns if "tower bottom equipment" in c.lower()]

labels = ["📋 Checklist", "🚫 NA List"]
if tower_cols:
    labels.append("🏗️ Tower Bottom Equipment")
tabs = st.tabs(labels)

with tabs[0]:
    show_table(filtered[main_cols], "checklist.csv", highlight="Result")

with tabs[1]:
    st.caption("Full NA list (filters do not apply here)")
    show_table(na_df, "na_list.csv")

if tower_cols:
    with tabs[2]:
        cols = list(dict.fromkeys(["Model", *tower_cols, "Result"]))
        show_table(filtered[cols], "tower_bottom_equipment.csv", highlight="Result")
