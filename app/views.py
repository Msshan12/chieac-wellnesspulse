from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.charts import TEAL, cohort_heatmap, plot, trend
from risk.model import at_risk


def percent(value):
    return "—" if pd.isna(value) else f"{value:.1%}"


def cards(items):
    cells = "".join(
        f'<div class="stat"><strong>{escape(title)}</strong><b>{escape(value)}</b>'
        f'<small>{escape(note)}</small></div>' for title, value, note in items
    )
    st.html(f'<div class="statgrid">{cells}</div>')


def overview(metrics, pro, navigate, demo):
    monthly = metrics["monthly"]
    current = monthly.iloc[-1]
    _, count = at_risk(metrics["features"], pro)
    returned = ("No visits to compare from last month" if pd.isna(current.retention)
                else f"{current.retained:,} of last month’s {current.previous_active:,} clients came back")
    cards([
        ("Clients who visited", f"{current.active:,}", f"{current.visits:,} visits in total"),
        ("Returned from last month", percent(current.retention), returned),
        ("Missed bookings", f"{current.missed:,}",
         "No bookings after early cancellations" if pd.isna(current.no_show_rate)
         else f"{percent(current.no_show_rate)} of bookings after excluding early cancellations"),
    ])
    actions = st.columns(3)
    destinations = [("See return trends", "Returning clients", "monitoring"),
                    ("Review follow-ups", "Follow-ups", "group")]
    if demo:
        destinations.append(("Use my own data", "Import data", "upload_file"))
    for column, (label, page, icon) in zip(actions, destinations):
        column.button(label, icon=f":material/{icon}:", width="stretch", on_click=navigate, args=(page,))
    with st.container(border=True, key="linepanel"):
        st.subheader("Attendance by month")
        options = {"Clients": "active", "Visits": "visits", "Visits per client": "visits_per_client"}
        choice = st.segmented_control("Measure", list(options), default="Clients", required=True,
                                      label_visibility="collapsed")
        st.caption({"Clients": "Each person counts once per month, even if they visited several times.",
                    "Visits": "Every attended booking counts as one visit.",
                    "Visits per client": "Total visits divided by the number of clients who attended."}[choice])
        if len(monthly) > 1:
            trend(monthly, options[choice], choice)
        else:
            st.info("Add another month of bookings to see a trend.")
    with st.expander("How many bookings were canceled or missed?"):
        values = [current.visits, current.early, current.late, current.missed]
        total = sum(values)
        if total:
            st.write(f"**{total:,} bookings** in {current.month_start:%B %Y}")
            for label, value in zip(["Attended", "Canceled early", "Canceled late", "Missed without canceling"], values):
                st.progress(float(value / total), text=f"{label} · {value:,} of {total:,}")
            st.caption(f"Cancellation rate {percent(current.cancellation_rate)} · "
                       f"Late cancellation rate {percent(current.late_cancel_rate)} · "
                       f"No-show rate {percent(current.no_show_rate)}. "
                       "The last two rates exclude early cancellations.")
        else:
            st.info("No bookings this month.")
    features = metrics["features"]
    gaps = metrics["gaps"]
    with st.expander("Visit patterns and plan usage"):
        st.caption("Days between attended visits across the selected history")
        if not gaps.empty:
            plot(go.Figure(go.Bar(x=gaps.days, y=gaps.intervals, marker_color=TEAL)), 200)
        else:
            st.write("No repeat visits yet.")
        usage = features.utilization.dropna()
        if usage.empty:
            st.caption("Add plan dates and expected visits to see utilization.")
        else:
            st.write(f"Median plan usage is {usage.median():.0%} across {len(usage):,} plans. "
                     "Unlimited plans use the group median as the benchmark.")
    if pro:
        from app.report import monthly_summary

        cutoff = features.cutoff.max()
        st.download_button(
            "Download monthly PDF", lambda: monthly_summary(monthly, cutoff, count),
            "wellnesspulse_summary.pdf", "application/pdf", icon=":material/download:", on_click="ignore",
        )


