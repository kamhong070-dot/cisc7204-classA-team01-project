"""Proposal-aligned CISC7204 dashboard. Run: python dash_app.py."""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import Dash, Input, Output, State, dcc, html

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MONTHLY = pd.read_csv(DATA / "RQ1.csv", encoding="utf-8-sig")
ANNUAL = pd.read_csv(DATA / "RQ2.csv", encoding="utf-8-sig")
GVA = pd.read_csv(DATA / "rq2_gdp_gva_shares.csv", encoding="utf-8-sig")
COEF = pd.read_csv(DATA / "extended_coefficients.csv", encoding="utf-8-sig")
MONTHLY["date"] = pd.to_datetime(MONTHLY["year_month"] + "-01")
MONTHLY["year"] = MONTHLY["date"].dt.year
ANNUAL = ANNUAL.merge(GVA, on="year", validate="one_to_one")
assert len(MONTHLY) == 84 and len(ANNUAL) == 7

COLORS = {"pre": "#287b89", "post": "#bf9341", "context": "#a0adaa"}
SECTORS = [
    ("Gaming", "gaming_gva_share_of_gdp_pct", "gaming_employment"),
    ("Food & beverage", "fb_gva_share_of_gdp_pct", "restaurant_employment"),
    ("Wholesale & retail", "wholesale_retail_gva_share_of_gdp_pct", "retail_employment"),
]


def frame(title, note=None):
    fig = go.Figure()
    fig.update_layout(
        title={"text": title, "font": {"size": 17}},
        margin=dict(l=55, r=25, t=65, b=55),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial", color="#17363a"),
        hovermode="closest", legend=dict(orientation="h", y=1.12),
    )
    fig.update_xaxes(showgrid=False, linecolor="#d6dfdb")
    fig.update_yaxes(gridcolor="#e8eeeb", zerolinecolor="#d6dfdb")
    if note:
        fig.add_annotation(text=note, xref="paper", yref="paper", x=0, y=-.27,
                           showarrow=False, align="left", font=dict(size=11, color="#637b78"))
    return fig


def note(text, kind="info"):
    return html.Div(text, className=f"notice {kind}")


def selected(start, end, regime):
    start = pd.Timestamp(start or "2018-01-01")
    end = pd.Timestamp(end or "2024-12-31")
    m = MONTHLY.loc[MONTHLY["date"].between(start, end)].copy()
    if regime == "pre":
        m = m.loc[m["year"].between(2018, 2019)]
    elif regime == "post":
        m = m.loc[m["year"].between(2023, 2024)]
    elif regime == "context":
        m = m.loc[m["year"].between(2020, 2022)]
    complete_years = m.groupby("year").size().loc[lambda counts: counts == 12].index
    a = ANNUAL.loc[ANNUAL["year"].isin(complete_years)].copy()
    return m, a


def scatter(m):
    fig = frame("Figure 1 · Monthly arrivals and GGR by period")
    messages = []
    for name, years, color in [
        ("Pre-pandemic", (2018, 2019), COLORS["pre"]),
        ("Post-pandemic", (2023, 2024), COLORS["post"]),
    ]:
        s = m.loc[m["year"].between(*years)].sort_values("date")
        if s.empty:
            continue
        x = s["visitor_arrivals"] / 1e6
        y = s["gaming_revenue"] / 1e3
        custom = list(zip(s["year_month"], s["visitor_arrivals"], s["gaming_revenue"]))
        fig.add_trace(go.Scatter(
            x=x, y=y, mode="markers", name=f"{name} (n={len(s)})",
            marker=dict(size=9, color=color, opacity=.76),
            customdata=custom,
            hovertemplate="Month %{customdata[0]}<br>Arrivals %{customdata[1]:,.0f} visits"
                          "<br>GGR %{customdata[2]:,.0f} million MOP<extra>%{fullData.name}</extra>",
        ))
        if len(s) >= 6 and x.nunique() >= 3 and y.nunique() >= 3:
            slope, intercept = np.polyfit(x, y, 1)
            r = x.corr(y)
            xs = np.linspace(x.min(), x.max(), 80)
            fig.add_trace(go.Scatter(
                x=xs, y=slope * xs + intercept, mode="lines",
                name=f"{name} fit · r={r:.3f}", line=dict(color=color, width=3),
                hoverinfo="skip",
            ))
        else:
            messages.append(f"{name}: {len(s)} matched months; at least 6 with varying values are needed for a fitted line and correlation.")
    fig.update_xaxes(title="Visitor arrivals (million visits)")
    fig.update_yaxes(title="Monthly GGR (billion MOP)")
    if not fig.data:
        messages.append("No pre- or post-pandemic months are in this selection.")
    return fig, note(" ".join(messages), "warning") if messages else note(
        "Fitted lines and Pearson r use only the months currently selected. Association does not establish causation."
    )


