
import streamlit as st
import pandas as pd

st.set_page_config(layout="wide")
st.header("Checklist (RSL-60)")

# Read Excel file
df = pd.read_excel("57629434.xlsx")
cf=pd.read_excel("NA List.xlsx")

# Clean column names
df.columns = df.columns.astype(str).str.strip()

# Model dropdown
models = ["All"] + sorted(df["Model"].dropna().unique().tolist())

selected_model = st.selectbox(
    "Select Model",
    models
)

# Filter dataframe
if selected_model == "All":
    filtered_df = df
else:
    filtered_df = df[df["Model"] == selected_model]

# Display filtered data
st.subheader("Filtered Data")
st.dataframe(
    filtered_df[[
        filtered_df.columns[0],
        "Result",
        filtered_df.columns[2]
    ]],hide_index=True,
    use_container_width=True
)
# Find Tower Bottom Equipment column
tower_col = [
    col for col in df.columns
    if "Tower bottom equipment" in col
]
st.text("NA LIST")
st.text("-------")
st.dataframe(cf,hide_index=True)