def retention(metrics, pro):
    st.write("Retention means the share of last month’s clients who visited again this month. "
             "For example, if 8 of 10 came back, retention is 80%.")
    with st.container(border=True):
        choice = st.segmented_control("Trend", ["Monthly retention", "Weekly clients", "Monthly clients"],
                                      required=True, default="Monthly retention")
        if choice == "Weekly clients":
            trend(metrics["weekly"], "active", choice)
        elif choice == "Monthly clients":
            trend(metrics["monthly"], "active", choice)
        elif len(metrics["monthly"]) > 1:
            trend(metrics["monthly"], "retention", choice)
        else:
            st.info("Add a previous month to see returning clients.")
    if not pro:
        st.info("Pro shows when new clients come back after their first visit.")
        return
    with st.container(border=True):
        st.subheader("The first 90 days")
        st.caption("Share of new clients who returned in each window after their first visit.")
        early = metrics["early_retention"]
        if early.empty:
            st.info("At least 30 days of follow-up are needed.")
        else:
            fig = go.Figure(go.Bar(
                x=[f"Days {n-29}–{n}" for n in early.days], y=early.retention,
                text=[f"{x:.1%}" for x in early.retention], textposition="outside",
                marker_color=TEAL, width=.48, customdata=early.eligible,
                hovertemplate="%{y:.1%} of %{customdata} eligible clients<extra></extra>",
            ))
            fig.update_yaxes(tickformat=".0%", range=[0, 1.16])
            plot(fig, 215)
    with st.expander("Compare clients by the month they started"):
        st.caption("Darker squares mean more people came back. +1 means one month after the first visit.")
        st.caption("Each row starts with a group of new clients. Columns show the share who returned "
                   "in each later month. Blanks need more follow-up.")
        cohort_heatmap(metrics["cohorts"])
        cohorts = metrics["cohorts"]
        if not cohorts.empty:
            if st.checkbox("Show one group in a line chart"):
                cohort = st.selectbox("First month", sorted(cohorts.cohort.unique()),
                                      format_func=lambda month: pd.Timestamp(month).strftime("%B %Y"))
                selected = cohorts[cohorts.cohort == cohort]
                curve = go.Figure(go.Scatter(
                    x=selected.k, y=selected.retention, mode="lines+markers",
                    line_color=TEAL, hovertemplate="%{y:.1%}<extra></extra>",
                ))
                curve.update_xaxes(dtick=1, title="Months since first visit")
                curve.update_yaxes(tickformat=".0%", range=[0, 1.05])
                plot(curve)


def csv_download(frame):
    # Prevent spreadsheet programs interpreting a contact or instructor as a formula.
    safe = frame.copy()
    for column in safe.select_dtypes(include=["object", "string"]):
        safe[column] = safe[column].map(
            lambda value: "'" + value if isinstance(value, str)
            and value.lstrip().startswith(("=", "+", "-", "@")) else value
        )
    return safe.to_csv(index=False).encode("utf-8-sig")