def rq1_table(m):
    cells = []
    means = {}
    for name, years in [("Pre-pandemic", (2018, 2019)), ("Post-pandemic", (2023, 2024))]:
        s = m.loc[m["year"].between(*years)]
        value = s["gaming_revenue"].mean() if len(s) else np.nan
        means[name] = value
        cells.append(html.Tr([html.Td(name), html.Td(str(len(s))),
                              html.Td(f"{value:,.2f}" if pd.notna(value) else "—")]))
    pct = ((means["Post-pandemic"] / means["Pre-pandemic"]) - 1) * 100
    test = COEF.loc[(COEF.model == "interaction") & (COEF.term == "lv:post")].iloc[0]
    return html.Div([
        html.Table([html.Thead(html.Tr([html.Th("Period"), html.Th("Months"),
                                        html.Th("Mean GGR · million MOP / month")])),
                    html.Tbody(cells)], className="data-table"),
        html.P(f"Selected-period mean change: {pct:+.1f}%" if pd.notna(pct) else
               "Mean change unavailable: both periods need selected months."),
        html.P(f"Full 48-month model interaction: Δ elasticity {test.estimate:.3f}; "
               f"p={test.p:.4f}; 95% CI [{test.low:.3f}, {test.high:.3f}]. "
               "This formal test is fixed from the modeling handoff; it is not recomputed for the current filter.",
               className="subtle"),
    ])


def mean_ggr_chart(m):
    fig = frame("Pre/post mean monthly GGR")
    names, values, colors = [], [], []
    for name, years, color in [
        ("2018–2019", (2018, 2019), COLORS["pre"]),
        ("2023–2024", (2023, 2024), COLORS["post"]),
    ]:
        s = m.loc[m["year"].between(*years)]
        if len(s):
            names.append(name)
            values.append(s.gaming_revenue.mean() / 1000)
            colors.append(color)
    fig.add_trace(go.Bar(x=names, y=values, marker_color=colors,
                         hovertemplate="%{x}<br>Mean GGR %{y:.2f} billion MOP / month<extra></extra>"))
    fig.update_yaxes(title="Billion MOP per month")
    return fig


def monthly_indexed(m):
    fig = frame("Monthly arrivals and GGR · 2019 average month = 100")
    baseline = MONTHLY.loc[MONTHLY.year == 2019]
    for column, label, color, unit in [
        ("visitor_arrivals", "Visitor arrivals", COLORS["pre"], "visits"),
        ("gaming_revenue", "GGR", COLORS["post"], "million MOP"),
    ]:
        fig.add_trace(go.Scatter(
            x=m.date, y=100 * m[column] / baseline[column].mean(),
            mode="lines+markers", name=label, line=dict(color=color, width=2.5),
            customdata=list(zip(m.year_month, m[column])),
            hovertemplate="Month %{customdata[0]}<br>Index %{y:.1f}<br>Original "
                          f"%{{customdata[1]:,.0f}} {unit}<extra>%{{fullData.name}}</extra>",
        ))
    fig.update_xaxes(title="Month")
    fig.update_yaxes(title="Index (2019 average month = 100)")
    return fig


def indexed(m, a):
    fig = frame("Indexed tourism and sector turnover · 2019 = 100")
    all_monthly = MONTHLY.groupby("year", as_index=False)[["visitor_arrivals", "gaming_revenue"]].sum()
    full = ANNUAL.merge(all_monthly, on="year", validate="one_to_one")
    base = full.loc[full.year == 2019].iloc[0]
    use = full.loc[full.year.isin(a.year)] if len(a) else full.iloc[0:0]
    for col, label, color in [
        ("visitor_arrivals", "Arrivals · annual sum", COLORS["pre"]),
        ("gaming_revenue", "GGR · annual sum", COLORS["post"]),
        ("restaurant_income", "F&B turnover · annual", "#7a9d76"),
        ("retail_income", "Retail turnover · annual", "#8670a5"),
    ]:
        fig.add_trace(go.Scatter(
            x=use.year, y=100 * use[col] / base[col], mode="lines+markers", name=label,
            line=dict(color=color, width=3), customdata=use[col],
            hovertemplate="Year %{x}<br>Index %{y:.1f}<br>Original %{customdata:,.0f} "
                          + ("thousand MOP" if col in ("restaurant_income", "retail_income")
                             else "visits" if col == "visitor_arrivals" else "million MOP")
                          + "<extra>%{fullData.name}</extra>",
        ))
    fig.update_xaxes(title="Year", dtick=1)
    fig.update_yaxes(title="Index (2019 = 100)")
    return fig


