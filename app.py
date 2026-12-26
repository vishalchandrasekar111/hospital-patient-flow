"""Local Streamlit entry point for the synthetic patient-flow study."""

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Patient Flow | Research", layout="wide", initial_sidebar_state="expanded")

from dashboard import overview, arrivals, specialty, uncertainty, surge, performance


PAGES = {
    "Overview": overview,
    "Patient Arrival Forecasting": arrivals,
    "Specialty Forecasting": specialty,
    "Uncertainty Analysis": uncertainty,
    "Patient Surge Detection": surge,
    "Model Performance": performance,
}

st.markdown("""
<style>
 .block-container {max-width: 1440px; padding: 2.4rem 3vw 3rem;}
 [data-testid="stSidebar"] {min-width: 270px;}
 [data-testid="stSidebar"] [role="radiogroup"] {gap: .38rem;}
 [data-testid="stSidebar"] [role="radiogroup"] label {padding: .5rem .4rem; border-radius: .5rem;}
 [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#1D4862;}
 [data-testid="stMetric"] {background:white; padding:1rem 1.2rem; border:1px solid #DFE9EF;
    border-radius:12px; border-top:3px solid #00847F; min-height:105px;}
 [data-testid="stMetricValue"] {font-size:1.68rem; font-weight:650;}
 [data-testid="stMetricLabel"] {height:auto; min-height:1.5rem;}
 [data-testid="stMetricLabel"] p {white-space:normal; overflow:visible; line-height:1.35;}
 [data-testid="stPlotlyChart"] {background:white; border:1px solid #DFE9EF; border-radius:12px;
    overflow:hidden;}
 h1 {font-size:2rem; letter-spacing:-.045em; padding:.2rem 0 .4rem;}
 h2, h3 {letter-spacing:-.025em;}
 .eyebrow {color:#006D69; font-size:.76rem; font-weight:700; letter-spacing:.1em;}
 .brand {font-size:1.45rem; font-weight:700; letter-spacing:-.04em;}
 .brand small {display:block; font-size:.78rem; font-weight:500; color:#73E2D7; letter-spacing:.06em;}
 @media(max-width: 1050px) {.block-container {padding-left:1.4rem; padding-right:1.4rem;}
 [data-testid="stMetric"] {padding:.75rem;} [data-testid="stMetricValue"] {font-size:1.35rem;}}
 @media(max-width: 930px) {
   [data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
   [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width:calc(50% - .6rem);}
   [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has([data-testid="stPlotlyChart"]) {min-width:100%;}
 }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown('<div class="brand">Patient Flow<small>UCL PATIENTFLOW · RESEARCH</small></div>',
                unsafe_allow_html=True)
    st.divider()
    page = st.radio("Navigation", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.caption("Synthetic inpatient arrivals · 2031")
    st.caption("March–August training\n\nSeptember validation\n\nOctober–December final test")
    st.caption("Research only. Dates are fictional.")

st.markdown('<div class="eyebrow">SYNTHETIC RESEARCH DATA &nbsp; / &nbsp; 2031</div>',
            unsafe_allow_html=True)
st.title(page)
try:
    PAGES[page]()
except FileNotFoundError as error:
    st.error(f"Missing input file {error.filename}. Restore the dataset or report using docs/dashboard.md.")
except (ValueError, KeyError, pd.errors.ParserError) as error:
    st.error(f"Unable to display this view. Check the input files and selections. {error}")
