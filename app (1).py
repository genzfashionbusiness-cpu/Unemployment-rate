from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Bangladesh Unemployment Dashboard", layout="wide")

TEAL, RED = "#0FA89B", "#E0626B"
COLORS = {"Male": TEAL, "Female": RED}
DATA_FILE = Path(__file__).parent / "bangladesh_unemployment_sample_150.xlsx"
AGE_LABELS = ["18 to 21 years", "22 to 25 years", "26 to 29 years", "30 to 35 years"]

st.markdown("""
<style>
.block-container {padding-top: 2.5rem; padding-bottom: 1rem;}
div[data-testid="stMetric"] {text-align: center; border: 1px solid #888;
    border-radius: 16px; padding: 8px;}
div[data-testid="stMetric"] > div, div[data-testid="stMetric"] label {justify-content: center;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load(source):
    data = pd.read_excel(source)
    data["Age_Group"] = pd.cut(data["Age"], [17, 21, 25, 29, 35], labels=AGE_LABELS).astype(str)
    return data


def draw(fig, title, height=290, **layout):
    fig.update_layout(title=title, height=height, margin=dict(l=10, r=10, t=50, b=10), **layout)
    st.plotly_chart(fig, config={"displayModeBar": False})


if DATA_FILE.exists():
    df = load(DATA_FILE)
else:
    upload = st.file_uploader("Upload the unemployment Excel file", type="xlsx")
    if upload is None:
        st.stop()
    df = load(upload)

left, right = st.columns([1, 2.6])

with left:
    st.title("Bangladesh Unemployment Data Analysis")
    with st.container(border=True):
        gender = st.selectbox("Gender", ["All", "Male", "Female"])
    with st.container(border=True):
        division = st.selectbox("Division", ["All"] + sorted(df["Division"].unique()))
    with st.container(border=True):
        area = st.selectbox("Area", ["All"] + sorted(df["Area"].unique()))

# Age buttons are drawn at the bottom, but their value is needed for every chart
ages = st.session_state.get("ages", [])

view = df.copy()
for column, value in [("Gender", gender), ("Division", division), ("Area", area)]:
    if value != "All":
        view = view[view[column] == value]
if ages:
    view = view[view["Age_Group"].isin(ages)]
jobless = view[view["Employment_Status"] == "Unemployed"]

rates = view.groupby("Gender")["Employment_Status"].apply(lambda s: (s == "Unemployed").mean() * 100)
gap = f"{abs(rates['Male'] - rates['Female']):.1f} pts" if len(rates) == 2 else "N/A"
rate = f"{len(jobless) / len(view) * 100:.1f}%" if len(view) else "N/A"

with right:
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Unemployed", len(jobless))
    k2.metric("Unemployment Rate", rate)
    k3.metric("Total Age Groups", view["Age_Group"].nunique())
    k4.metric("Rate Gap by Gender", gap, help="Difference between male and female unemployment rates")

    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        if jobless.empty:
            st.info("No unemployed respondents for these filters.")
        else:
            counts = jobless.groupby(["Age_Group", "Gender"]).size().reset_index(name="Unemployed")
            order = jobless["Age_Group"].value_counts().index.tolist()
            fig = px.bar(counts, x="Age_Group", y="Unemployed", color="Gender", text="Unemployed",
                         color_discrete_map=COLORS, category_orders={"Age_Group": order})
            draw(fig, "Unemployment by Age and Gender", xaxis_title="Age",
                 legend=dict(orientation="h", y=1.12, x=0, title=""))
    with c2, st.container(border=True):
        if jobless.empty:
            st.info("Change a filter to see job search duration.")
        else:
            labels = ["0-3", "4-6", "7-12", "13-18", "19-24", "25+"]
            bins = pd.cut(jobless["Job_Search_Months"], [-1, 3, 6, 12, 18, 24, float("inf")], labels=labels)
            series = bins.value_counts().reindex(labels)
            if series["25+"] == 0:
                series = series.drop("25+")
            fig = go.Figure(go.Scatter(x=series.index.astype(str), y=series.values, text=series.values,
                                       mode="lines+markers+text", textposition="top center",
                                       line=dict(color=RED, width=3)))
            draw(fig, "Unemployment by Job Search Duration", xaxis_title="Months searching",
                 yaxis_title="Unemployed", xaxis_type="category")

b1, b2, b3 = st.columns([1, 1.15, 1.15])
with b1, st.container(border=True):
    if jobless.empty:
        st.info("No data to show.")
    else:
        counts = jobless["Gender"].value_counts().reset_index()
        counts.columns = ["Gender", "Unemployed"]
        fig = px.pie(counts, names="Gender", values="Unemployed", color="Gender", color_discrete_map=COLORS)
        fig.update_traces(textinfo="value+percent")
        draw(fig, "Unemployment by Gender")
with b2, st.container(border=True):
    if jobless.empty:
        st.info("No data to show.")
    else:
        by_age = jobless["Age"].value_counts().reindex(range(18, 36), fill_value=0)
        fig = go.Figure(go.Scatter(x=by_age.index, y=by_age.values, mode="lines+markers",
                                   line=dict(color=TEAL, width=3)))
        draw(fig, "Unemployment by Single Year of Age", xaxis_title="Age", yaxis_title="Unemployed")
with b3, st.container(border=True):
    st.markdown("**Unemployment by Age**")
    st.pills("Select one or more age groups", AGE_LABELS, selection_mode="multi", key="ages")

with st.expander("See filtered data"):
    st.dataframe(view, hide_index=True)
