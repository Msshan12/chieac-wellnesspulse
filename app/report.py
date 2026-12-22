"""Generate the Pro aggregate handout entirely in memory."""

from io import BytesIO

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, StrMethodFormatter


def monthly_summary(monthly, cutoff, at_risk_count):
    current = monthly.iloc[-1]
    dark = "#103e36"
    teal = "#197968"
    fig = Figure(figsize=(8.5, 11), facecolor="#f7f8f5")
    fig.text(.08, .93, "WellnessPulse Chicago", color=teal, weight="bold", size=14)
    fig.text(.08, .86, f"{cutoff:%B %Y} attendance", color=dark, size=28)
    fig.text(.08, .82, f"Selected studios  /  Through {cutoff:%B %d, %Y}", color=dark, size=11)
    stats = [
        ("Active clients", f"{current.active:,}"),
        ("Attended visits", f"{current.visits:,}"),
        ("Retention", "—" if pd.isna(current.retention) else f"{current.retention:.1%}"),
    ]
    for i, (label, value) in enumerate(stats):
        x = .08 + .3 * i
        fig.text(x, .735, label, color=dark, size=12)
        fig.text(x, .68, value, color=teal, weight="bold", size=23)
    recent = monthly.tail(12)
    ax = fig.subplots()
    ax.set_position([.135, .38, .76, .215])
    ax.bar(recent.month_start.dt.strftime("%b %y"), recent.active, color=teal, width=.64)
    ax.set_title("Monthly active clients", loc="left", pad=16, color=dark, size=13)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.tick_params(axis="both", labelsize=8, colors=dark, length=0, pad=6)
    ax.spines[:].set_visible(False)
    fig.text(.08, .28, "Bookings and follow-up", weight="bold", color=dark, size=14)
    fig.text(.08, .23, f"{current.missed:,} no-shows     /     {current.late:,} late cancellations"
             f"     /     {current.early:,} early cancellations", color=dark, size=11)
    fig.text(.08, .17, f"{at_risk_count:,} clients flagged across the full history. Review reasons in Follow-ups "
             "before outreach.", color=dark, size=10)
    fig.text(.08, .08, "Retention uses the previous month’s active clients. Scores use synthetic training data.",
             color=teal, size=9)
    output = BytesIO()
    fig.savefig(output, format="pdf")
    return output.getvalue()