def share_chart(a):
    fig = frame("Figure 2 · Direct GDP and employment shares")
    if a.empty:
        return fig
    latest = a.iloc[-1]
    names = [s[0] for s in SECTORS]
    fig.add_trace(go.Bar(
        y=names, x=[latest[s[1]] for s in SECTORS], orientation="h",
        name="Value added / GDP", marker_color=COLORS["pre"],
        hovertemplate="%{y}: %{x:.2f}% of GDP<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=names, x=[100 * latest[s[2]] / latest.total_employment for s in SECTORS],
        orientation="h", name="Employment / total", marker_color=COLORS["post"],
        hovertemplate="%{y}: %{x:.2f}% of employed persons<extra></extra>",
    ))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title="Share (%)")
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(title_text=f"Figure 2 · Direct GDP and employment shares ({int(latest.year)})")
    return fig


def share_table(a):
    header = html.Tr([html.Th(x) for x in ("Year", "Sector", "GDP share", "GDP YoY",
                                          "Employment share", "Employment YoY")])
    body = []
    full = ANNUAL.set_index("year")
    for _, row in a.iterrows():
        year = int(row.year)
        prior = full.loc[year - 1] if year - 1 in full.index else None
        for label, gva_key, emp_key in SECTORS:
            g = row[gva_key]
            e = 100 * row[emp_key] / row.total_employment
            pg = prior[gva_key] if prior is not None else np.nan
            pe = 100 * prior[emp_key] / prior.total_employment if prior is not None else np.nan
            body.append(html.Tr([html.Td(year), html.Td(label), html.Td(f"{g:.2f}%"),
                html.Td(f"{g-pg:+.2f} pp" if pd.notna(pg) else "—"),
                html.Td(f"{e:.2f}%"), html.Td(f"{e-pe:+.2f} pp" if pd.notna(pe) else "—")]))
    return html.Div([html.Table([html.Thead(header), html.Tbody(body)], className="data-table"),
                     html.P("YoY is the percentage-point change from the previous calendar year "
                            "in the full 2018–2024 source, even if that prior year is outside the filter.",
                            className="subtle")], className="table-scroll")


def recovery(a):
    fig = frame("Figure 3 · Shock and recovery · 2019 = 100")
    base = ANNUAL.loc[ANNUAL.year == 2019].iloc[0]
    visits = MONTHLY.groupby("year").visitor_arrivals.sum()
    base_visits = visits.loc[2019]
    for label, series, color in [
        ("Visitor arrivals", a.year.map(visits) / base_visits * 100, COLORS["pre"]),
        ("Gaming value added", a.gva_gaming_mop_mn / base.gva_gaming_mop_mn * 100, COLORS["post"]),
        ("Gaming employment", a.gaming_employment / base.gaming_employment * 100, "#8670a5"),
    ]:
        fig.add_trace(go.Scatter(x=a.year, y=series, mode="lines+markers", name=label,
                                 line=dict(color=color, width=3),
                                 hovertemplate="Year %{x}<br>2019 index %{y:.1f}<extra>%{fullData.name}</extra>"))
    fig.update_xaxes(title="Year", dtick=1)
    fig.update_yaxes(title="Index (2019 = 100)")
    return fig