def outreach(metrics, pro, contacts):
    ranked, count = at_risk(metrics["features"], pro)
    if ranked.empty:
        st.success("No clients need a follow-up based on these visits.")
        return
    st.write(f"**{count:,} clients to review** across all months, including people who stopped visiting "
             "before this month. Select a client to see why they appear here.")
    if pro:
        st.caption("The score estimates the chance of no visits in 45 days. It was trained on "
                   "synthetic studios. Review each suggestion before reaching out.")
    else:
        st.info(f"Free shows up to 10 of {count:,} clients flagged by rules. Pro adds scores and CSV export.")
    recent = st.toggle("Only clients seen in the past 45 days", value=False)
    if recent:
        active = metrics["features"].query("recency <= 45").client_id
        ranked = ranked[ranked.client_id.isin(active)]
    if ranked.empty:
        st.info("No clients in this selection. Switch off the recent visit filter to see all flags.")
        return
    names = contacts.loc[ranked.client_id].reset_index()
    report = ranked.merge(names, on="client_id", validate="one_to_one").rename(
        columns={"client": "Client", "email": "Email", "phone": "Phone"}
    )
    visible = ["Client", "Last visit", "Reason", "Suggested action", "Signals"]
    if pro:
        visible.insert(1, "Risk (%)")
        export = report[visible + ["Email", "Phone"]]
        st.caption("The download includes available emails and phone numbers. Keep it private.")
        st.download_button("Download follow-up list (CSV)", csv_download(export),
                           "wellnesspulse_outreach.csv", "text/csv", type="primary",
                           icon=":material/download:", on_click="ignore")
    st.caption(f"{len(report):,} clients · Select a row for details")
    selection = st.dataframe(
        report[visible], hide_index=True, selection_mode="single-row", on_select="rerun",
        column_config={
            "Risk (%)": st.column_config.ProgressColumn("Risk", min_value=0, max_value=100, format="%.1f%%"),
            "Reason": st.column_config.TextColumn(width="large"),
            "Suggested action": st.column_config.TextColumn(width="medium"),
        },
        height=min(440, len(report) * 38 + 42),
    )
    selected = selection.selection.rows
    row = report.iloc[selected[0] if selected and selected[0] < len(report) else 0]
    with st.container(border=True):
        st.text(row["Client"])
        st.text(row["Reason"])
        st.text(row["Suggested action"])


def segment_view(metrics, pro, locations=False):
    if locations and not pro:
        st.info("Pro combines locations and compares studios side by side.")
        return
    if locations:
        st.write("Compare attendance at each studio for the latest month.")
        table = metrics["locations"].copy()
        table["no_show_rate"] = table.no_show_rate.map(percent)
        st.dataframe(table.rename(columns={"location": "Studio", "active": "Active clients",
                                           "visits": "Visits", "no_show_rate": "No-show rate"}),
                     hide_index=True)
        dimension = "location"
    else:
        st.write("Choose what to compare, then pick the month when clients returned.")
        options = {"Class": "class_name", "Instructor": "instructor", "Time slot": "time_slot"}
        option = st.segmented_control("Group by", list(options), default="Class", required=True)
        dimension = options[option]
    data = metrics["breakdowns"]
    data = data[data.dimension == dimension]
    if data.empty:
        st.info("Include instructors and at least two months of attendance to compare groups."
                if dimension == "instructor" else "Include two months of attendance to see return rates.")
        return
    st.subheader("Who came back the next month?")
    st.caption("Each client belongs to their most frequent group last month. A return is any attended "
               "visit this month within the selected studios.")
    months = sorted(metrics["monthly"].month_start.iloc[1:], reverse=True)
    month = st.selectbox("Return month", months, format_func=lambda m: pd.Timestamp(m).strftime("%B %Y"),
                         disabled=not pro)
    current = data[data.month_start == month].copy()
    if current.empty:
        st.info("No prior-month attendees for this comparison.")
        return
    if not pro:
        current = current.head(3)
        st.caption("Free shows the three largest groups for the latest available month.")
    plotted = current.head(12).iloc[::-1]
    fig = go.Figure(go.Bar(
        x=plotted.retention, y=plotted.segment, orientation="h", marker_color=TEAL,
        text=plotted.retention.map(percent), textposition="auto", hovertemplate="%{x:.1%}<extra></extra>",
    ))
    fig.update_xaxes(range=[0, 1], tickformat=".0%")
    fig.update_yaxes(type="category")
    plot(fig, max(165, len(plotted) * 38 + 52))
    current["retention"] = current.retention.map(percent)
    st.dataframe(current[["segment", "clients", "returned", "retention"]].rename(columns={
        "segment": "Group", "clients": "Previous clients", "returned": "Returned", "retention": "Retention",
    }), hide_index=True)
