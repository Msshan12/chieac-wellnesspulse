import plotly.graph_objects as go
import streamlit as st

TEAL = "#197968"


def plot(fig, height=280):
    fig.update_layout(
        autosize=True, height=height, margin=dict(l=8, r=10, t=12, b=5),
        font=dict(family="Arial, sans-serif", size=12, color="#526f66"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified", showlegend=False, separators=".,",
    )
    fig.update_xaxes(showgrid=False, zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="#e7eeea", zeroline=False, automargin=True)
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False}, width="stretch")


def trend(frame, field, label):
    periods = frame.iloc[:, 0]
    percent = field == "retention"
    fmt = ".1%" if percent else ",.1f" if field == "visits_per_client" else ",.0f"
    fig = go.Figure(go.Scatter(
        x=periods, y=frame[field], mode="lines+markers", name=label,
        line=dict(color=TEAL, width=3), marker=dict(size=5),
        fill="tozeroy", fillcolor="rgba(25,121,104,.09)",
        hovertemplate="%{y:" + fmt + "}<extra></extra>",
    ))
    weekly = periods.name == "week_start"
    fig.update_xaxes(tickformat="%b %d" if weekly else "%b ’%y", hoverformat="%b %d, %Y", nticks=7)
    if len(periods) < 7:
        fig.update_xaxes(tickmode="array", tickvals=periods.tolist())
    fig.update_yaxes(rangemode="tozero", tickformat=".0%" if percent else ",~g", nticks=5)
    plot(fig)


def cohort_heatmap(data):
    if data.empty:
        st.info("Include at least two complete months for a cohort comparison.")
        return
    grid = data.pivot(index="cohort", columns="k", values="retention")
    fig = go.Figure(go.Heatmap(
        z=grid.to_numpy(), x=[f"+{month}" for month in grid.columns],
        y=grid.index.strftime("%b %Y"), zmin=0, zmax=1, xgap=2, ygap=2,
        colorscale=["#eef4e8", "#98d6b7", "#166c5a"], showscale=False,
        hovertemplate="%{y} · month %{x} · %{z:.1%}<extra></extra>", hoverongaps=False,
        texttemplate="%{z:.0%}",
    ))
    fig.update_xaxes(type="category")
    fig.update_yaxes(autorange="reversed")
    plot(fig, max(170, len(grid) * 30 + 55))