app = Dash(__name__, title="Macao tourism & gaming · CISC7204")
server = app.server
app.layout = html.Div([
    html.Header([html.P("CISC7204 · CLASS A · TEAM 01", className="eyebrow"),
                 html.H1("Macao tourism, gaming & economic contribution"),
                 html.P("Proposal-aligned interactive evidence · 2018–2024", className="subtitle")]),
    html.Main([
        html.Div([
            html.Label("Date range"),
            dcc.DatePickerRange(id="dates", min_date_allowed="2018-01-01",
                max_date_allowed="2024-12-31", start_date="2018-01-01",
                end_date="2024-12-31", display_format="YYYY-MM-DD", updatemode="bothdates"),
            html.Label("Period"),
            dcc.Dropdown(id="period", options=[
                {"label": "All 2018–2024", "value": "all"},
                {"label": "Pre-pandemic 2018–2019", "value": "pre"},
                {"label": "Pandemic context 2020–2022", "value": "context"},
                {"label": "Post-pandemic 2023–2024", "value": "post"}], value="all", clearable=False),
            html.Button("Download filtered monthly CSV", id="export", n_clicks=0),
            dcc.Download(id="download"),
        ], className="controls"),
        html.Div(id="scope", className="scope"),
        html.Section([
            html.H2("RQ1 · Visitor volume and gaming expenditure"),
            html.Div([dcc.Graph(id="scatter"), html.Div(id="scatter-note")], className="card"),
            html.Div([
                html.Div([html.H3("Pre/post comparison"), html.Div(id="rq1-table")], className="card"),
                html.Div([dcc.Graph(id="mean-ggr")], className="card"),
            ], className="cols"),
            html.Div([dcc.Graph(id="monthly-indexed")], className="card"),
            html.Div([dcc.Graph(id="indexed")], className="card"),
            note("Nationality-based gaming revenue is unavailable in the team data. "
                 "The proposal's grouped nationality chart cannot be calculated reliably, "
                 "so no nationality values are inferred or invented.", "warning"),
        ]),
        html.Section([
            html.H2("RQ2 · Direct economic contribution"),
            html.Div([dcc.Graph(id="share-chart"), html.P(id="share-year", className="subtle")], className="card"),
            html.Div([html.H3("2018–2024 sector comparison with year-over-year changes"),
                      html.Div(id="share-table")], className="card"),
            html.Div([dcc.Graph(id="recovery")], className="card"),
            note("GDP shares use sector value added divided by production-approach GDP at current "
                 "producer prices. Wholesale & retail is combined for value added and employment; "
                 "the retail turnover series in the indexed chart is a separate source column. "
                 "These are direct industry shares, not tourist-financed shares."),
        ]),
        html.Section([
            html.H2("Model evidence and interpretation"),
            html.Div([
                html.P("The full-sample visitor–GGR elasticity change is +0.484 "
                       "(95% CI 0.175 to 0.794, p=0.0029). With separate period trends it is "
                       "+0.172 (95% CI −0.094 to 0.439, p=0.199). The apparent increase "
                       "is sensitive to trend treatment."),
                html.P("For 2023 training → 2024 testing, visitor-only regression MAE is "
                       "1,479.96 million MOP versus 795.50 for the fixed last-training-month "
                       "baseline. Inputs include observed same-month arrivals: this is conditional "
                       "prediction, not an advance forecast."),
                html.P("The visitor/local gaming split is not identified by these aggregate data. "
                       "Spending per visitor × arrivals cannot recover tourist gaming spending.")
            ], className="card"),
        ]),
        html.Footer("Sources: data/RQ1.csv, data/RQ2.csv and the modeling results in this archive. "
                    "Filter controls affect descriptive figures and tables; full-sample model estimates stay fixed."),
    ]),
])


@app.callback(
    Output("scope", "children"), Output("scatter", "figure"), Output("scatter-note", "children"),
    Output("rq1-table", "children"), Output("mean-ggr", "figure"),
    Output("monthly-indexed", "figure"), Output("indexed", "figure"),
    Output("share-chart", "figure"), Output("share-year", "children"),
    Output("share-table", "children"), Output("recovery", "figure"),
    Input("dates", "start_date"), Input("dates", "end_date"), Input("period", "value"),
)
def update(start, end, regime):
    m, a = selected(start, end, regime)
    sc, sc_note = scatter(m)
    latest = f"Bars show {int(a.year.max())}, the latest year in this selection." if len(a) else (
        "No annual sector observations match this selection.")
    return (
        f"Selected: {len(m)} matched months; {len(a)} complete calendar years with annual "
        "sector data. Annual figures include only years with all 12 months selected.",
        sc, sc_note, rq1_table(m), mean_ggr_chart(m), monthly_indexed(m),
        indexed(m, a), share_chart(a), latest,
        share_table(a), recovery(a),
    )


@app.callback(Output("download", "data"), Input("export", "n_clicks"),
              State("dates", "start_date"), State("dates", "end_date"),
              State("period", "value"), prevent_initial_call=True)
def export_monthly(_clicks, start, end, regime):
    m, _ = selected(start, end, regime)
    return dcc.send_data_frame(m[["year_month", "visitor_arrivals", "hotel_occupancy",
                                   "gaming_revenue"]].to_csv, "filtered_RQ1.csv", index=False)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7860, debug=False)
