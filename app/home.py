import streamlit as st

st.set_page_config(
    page_title="WellnessPulse Chicago",
    page_icon="📊",
    layout="wide"
)

st.title("WellnessPulse Chicago")
st.subheader("Client Retention Predictor")
data = st.file_uploader("Upload your studio attendance data to understand retention and identify clients who may need re-engagement.")
if data is not None:
    st.write(
        "Upload your studio attendance data to understand retention "
        "and identify clients who may need re-engagement."
    )