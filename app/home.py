import hmac
import os
from pathlib import Path
import sys

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analytics.run import analyze
from app.import_page import import_page
from app.views import overview, outreach, retention, segment_view
from ingest.demo import load_demo


st.set_page_config(page_title="WellnessPulse Chicago", page_icon="🌿", layout="wide")
st.html(ROOT / "app/style.css")
state = st.session_state
PAGES = {
    "Overview": "space_dashboard", "Returning clients": "monitoring", "Follow-ups": "group",
    "Classes & instructors": "calendar_month", "Compare studios": "location_on",
    "Import data": "upload_file", "Plans & access": "key",
}


@st.cache_resource(show_spinner="Loading the five-studio demo…")
def synthetic_data():
    # Only the public, bundled simulation is shared across sessions.
    return load_demo()


def navigate(page):
    state.page = page


def reset():
    state.clear()


def access_settings():
    st.title("Plans & access")
    st.caption("Pilot pricing · Monthly estimates per location")
    free, pro = st.columns(2)
    with free.container(border=True):
        st.subheader("Free · $0")
        st.write("One location, attendance trends, cancellation metrics, group summaries "
                 "and up to ten rule-based follow-ups.")
    with pro.container(border=True):
        st.subheader("Pro · $19–49")
        st.write("All locations, full breakdowns, return trends by start month, estimated risks, all flagged "
                 "clients and the downloadable follow-up list.")
    if state.get("unlocked"):
        st.success("Pro access is active for this session.")
        if st.button("Lock Pro"):
            state.unlocked = False
            st.rerun()
        return
    configured = os.environ.get("WELLNESS_PRO_CODE")
    if not configured:
        try:
            configured = st.secrets.get("WELLNESS_PRO_CODE")
        except StreamlitSecretNotFoundError:
            configured = None
    if not configured:
        st.info("Try Pro with sample data. For uploaded files, ask your host to set WELLNESS_PRO_CODE in the "
                "environment or Streamlit secrets to enable Pro for uploads.")
        return
    with st.form("pro", clear_on_submit=True):
        code = st.text_input("Pro access code", type="password")
        if st.form_submit_button("Unlock Pro"):
            if hmac.compare_digest(code.encode(), str(configured).encode()):
                state.unlocked = True
                st.rerun()
            st.error("Check the access code and try again.")


def main():
    page = state.get("page", "Overview")
    demo = "dataset" not in state
    with st.sidebar:
        st.html('<div class="brand">Wellness<span>Pulse</span></div><div class="city">CHICAGO</div>')
        for name, icon in PAGES.items():
            if name in ("Overview", "Classes & instructors", "Import data"):
                group = {"Overview": "Clients", "Classes & instructors": "Compare",
                         "Import data": "Settings"}[name]
                st.html(f'<div class="smallcap">{group.upper()}</div>')
            st.button(name, icon=f":material/{icon}:", width="stretch",
                      type="primary" if page == name else "secondary",
                      on_click=navigate, args=(name,))
        st.divider()
        if demo:
            st.caption("Sample data · 5 fictional studios")
            pro = st.toggle("Preview Pro", value=True)
        else:
            pro = state.get("unlocked", False)
            st.caption("Your session · " + ("Pro" if pro else "Free"))
            st.button("Clear session", icon=":material/delete:", on_click=reset)
        st.divider()
        st.caption("Built by Shadabuddin Mohammed  \nChiEAC Data Science Fellow")

    if page != "Overview":
        st.button("Back to overview", icon=":material/arrow_back:", on_click=navigate, args=("Overview",))
    if page == "Import data":
        data = import_page()
        if data is not None:
            unlocked = state.get("unlocked", False)
            state.clear()
            state.update(dataset=data, unlocked=unlocked, page="Overview", imported=True)
            st.rerun()
        return
    if page == "Plans & access":
        access_settings()
        return

    data = synthetic_data() if demo else state.dataset
    locations = sorted(data.visits.location.unique())
    title, picker = st.columns([2, 1], vertical_alignment="center")
    with title:
        st.html('<div class="eyebrow">' + ("SAMPLE DATA" if demo else "YOUR DATA")
                + (" &nbsp; / &nbsp; PRO" if pro else " &nbsp; / &nbsp; FREE") + '</div>')
        st.title(page)
    with picker:
        if page == "Compare studios" and pro:
            place = None
            st.caption("All studios")
        else:
            choices = [None, *locations] if pro and len(locations) > 1 else locations
            place = st.selectbox("Studio", choices, format_func=lambda value: value or "All studios",
                                 disabled=len(choices) == 1, key="studio_pro" if pro else "studio_free")
    if state.pop("imported", False):
        st.success(f"Bookings loaded — {len(data.visits):,}. Clients with visits — {len(data.clients):,}. "
                   + " ".join(data.notes))
    if not pro and len(locations) > 1:
        st.caption("Free displays one studio at a time. Pro adds the combined view.")
    if state.get("analysis_for", False) != place:
        subset = data.visits if place is None else data.visits[data.visits.location == place]
        if not subset.booking_status.eq("attended").any():
            st.info("There are no attended visits here. Choose another studio.")
            return
        with st.spinner("Counting visits and returning clients…"):
            state.metrics = analyze(subset, data.clients)
        state.analysis_for = place
    metrics = state.metrics
    end = metrics["features"].cutoff.max()
    period = f"{end:%B %Y}" if end.is_month_end else f"Through {end:%B} {end.day}, {end:%Y} (partial month)"
    st.caption(f"{period} · Chicago time")
    if demo and page == "Overview":
        st.write("Explore five fictional studios. Pick one above or use your own attendance file.")

    if page == "Overview":
        overview(metrics, pro, navigate, demo)
    elif page == "Returning clients":
        retention(metrics, pro)
    elif page == "Follow-ups":
        outreach(metrics, pro, data.contacts)
    else:
        segment_view(metrics, pro, locations=page == "Compare studios")


main()
