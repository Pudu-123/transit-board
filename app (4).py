import dash
import dash_bootstrap_components as dbc
from dash import dcc, html, Input, Output, State, dash_table, ctx
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
import random

# ── Try to start the real GTFS collector ─────────────────────────────────────
try:
    from gtfs_collector import start_collector, get_live_vehicles, get_stats
    start_collector()
    LIVE_DATA = True
except Exception:
    LIVE_DATA = False

    def get_live_vehicles():
        return []

    def get_stats():
        return {}

# ── App init ──────────────────────────────────────────────────────────────────
app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        dbc.icons.FONT_AWESOME,
        "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700"
        "&family=JetBrains+Mono:wght@400;500&display=swap",
    ],
    suppress_callback_exceptions=True,
    title="Delhi Transit Dashboard",
)
server = app.server

# ── Colours ───────────────────────────────────────────────────────────────────
BG      = "transparent"
CARD_BG = "#ffffff"
CARD2   = "#f9fafb"
BORDER  = "#e5e7eb"
IND     = "#3b82f6"
IND_L   = "#60a5fa"
CYAN    = "#ec4899"
GREEN   = "#10b981"
RED     = "#ef4444"
AMBER   = "#f59e0b"
PURPLE  = "#8b5cf6"
TXT     = "#111827"
MUTED   = "#6b7280"
DIM     = "#9ca3af"
F_BODY  = "'Inter', sans-serif"
F_MONO  = "'JetBrains Mono', monospace"


def rgb(h):
    h = h.lstrip("#")
    return ",".join(str(int(h[i:i+2], 16)) for i in (0, 2, 4))


# ── Static / fallback mock data ───────────────────────────────────────────────
DATES   = [(datetime(2025, 5, 22) - timedelta(days=6-i)).strftime("%b %d") for i in range(7)]
OTP     = [71.2, 73.5, 72.0, 74.8, 73.2, 75.1, 72.6]
DELAY   = [7.1, 6.4, 7.8, 6.2, 7.0, 6.5, 6.8]
ROUTES_DELAY = {"Route 202": 12.4, "Route 303": 9.1, "Route 404": 6.8,
                "Route 101": 4.3, "Route 505": 3.2}

TRIPS_DF = pd.DataFrame([
    {"Trip ID": "DL-101-07", "Route": "101", "Direction": "North",
     "Status": "On Time", "Delay": "+2 min", "Updated": "10:24 AM"},
    {"Trip ID": "DL-202-11", "Route": "202", "Direction": "East",
     "Status": "Delayed", "Delay": "+15 min", "Updated": "10:24 AM"},
    {"Trip ID": "DL-303-15", "Route": "303", "Direction": "South",
     "Status": "Delayed", "Delay": "+7 min",  "Updated": "10:23 AM"},
    {"Trip ID": "DL-404-09", "Route": "404", "Direction": "West",
     "Status": "On Time", "Delay": "+1 min",  "Updated": "10:23 AM"},
    {"Trip ID": "DL-505-12", "Route": "505", "Direction": "North",
     "Status": "On Time", "Delay": "+3 min",  "Updated": "10:22 AM"},
])

ALERTS = [
    {"sev": "high", "icon": "fa-triangle-exclamation",
     "title": "High Delay — Route 202", "body": "Avg delay 18.5 min", "time": "10:15 AM"},
    {"sev": "med",  "icon": "fa-circle-exclamation",
     "title": "Trip Skip Detected",    "body": "DL-303-15 skipped 3 stops", "time": "10:07 AM"},
    {"sev": "low",  "icon": "fa-circle-info",
     "title": "Data Quality Warning",  "body": "Missing GPS, Route 404",  "time": "09:58 AM"},
    {"sev": "ok",   "icon": "fa-circle-check",
     "title": "Schedule Updated",      "body": "Route 505 refreshed",     "time": "09:30 AM"},
]


# ── Chart helpers ─────────────────────────────────────────────────────────────
def _base(h=200):
    return dict(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=MUTED, family=F_BODY, size=11),
        margin=dict(l=38, r=12, t=16, b=28), height=h,
        xaxis=dict(showgrid=False, tickfont=dict(size=10, color=MUTED),
                   zeroline=False, linecolor=BORDER),
        yaxis=dict(showgrid=True, gridcolor=BORDER,
                   tickfont=dict(size=10, color=MUTED), zeroline=False),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=10, color=TXT),
                    orientation="h", yanchor="bottom", y=1.04),
        hovermode="x unified",
        hoverlabel=dict(bgcolor=CARD_BG, font_color=TXT, font_size=11,
                        font_family=F_BODY, bordercolor=BORDER),
    )


def chart_otp():
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=DATES, y=OTP, name="On-Time %", mode="lines+markers",
        line=dict(color=IND_L, width=2.5, shape="spline"),
        marker=dict(size=6, color=IND, line=dict(color=CARD_BG, width=2)),
        fill="tozeroy", fillcolor=f"rgba({rgb(IND)},0.1)",
    ))
    lo = _base(200); lo["yaxis"]["range"] = [60, 85]
    fig.update_layout(**lo)
    return fig


def chart_delay():
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=DATES, y=DELAY, name="Avg Delay (min)", mode="lines+markers",
        line=dict(color=CYAN, width=2.5, shape="spline"),
        marker=dict(size=6, color=CYAN, line=dict(color=CARD_BG, width=2)),
        fill="tozeroy", fillcolor=f"rgba({rgb(CYAN)},0.08)",
    ))
    fig.update_layout(**_base(200))
    return fig


def chart_donut():
    fig = go.Figure(go.Pie(
        labels=["< 5 min", "5–10 min", "10–20 min", "20–30 min", "> 30 min"],
        values=[42, 24, 18, 9, 7], hole=0.62,
        marker=dict(colors=[GREEN, IND_L, AMBER, "#f97316", RED],
                    line=dict(color=CARD_BG, width=3)),
        textinfo="percent", textfont=dict(size=10, color=TXT),
        insidetextorientation="radial",
        hovertemplate="%{label}<br>%{percent}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=MUTED, family=F_BODY, size=10),
        margin=dict(l=0, r=0, t=10, b=0), height=200, showlegend=True,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=9, color=MUTED),
                    x=1, y=0.5, xanchor="left"),
    )
    return fig


def chart_routes():
    routes = list(ROUTES_DELAY.keys())
    delays = list(ROUTES_DELAY.values())
    mx = max(delays)
    colors = [RED if d == mx else AMBER if d > 7 else IND_L for d in delays]
    fig = go.Figure(go.Bar(
        y=routes, x=delays, orientation="h",
        marker=dict(color=colors, line=dict(color="rgba(0,0,0,0)")),
        opacity=0.9,
        text=[f"{d} min" for d in delays],
        textfont=dict(size=10, color=MUTED), textposition="outside",
        hovertemplate="%{y}<br>%{x} min<extra></extra>",
    ))
    fig.update_layout(**_base(200))
    fig.update_layout(xaxis=dict(range=[0, 16], showgrid=True),
                      yaxis=dict(showgrid=False))
    return fig


def chart_map(vehicles=None):
    """Build live map. Uses real vehicles if available, else mock data."""
    if vehicles and len(vehicles) > 0:
        df = pd.DataFrame(vehicles)
        # filter to Delhi bounding box
        df = df[
            df["latitude"].between(28.40, 28.90) &
            df["longitude"].between(76.80, 77.55)
        ].head(200)

        if len(df) == 0:
            df = _mock_map_df()
        else:
            df["label"] = df["vehicle_id"].fillna("?").str[:8]
            df["status"] = df["speed"].apply(
                lambda s: "Stopped" if (s is not None and float(s) < 2)
                          else "Active"
            )
    else:
        df = _mock_map_df()

    cmap = {"Active": GREEN, "Stopped": RED, "Delayed": RED}
    status_col = df["status"] if "status" in df.columns else ["Active"] * len(df)
    label_col  = df["label"]  if "label"  in df.columns else df.get("id", ["?"] * len(df))

    fig = go.Figure()
    fig.add_trace(go.Scattermapbox(
        lat=df["latitude"], lon=df["longitude"],
        mode="markers+text",
        marker=dict(size=12, color=[cmap.get(s, GREEN) for s in status_col],
                    opacity=0.85),
        text=label_col, textposition="top right",
        hovertext=[f"{l} — {s}" for l, s in zip(label_col, status_col)],
        hoverinfo="text", name="Vehicles",
    ))
    fig.update_layout(
        mapbox=dict(style="carto-positron",
                    center=dict(lat=28.62, lon=77.22), zoom=11),
        margin=dict(r=0, t=0, l=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=TXT, size=10)),
        height=390,
    )
    return fig


def _mock_map_df():
    return pd.DataFrame({
        "latitude":  [28.6139, 28.6304, 28.6129, 28.6220, 28.6450,
                      28.5980, 28.6320, 28.6055],
        "longitude": [77.2090, 77.2177, 77.2295, 77.2100, 77.2210,
                      77.2380, 77.1990, 77.2550],
        "label":     ["U-01", "U-02", "U-03", "U-04",
                      "U-05", "U-06", "U-07", "U-08"],
        "status":    ["Active", "Stopped", "Active", "Active",
                      "Active", "Stopped", "Active", "Active"],
    })


# ── UI components ─────────────────────────────────────────────────────────────
def card(children, extra=None):
    s = {
        "backgroundColor": "rgba(255,255,255,0.8)",
        "backdropFilter": "blur(12px)",
        "border": f"1px solid {BORDER}",
        "borderRadius": "14px",
        "padding": "20px",
        "height": "100%",
        "transition": "all 0.3s cubic-bezier(0.4,0,0.2,1)",
        "position": "relative",
        "overflow": "hidden",
        "boxShadow": "0 2px 10px 0 rgba(0,0,0,0.03)",
    }
    if extra:
        s.update(extra)
    return html.Div(children, className="dash-card", style=s)


def head(label, right=None):
    return html.Div([
        html.Span(label, style={"fontSize": "13px", "fontWeight": 600,
                                "color": TXT, "fontFamily": F_BODY}),
        html.Span(right, style={"fontSize": "11px", "color": IND,
                                "fontFamily": F_MONO, "cursor": "pointer"})
        if right else html.Span(),
    ], style={"display": "flex", "justifyContent": "space-between",
              "alignItems": "center", "marginBottom": "14px"})


def kpi_tile(icon, color, label, value, delta, up=True):
    dc = GREEN if up else RED
    di = "fa-arrow-up" if up else "fa-arrow-down"
    return html.Div([
        html.Div(
            html.I(className=f"fa-solid {icon}",
                   style={"color": color, "fontSize": "20px"}),
            style={"display": "flex", "alignItems": "center",
                   "justifyContent": "center",
                   "marginRight": "12px", "flexShrink": 0},
            className="kpi-icon",
        ),
        html.Div([
            html.Div(label, style={"fontSize": "10px", "color": MUTED,
                                   "fontFamily": F_MONO, "lineHeight": "1.3",
                                   "marginBottom": "2px"}),
            html.Div(value, style={"fontSize": "24px", "fontWeight": 700,
                                   "color": TXT, "fontFamily": F_BODY,
                                   "lineHeight": "1.1", "marginBottom": "4px",
                                   "letterSpacing": "-0.5px"}),
            html.Div([
                html.I(className=f"fa-solid {di}",
                       style={"color": dc, "fontSize": "9px",
                              "marginRight": "5px"}),
                html.Span(delta, style={"color": dc, "fontSize": "10px",
                                        "fontFamily": F_MONO}),
            ], style={"display": "flex", "alignItems": "center"}),
        ], style={"display": "flex", "flexDirection": "column",
                  "justifyContent": "center"}),
    ], className="kpi-tile", style={
        "backgroundColor": "rgba(255,255,255,0.8)",
        "backdropFilter": "blur(12px)",
        "border": f"1px solid {BORDER}",
        "borderRadius": "14px",
        "padding": "16px 18px",
        "flex": "1", "minWidth": "130px",
        "display": "flex", "alignItems": "center",
        "cursor": "default",
        "transition": "all 0.3s cubic-bezier(0.4,0,0.2,1)",
        "position": "relative", "overflow": "hidden",
        "boxShadow": "0 2px 10px 0 rgba(0,0,0,0.03)",
    })


def alert_item(a):
    sc = {"high": RED, "med": AMBER, "low": IND_L, "ok": GREEN}[a["sev"]]
    return html.Div([
        html.Div(html.I(className=f"fa-solid {a['icon']}",
                        style={"color": sc, "fontSize": "13px"}),
                 style={"width": "30px", "height": "30px", "borderRadius": "8px",
                        "background": CARD2, "border": f"1px solid {BORDER}",
                        "display": "flex", "alignItems": "center",
                        "justifyContent": "center", "flexShrink": 0}),
        html.Div([
            html.Div(a["title"], style={"color": TXT, "fontSize": "11px",
                                        "fontWeight": 600, "fontFamily": F_BODY,
                                        "marginBottom": "2px"}),
            html.Div(a["body"],  style={"color": MUTED, "fontSize": "10px",
                                        "fontFamily": F_MONO}),
        ], style={"flex": 1, "margin": "0 10px"}),
        html.Span(a["time"], style={"color": MUTED, "fontSize": "9px",
                                    "fontFamily": F_MONO, "flexShrink": 0,
                                    "whiteSpace": "nowrap"}),
    ], style={"display": "flex", "alignItems": "center",
              "padding": "10px 0",
              "borderBottom": f"1px solid {BORDER}",
              "borderRadius": "4px"})


def statchip(icon, color, label, value):
    return html.Div([
        html.Div(html.I(className=f"fa-solid {icon}",
                        style={"color": color, "fontSize": "14px"}),
                 style={"width": "30px", "height": "30px", "borderRadius": "7px",
                        "background": CARD2, "border": f"1px solid {BORDER}",
                        "display": "flex", "alignItems": "center",
                        "justifyContent": "center",
                        "marginRight": "9px", "flexShrink": 0,
                        "transition": "all 0.25s ease"}),
        html.Div([
            html.Div(value, className="chip-value",
                     style={"fontSize": "13px", "fontWeight": 600,
                            "color": TXT, "fontFamily": F_BODY,
                            "transition": "color 0.25s ease"}),
            html.Div(label, className="chip-label",
                     style={"fontSize": "9px", "color": MUTED,
                            "fontFamily": F_MONO, "marginTop": "1px",
                            "transition": "color 0.25s ease"}),
        ]),
    ], className=f"statchip statchip-{color.lstrip('#')}",
       style={"display": "flex", "alignItems": "center",
              "cursor": "default",
              "--chip-color": color})


def live_badge():
    """Green pulsing badge shown when real data is flowing."""
    return html.Div([
        html.Span(style={
            "width": "8px", "height": "8px", "borderRadius": "50%",
            "backgroundColor": GREEN if LIVE_DATA else AMBER,
            "display": "inline-block", "marginRight": "6px",
            "animation": "pulse 1.5s infinite" if LIVE_DATA else "none",
        }),
        html.Span(
            "LIVE — Delhi OTD" if LIVE_DATA else "DEMO MODE",
            style={"fontSize": "10px", "fontFamily": F_MONO,
                   "color": GREEN if LIVE_DATA else AMBER},
        ),
    ], style={"display": "flex", "alignItems": "center",
              "padding": "4px 10px",
              "background": f"rgba({rgb(GREEN if LIVE_DATA else AMBER)},0.08)",
              "border": f"1px solid rgba({rgb(GREEN if LIVE_DATA else AMBER)},0.25)",
              "borderRadius": "20px"})


def filterbar():
    dd_style = {"backgroundColor": CARD2, "border": f"1px solid {BORDER}",
                "color": TXT, "fontSize": "12px", "borderRadius": "8px"}
    return html.Div([
        html.Div([
            html.I(className="fa-solid fa-sliders",
                   style={"color": MUTED, "fontSize": "13px", "marginRight": "7px"}),
            html.Span("Filters", style={"fontSize": "13px", "fontWeight": 600,
                                         "color": TXT, "fontFamily": F_BODY}),
        ], style={"display": "flex", "alignItems": "center",
                  "marginRight": "22px", "flexShrink": 0}),
        html.Div([
            html.Div("Date", style={"fontSize": "9px", "color": MUTED,
                                     "fontFamily": F_MONO, "letterSpacing": "0.5px",
                                     "marginBottom": "4px"}),
            dcc.DatePickerSingle(id="f-date", date="2025-05-22",
                                  display_format="MMM DD, YYYY",
                                  style={"fontSize": "12px"}),
        ], style={"marginRight": "14px"}),
        html.Div([
            html.Div("Time", style={"fontSize": "9px", "color": MUTED,
                                     "fontFamily": F_MONO, "letterSpacing": "0.5px",
                                     "marginBottom": "4px"}),
            dcc.Dropdown(id="f-time",
                          options=[{"label": t, "value": t}
                                   for t in ["All Day","Morning","Afternoon","Evening","Night"]],
                          value="All Day", clearable=False, style=dd_style),
        ], style={"minWidth": "125px", "marginRight": "12px"}),
        html.Div([
            html.Div("Route", style={"fontSize": "9px", "color": MUTED,
                                      "fontFamily": F_MONO, "letterSpacing": "0.5px",
                                      "marginBottom": "4px"}),
            dcc.Dropdown(id="f-route",
                          options=[{"label": r, "value": r}
                                   for r in ["All Routes","Route 101","Route 202",
                                             "Route 303","Route 404","Route 505"]],
                          value="All Routes", clearable=False, style=dd_style),
        ], style={"minWidth": "135px", "marginRight": "12px"}),
        html.Div([
            html.Div("Direction", style={"fontSize": "9px", "color": MUTED,
                                          "fontFamily": F_MONO, "letterSpacing": "0.5px",
                                          "marginBottom": "4px"}),
            dcc.Dropdown(id="f-dir",
                          options=[{"label": d, "value": d}
                                   for d in ["All Directions","North","South","East","West"]],
                          value="All Directions", clearable=False, style=dd_style),
        ], style={"minWidth": "145px", "marginRight": "18px"}),
        html.Button(
            [html.I(className="fa-solid fa-check", style={"marginRight": "6px"}), "Apply"],
            id="btn-filter", className="apply-btn",
            style={"background": IND, "color": "white", "border": "none",
                   "borderRadius": "8px", "padding": "8px 20px",
                   "fontSize": "12px", "fontWeight": 600,
                   "fontFamily": F_BODY, "cursor": "pointer",
                   "flexShrink": 0, "transition": "all 0.3s cubic-bezier(0.4,0,0.2,1)"}),
    ], style={"display": "flex", "alignItems": "end", "flexWrap": "wrap",
              "gap": "4px",
              "backgroundColor": "rgba(255,255,255,0.8)",
              "backdropFilter": "blur(12px)",
              "border": f"1px solid {BORDER}",
              "borderRadius": "14px", "padding": "14px 20px",
              "marginBottom": "20px",
              "boxShadow": "0 2px 10px 0 rgba(0,0,0,0.03)",
              "position": "relative", "zIndex": 50})


# ── Page renderers ────────────────────────────────────────────────────────────
def render_overview(vehicles=None):
    stats = get_stats() if LIVE_DATA else {}
    total_v   = str(stats.get("total", "1,248"))
    routes_c  = str(stats.get("routes", "386"))
    avg_speed = f"{stats.get('avg_speed', 0)} km/h" if LIVE_DATA else "28.4 km/h"

    return html.Div([
        filterbar(),
        # KPI row
        html.Div([
            kpi_tile("fa-bus",           IND_L,   "Active Vehicles", total_v,     "Live feed",    True),
            kpi_tile("fa-route",         GREEN,   "Active Routes",   routes_c,    "from feed",    True),
            kpi_tile("fa-clock",         CYAN,    "On-Time %",       "72.6%",     "3.2 vs yesterday", False),
            kpi_tile("fa-hourglass-half",AMBER,   "Avg Delay",       "6.8 m",     "1.4 min vs yesterday", False),
            kpi_tile("fa-tachometer-alt",PURPLE,  "Avg Speed",       avg_speed,   "from GPS",     True),
            kpi_tile("fa-circle-check",  GREEN,   "Data Quality",    "96.3%",     "1.2 vs yesterday", True),
        ], style={"display": "flex", "gap": "10px",
                  "marginBottom": "18px", "flexWrap": "wrap"}),
        # Map + OTP
        dbc.Row([
            dbc.Col(card([
                head("Live Vehicle Positions — Delhi OTD",
                     live_badge()),
                dcc.Graph(id="live-map-graph",
                          figure=chart_map(vehicles),
                          config={"displayModeBar": False},
                          style={"borderRadius": "8px", "overflow": "hidden"}),
            ]), width=7),
            dbc.Col(card([
                head("On-Time Performance",
                     html.A("Details →", href="/performance",
                            style={"color": IND, "textDecoration": "none",
                                   "fontSize": "11px", "fontFamily": F_MONO})),
                dcc.Graph(figure=chart_otp(), config={"displayModeBar": False}),
            ]), width=5),
        ], className="g-3 mb-3"),
        # Delay + donut
        dbc.Row([
            dbc.Col(card([
                head("Avg Delay (min)",
                     html.A("Details →", href="/performance",
                            style={"color": IND, "textDecoration": "none",
                                   "fontSize": "11px", "fontFamily": F_MONO})),
                dcc.Graph(figure=chart_delay(), config={"displayModeBar": False}),
            ]), width=6),
            dbc.Col(card([
                head("Delay Distribution"),
                dcc.Graph(figure=chart_donut(), config={"displayModeBar": False}),
            ]), width=6),
        ], className="g-3 mb-3"),
        # Alerts + Trips + Routes
        dbc.Row([
            dbc.Col(card([
                head("Alerts",
                     html.A("View all →", href="/alerts",
                            style={"color": IND, "textDecoration": "none",
                                   "fontSize": "11px", "fontFamily": F_MONO})),
                *[alert_item(a) for a in ALERTS],
            ]), width=3),
            dbc.Col(card([
                head("Recent Trips",
                     html.A("View all →", href="/trips",
                            style={"color": IND, "textDecoration": "none",
                                   "fontSize": "11px", "fontFamily": F_MONO})),
                dash_table.DataTable(
                    data=TRIPS_DF.to_dict("records"),
                    columns=[{"name": c, "id": c} for c in TRIPS_DF.columns],
                    style_table={"overflowX": "auto"},
                    style_header={
                        "backgroundColor": "transparent", "color": MUTED,
                        "fontFamily": F_MONO, "fontSize": "10px",
                        "borderBottom": f"1px solid {BORDER}",
                        "borderTop": "none", "borderLeft": "none",
                        "borderRight": "none", "padding": "8px 12px",
                        "letterSpacing": "0.4px"},
                    style_cell={
                        "backgroundColor": "transparent", "color": TXT,
                        "fontFamily": F_BODY, "fontSize": "11px",
                        "borderBottom": f"1px solid {BORDER}",
                        "borderTop": "none", "borderLeft": "none",
                        "borderRight": "none", "padding": "9px 12px"},
                    style_data_conditional=[
                        {"if": {"filter_query": "{Status} = 'Delayed'"},
                         "color": RED, "fontWeight": "600"},
                        {"if": {"filter_query": "{Status} = 'On Time'"},
                         "color": GREEN},
                        {"if": {"row_index": "odd"},
                         "backgroundColor": "rgba(0,0,0,0.015)"},
                    ],
                ),
            ]), width=5),
            dbc.Col(card([
                head("Top Routes by Delay",
                     html.A("View all →", href="/routes",
                            style={"color": IND, "textDecoration": "none",
                                   "fontSize": "11px", "fontFamily": F_MONO})),
                dcc.Graph(figure=chart_routes(), config={"displayModeBar": False}),
            ]), width=4),
        ], className="g-3 mb-3"),
        # Footer stats bar
        html.Div([
            statchip("fa-clock-rotate-left", GREEN, "Data freshness", "18 sec ago"),
            html.Div(style={"width": "1px", "height": "26px",
                            "backgroundColor": BORDER}),
            statchip("fa-bolt", IND_L, "Feed latency", "2.1 sec"),
            html.Div(style={"width": "1px", "height": "26px",
                            "backgroundColor": BORDER}),
            statchip("fa-map-pin",    AMBER,  "Total stops",  "6,142"),
            html.Div(style={"width": "1px", "height": "26px",
                            "backgroundColor": BORDER}),
            statchip("fa-shuffle",    PURPLE, "Total routes", routes_c),
            html.Div(style={"width": "1px", "height": "26px",
                            "backgroundColor": BORDER}),
            statchip("fa-bus-simple", GREEN,  "Trips today",  "12,856"),
            html.Div(style={"width": "1px", "height": "26px",
                            "backgroundColor": BORDER}),
            statchip("fa-road",       CYAN,   "Km covered",   "1.24M"),
        ], className="dash-card",
           style={"display": "flex", "alignItems": "center", "gap": "18px",
                  "flexWrap": "wrap",
                  "backgroundColor": "rgba(255,255,255,0.8)",
                  "backdropFilter": "blur(12px)",
                  "border": f"1px solid {BORDER}",
                  "borderRadius": "14px", "padding": "16px 22px"}),
    ])


def render_livemap(vehicles=None):
    stats = get_stats() if LIVE_DATA else {}
    total = stats.get("total", 0)
    return card([
        head("Live Geo-Map — Delhi Transit",
             html.Div([
                 live_badge(),
                 html.Span(f"{total} vehicles" if total else "",
                           style={"fontSize": "10px", "color": MUTED,
                                  "fontFamily": F_MONO, "marginLeft": "10px"}),
             ], style={"display": "flex", "alignItems": "center"})),
        html.P("Vehicle positions update every 10 s via Delhi OTD GTFS-RT",
               style={"color": MUTED, "fontSize": "11px",
                      "fontFamily": F_MONO, "marginBottom": "14px"}),
        dcc.Graph(id="live-map-graph",
                  figure=chart_map(vehicles),
                  config={"displayModeBar": True},
                  style={"height": "70vh", "borderRadius": "8px",
                         "border": f"1px solid {BORDER}"}),
    ])


def render_trips():
    """Real Trips page — shows live vehicle data as trip feed."""
    vehicles = get_live_vehicles() if LIVE_DATA else []
    if vehicles:
        df = pd.DataFrame(vehicles)
        df = df[df["latitude"].between(28.40, 28.90) &
                df["longitude"].between(76.80, 77.55)].head(50)
        df["Status"] = df["speed"].apply(
            lambda s: "Stopped" if (s is not None and float(s) < 2) else "Moving"
        )
        df["Speed (km/h)"] = df["speed"].apply(
            lambda s: f"{float(s)*3.6:.1f}" if s is not None else "—"
        )
        df["Last Seen"] = df["position_timestamp"].fillna(
            df["fetch_timestamp"]
        ).apply(lambda x: x[11:19] if isinstance(x, str) and len(x) > 11 else x)
        show_df = df[["vehicle_id","route_id","trip_id",
                       "Status","Speed (km/h)","Last Seen"]].rename(columns={
            "vehicle_id": "Vehicle ID",
            "route_id":   "Route",
            "trip_id":    "Trip ID",
        }).fillna("—")
    else:
        show_df = TRIPS_DF

    return html.Div([
        html.Div([
            html.H5("Live Trip Feed", style={"color": TXT, "fontFamily": F_BODY,
                                              "fontWeight": 700, "marginBottom": "4px"}),
            html.P(f"{'Real-time data from Delhi OTD GTFS-RT' if LIVE_DATA else 'Demo data — connect to Delhi OTD for live feed'}",
                   style={"color": MUTED, "fontSize": "11px", "fontFamily": F_MONO}),
        ], style={"marginBottom": "16px"}),
        card([
            head("Active Vehicles / Trips", live_badge()),
            dash_table.DataTable(
                data=show_df.to_dict("records"),
                columns=[{"name": c, "id": c} for c in show_df.columns],
                page_size=20,
                filter_action="native",
                sort_action="native",
                style_table={"overflowX": "auto"},
                style_header={
                    "backgroundColor": CARD2, "color": MUTED,
                    "fontFamily": F_MONO, "fontSize": "10px",
                    "borderBottom": f"1px solid {BORDER}",
                    "borderTop": "none", "borderLeft": "none",
                    "borderRight": "none", "padding": "10px 14px",
                    "letterSpacing": "0.5px", "fontWeight": 600},
                style_cell={
                    "backgroundColor": "transparent", "color": TXT,
                    "fontFamily": F_BODY, "fontSize": "11px",
                    "borderBottom": f"1px solid {BORDER}",
                    "borderTop": "none", "borderLeft": "none",
                    "borderRight": "none", "padding": "10px 14px"},
                style_data_conditional=[
                    {"if": {"filter_query": "{Status} = 'Stopped'"},
                     "color": RED, "fontWeight": "600"},
                    {"if": {"filter_query": "{Status} = 'Moving'"},
                     "color": GREEN},
                    {"if": {"row_index": "odd"},
                     "backgroundColor": "rgba(0,0,0,0.015)"},
                ],
            ),
        ]),
    ])


def render_performance():
    """Performance page with real speed data from live feed."""
    vehicles = get_live_vehicles() if LIVE_DATA else []
    speeds = []
    if vehicles:
        speeds = [float(v["speed"]) * 3.6 for v in vehicles
                  if v.get("speed") is not None]

    fig_speed = go.Figure()
    if speeds:
        fig_speed.add_trace(go.Histogram(
            x=speeds, nbinsx=30, name="Speed Distribution",
            marker=dict(color=IND_L, line=dict(color=CARD_BG, width=1)),
            opacity=0.85,
            hovertemplate="Speed: %{x:.1f} km/h<br>Vehicles: %{y}<extra></extra>",
        ))
        fig_speed.update_layout(**_base(240))
        fig_speed.update_layout(
            xaxis_title="Speed (km/h)", yaxis_title="# Vehicles",
        )
    else:
        fig_speed.add_annotation(
            text="No live speed data available",
            xref="paper", yref="paper", x=0.5, y=0.5,
            showarrow=False, font=dict(color=MUTED, size=13),
        )
        fig_speed.update_layout(**_base(240))

    avg_sp = f"{sum(speeds)/len(speeds):.1f} km/h" if speeds else "N/A"
    max_sp = f"{max(speeds):.1f} km/h" if speeds else "N/A"
    stopped = sum(1 for s in speeds if s < 2)

    return html.Div([
        html.Div([
            html.H5("Performance Analytics", style={"color": TXT, "fontFamily": F_BODY,
                                                      "fontWeight": 700, "marginBottom": "4px"}),
            html.P("Speed distribution and on-time performance from live GTFS-RT data",
                   style={"color": MUTED, "fontSize": "11px", "fontFamily": F_MONO}),
        ], style={"marginBottom": "16px"}),
        html.Div([
            kpi_tile("fa-tachometer-alt", IND_L,   "Avg Speed",    avg_sp,            "live",  True),
            kpi_tile("fa-bolt",           GREEN,    "Max Speed",    max_sp,            "live",  True),
            kpi_tile("fa-ban",            RED,      "Stopped Now",  str(stopped),      "vehicles", False),
            kpi_tile("fa-clock",          AMBER,    "On-Time %",    "72.6%",           "7-day avg", False),
        ], style={"display": "flex", "gap": "10px",
                  "marginBottom": "18px", "flexWrap": "wrap"}),
        dbc.Row([
            dbc.Col(card([
                head("Speed Distribution (km/h)", live_badge()),
                dcc.Graph(figure=fig_speed, config={"displayModeBar": False}),
            ]), width=7),
            dbc.Col(card([
                head("On-Time Performance Trend"),
                dcc.Graph(figure=chart_otp(), config={"displayModeBar": False}),
            ]), width=5),
        ], className="g-3 mb-3"),
        dbc.Row([
            dbc.Col(card([
                head("Avg Delay Trend (7 days)"),
                dcc.Graph(figure=chart_delay(), config={"displayModeBar": False}),
            ]), width=6),
            dbc.Col(card([
                head("Delay Distribution"),
                dcc.Graph(figure=chart_donut(), config={"displayModeBar": False}),
            ]), width=6),
        ], className="g-3"),
    ])


def render_routes():
    """Routes page with live route data."""
    vehicles = get_live_vehicles() if LIVE_DATA else []
    if vehicles:
        df = pd.DataFrame(vehicles)
        df = df[df["latitude"].between(28.40, 28.90)].dropna(subset=["route_id"])
        route_counts = df.groupby("route_id").agg(
            Vehicles=("vehicle_id", "count"),
            Avg_Speed=("speed", lambda x: round(x.dropna().astype(float).mean() * 3.6, 1)
                       if len(x.dropna()) > 0 else 0),
        ).reset_index().rename(columns={"route_id": "Route"}).sort_values(
            "Vehicles", ascending=False
        ).head(20)
        route_counts["Status"] = route_counts["Avg_Speed"].apply(
            lambda s: "Active" if s > 5 else "Congested"
        )
    else:
        route_counts = pd.DataFrame({
            "Route": ["101","202","303","404","505"],
            "Vehicles": [24, 18, 15, 12, 9],
            "Avg_Speed": [28.4, 15.2, 22.1, 31.0, 18.5],
            "Status": ["Active","Congested","Active","Active","Congested"],
        })

    fig = go.Figure(go.Bar(
        x=route_counts["Route"].astype(str),
        y=route_counts["Vehicles"],
        marker=dict(
            color=[GREEN if s == "Active" else RED
                   for s in route_counts["Status"]],
            line=dict(color="rgba(0,0,0,0)"),
        ),
        opacity=0.85,
        text=route_counts["Vehicles"],
        textposition="outside",
        hovertemplate="Route %{x}<br>%{y} vehicles<extra></extra>",
    ))
    fig.update_layout(**_base(260))

    return html.Div([
        html.Div([
            html.H5("Route Analytics", style={"color": TXT, "fontFamily": F_BODY,
                                               "fontWeight": 700, "marginBottom": "4px"}),
            html.P("Vehicle distribution across Delhi bus routes",
                   style={"color": MUTED, "fontSize": "11px", "fontFamily": F_MONO}),
        ], style={"marginBottom": "16px"}),
        dbc.Row([
            dbc.Col(card([
                head("Vehicles per Route", live_badge()),
                dcc.Graph(figure=fig, config={"displayModeBar": False}),
            ]), width=8),
            dbc.Col(card([
                head("Top Routes by Delay"),
                dcc.Graph(figure=chart_routes(), config={"displayModeBar": False}),
            ]), width=4),
        ], className="g-3 mb-3"),
        card([
            head("Route Summary Table"),
            dash_table.DataTable(
                data=route_counts.to_dict("records"),
                columns=[
                    {"name": "Route",      "id": "Route"},
                    {"name": "Vehicles",   "id": "Vehicles"},
                    {"name": "Avg Speed",  "id": "Avg_Speed"},
                    {"name": "Status",     "id": "Status"},
                ],
                page_size=15, sort_action="native", filter_action="native",
                style_table={"overflowX": "auto"},
                style_header={
                    "backgroundColor": CARD2, "color": MUTED,
                    "fontFamily": F_MONO, "fontSize": "10px",
                    "borderBottom": f"1px solid {BORDER}",
                    "borderTop": "none", "borderLeft": "none",
                    "borderRight": "none", "padding": "10px 14px"},
                style_cell={
                    "backgroundColor": "transparent", "color": TXT,
                    "fontFamily": F_BODY, "fontSize": "11px",
                    "borderBottom": f"1px solid {BORDER}",
                    "borderTop": "none", "borderLeft": "none",
                    "borderRight": "none", "padding": "10px 14px"},
                style_data_conditional=[
                    {"if": {"filter_query": "{Status} = 'Congested'"},
                     "color": RED, "fontWeight": "600"},
                    {"if": {"filter_query": "{Status} = 'Active'"},
                     "color": GREEN},
                ],
            ),
        ]),
    ])


def render_alerts():
    """Alerts page — shows auto-generated alerts from live data."""
    vehicles = get_live_vehicles() if LIVE_DATA else []
    auto_alerts = list(ALERTS)

    if vehicles:
        df = pd.DataFrame(vehicles)
        df = df[df["latitude"].between(28.40, 28.90)].dropna(subset=["speed"])
        stopped = df[df["speed"].astype(float) < 2]
        if len(stopped) > 10:
            auto_alerts.insert(0, {
                "sev": "high", "icon": "fa-triangle-exclamation",
                "title": f"{len(stopped)} Vehicles Stopped",
                "body":  "High number of stationary buses detected",
                "time":  datetime.now().strftime("%H:%M"),
            })

    return html.Div([
        html.Div([
            html.H5("Alerts & Notifications", style={"color": TXT, "fontFamily": F_BODY,
                                                      "fontWeight": 700, "marginBottom": "4px"}),
            html.P("Real-time alerts generated from GTFS-RT feed",
                   style={"color": MUTED, "fontSize": "11px", "fontFamily": F_MONO}),
        ], style={"marginBottom": "16px"}),
        dbc.Row([
            dbc.Col(card([
                head("Active Alerts", live_badge()),
                *[alert_item(a) for a in auto_alerts],
            ]), width=6),
            dbc.Col(card([
                head("Alert Summary"),
                html.Div([
                    html.Div(f"{sum(1 for a in auto_alerts if a['sev']=='high')}",
                             style={"fontSize": "32px", "fontWeight": 700,
                                    "color": RED, "fontFamily": F_BODY}),
                    html.Div("Critical", style={"fontSize": "11px", "color": MUTED,
                                                 "fontFamily": F_MONO}),
                ], style={"textAlign": "center", "padding": "20px 0"}),
            ]), width=6),
        ], className="g-3"),
    ])


def placeholder_page(title, icon, color, desc):
    return card(html.Div([
        html.Div(html.I(className=f"fa-solid {icon}",
                        style={"color": color, "fontSize": "28px"}),
                 style={"width": "64px", "height": "64px", "borderRadius": "16px",
                        "background": CARD2, "border": f"1px solid {BORDER}",
                        "display": "flex", "alignItems": "center",
                        "justifyContent": "center", "marginBottom": "20px"}),
        html.Div(title, style={"fontSize": "20px", "fontWeight": 700,
                               "color": TXT, "fontFamily": F_BODY,
                               "marginBottom": "8px"}),
        html.Div(desc, style={"color": MUTED, "fontFamily": F_MONO,
                              "fontSize": "11px", "marginBottom": "22px",
                              "maxWidth": "420px"}),
        html.Div([
            html.Span(className="spinner-grow spinner-grow-sm me-2",
                      style={"color": color, "width": "10px", "height": "10px"}),
            html.Span("Backend module incoming",
                      style={"color": color, "fontSize": "11px",
                             "fontFamily": F_MONO}),
        ], style={"display": "inline-flex", "alignItems": "center",
                  "padding": "9px 18px", "border": f"1px solid {BORDER}",
                  "borderRadius": "9px", "background": CARD2}),
    ], style={"textAlign": "center", "padding": "60px 40px",
              "display": "flex", "justifyContent": "center",
              "alignItems": "center"}))


# ── Sidebar + Navbar ──────────────────────────────────────────────────────────
def sidebar():
    links = [
        dbc.NavLink(
            html.Div([
                html.I(className=f"fa-solid {it['icon']}",
                       style={"fontSize": "14px", "width": "32px",
                              "textAlign": "center", "flexShrink": 0}),
                html.Span(it["label"], className="sb-label",
                          style={"fontSize": "13px"}),
            ], style={"display": "flex", "alignItems": "center"}),
            href=it["href"], active="exact", className="sb-link",
        )
        for it in [
            {"label": "Overview",     "icon": "fa-house",           "href": "/"},
            {"label": "Live Map",     "icon": "fa-map-location-dot","href": "/live-map"},
            {"label": "Trips",        "icon": "fa-list-check",      "href": "/trips"},
            {"label": "Performance",  "icon": "fa-chart-line",      "href": "/performance"},
            {"label": "Reliability",  "icon": "fa-shield-halved",   "href": "/reliability"},
            {"label": "Stops",        "icon": "fa-map-pin",         "href": "/stops"},
            {"label": "Routes",       "icon": "fa-route",           "href": "/routes"},
            {"label": "Alerts",       "icon": "fa-bell",            "href": "/alerts"},
            {"label": "Data Quality", "icon": "fa-database",        "href": "/data-quality"},
            {"label": "Reports",      "icon": "fa-file-lines",      "href": "/reports"},
            {"label": "Settings",     "icon": "fa-gear",            "href": "/settings"},
        ]
    ]

    feed_status = [
        {"name": "GTFS-RT Feed",  "status": "Live" if LIVE_DATA else "Demo",
         "color": GREEN if LIVE_DATA else AMBER},
        {"name": "GTFS Static",   "status": "Synced",  "color": IND_L},
        {"name": "Weather API",   "status": "Live",    "color": GREEN},
        {"name": "Traffic API",   "status": "Live",    "color": GREEN},
    ]
    srcrows = [
        html.Div([
            html.Span(style={"width": "7px", "height": "7px", "borderRadius": "50%",
                             "backgroundColor": ds["color"],
                             "display": "inline-block",
                             "marginRight": "7px", "flexShrink": 0}),
            html.Span(ds["name"], style={"color": TXT, "fontSize": "11px",
                                          "fontFamily": F_BODY, "flex": 1}),
            html.Span(ds["status"], style={"color": ds["color"], "fontSize": "9px",
                                            "fontFamily": F_MONO, "background": CARD2,
                                            "padding": "2px 7px", "borderRadius": "4px",
                                            "border": f"1px solid {BORDER}"}),
        ], style={"display": "flex", "alignItems": "center", "marginBottom": "9px"})
        for ds in feed_status
    ]

    return html.Div([
        html.Div(
            html.Button("×", id="sb-close", n_clicks=0,
                        style={"background": "none", "border": "none",
                               "color": TXT, "fontSize": "20px",
                               "cursor": "pointer", "padding": 0, "lineHeight": 1}),
            style={"textAlign": "right", "marginBottom": "16px"}),
        html.Div([
            html.Div(html.I(className="fa-solid fa-bus-simple",
                            style={"color": IND, "fontSize": "15px"}),
                     style={"width": "36px", "height": "36px", "borderRadius": "10px",
                            "background": CARD2, "border": f"1px solid {BORDER}",
                            "display": "flex", "alignItems": "center",
                            "justifyContent": "center",
                            "marginRight": "11px", "flexShrink": 0}),
            html.Div([
                html.Div("Transit",   style={"color": TXT, "fontFamily": F_BODY,
                                             "fontWeight": 700, "fontSize": "14px",
                                             "lineHeight": 1}),
                html.Div("Dashboard", style={"color": MUTED, "fontFamily": F_BODY,
                                             "fontWeight": 400, "fontSize": "11px",
                                             "marginTop": "2px"}),
            ]),
        ], style={"display": "flex", "alignItems": "center"}),
        html.Div("NAVIGATION", style={"color": DIM, "fontSize": "10px",
                                       "fontFamily": F_MONO, "letterSpacing": "1px",
                                       "marginBottom": "8px", "marginTop": "20px"}),
        dbc.Nav(links, vertical=True, pills=True, className="flex-column mb-4"),
        html.Div("DATA SOURCES", style={"color": DIM, "fontSize": "10px",
                                         "fontFamily": F_MONO, "letterSpacing": "1px",
                                         "marginBottom": "12px"}),
        *srcrows,
    ], id="sidebar", style={
        "background": "rgba(255,255,255,0.9)",
        "backdropFilter": "blur(15px)",
        "minHeight": "100vh",
        "padding": "20px 14px",
        "position": "fixed",
        "top": 0, "left": "-275px", "bottom": 0, "width": "275px",
        "overflowY": "auto", "zIndex": 1100,
        "transition": "left 0.3s cubic-bezier(0.4,0,0.2,1)",
        "boxShadow": "4px 0 24px rgba(0,0,0,0.05)",
        "borderRight": f"1px solid {BORDER}",
    })


def navbar():
    burger = html.Button(
        html.I(className="fa-solid fa-bars",
               style={"color": "#3b82f6", "fontSize": "20px"}),
        id="burger", n_clicks=0, title="Open menu",
        style={"background": "none", "border": "none", "padding": "5px",
               "cursor": "pointer", "display": "flex",
               "alignItems": "center", "justifyContent": "center",
               "marginRight": "16px", "transition": "transform 0.2s"},
    )
    return html.Div([
        html.Div([burger, html.Div([
            html.Span("GTFS", style={"color": TXT, "fontFamily": F_BODY,
                                      "fontWeight": 800, "fontSize": "18px",
                                      "letterSpacing": "2px"}),
            html.Span(" Transit Dashboard",
                      style={"color": MUTED, "fontFamily": F_BODY,
                             "fontWeight": 400, "fontSize": "14px",
                             "marginLeft": "2px"}),
        ])], style={"display": "flex", "alignItems": "center", "flex": 1}),
        html.Div([
            html.Div([
                html.I(className="fa-regular fa-calendar",
                       style={"color": MUTED, "fontSize": "13px",
                              "marginRight": "8px"}),
                html.Span(datetime.now().strftime("%d %b %Y"),
                          style={"color": TXT, "fontFamily": F_MONO,
                                 "fontSize": "12px"}),
            ], style={"background": CARD_BG, "border": f"1px solid {BORDER}",
                      "borderRadius": "8px", "padding": "6px 14px",
                      "display": "flex", "alignItems": "center",
                      "marginRight": "10px",
                      "boxShadow": "0 1px 2px 0 rgba(0,0,0,0.05)"}),
            live_badge(),
        ], style={"display": "flex", "alignItems": "center"}),
    ], style={
        "backgroundColor": "rgba(255,255,255,0.8)",
        "backdropFilter": "blur(12px)",
        "borderBottom": f"1px solid {BORDER}",
        "padding": "14px 24px",
        "display": "flex", "alignItems": "center", "gap": "10px",
        "position": "sticky", "top": 0, "zIndex": 100,
        "boxShadow": "0 2px 10px 0 rgba(0,0,0,0.03)",
    })


# ── Main layout ───────────────────────────────────────────────────────────────
app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    dcc.Store(id="sb-state", data=False),
    # Auto-refresh every 15 seconds for live data — only updates map, NOT full page
    dcc.Interval(id="live-interval", interval=15_000, n_intervals=0, disabled=False),
    html.Div(id="overlay", n_clicks=0,
             style={"display": "none", "position": "fixed", "inset": 0,
                    "backgroundColor": "rgba(0,0,0,0.4)", "zIndex": 1000,
                    "cursor": "pointer", "backdropFilter": "blur(2px)"}),
    sidebar(),
    html.Div([
        navbar(),
        dcc.Loading(id="page-loader", type="dot", color=IND,
                    children=html.Div(id="page-content",
                                      style={"padding": "24px 26px"})),
    ], style={"background": "transparent", "minHeight": "100vh"}),
], style={"background": BG, "fontFamily": F_BODY, "minHeight": "100vh"})


app.index_string = """
<!DOCTYPE html>
<html>
<head>
    {%metas%}
    <title>Delhi Transit Dashboard</title>
    {%favicon%}
    {%css%}
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            background:
                radial-gradient(circle at 20% 30%, rgba(236,72,153,0.06) 0%, transparent 55%),
                radial-gradient(circle at 80% 70%, rgba(16,185,129,0.06) 0%, transparent 55%),
                linear-gradient(135deg, #fafafa 0%, #ffffff 50%, #f7fffe 100%);
            background-attachment: fixed;
            color: #111827;
            min-height: 100vh;
        }
        @keyframes pulse {
            0%,100% { opacity: 1; transform: scale(1); }
            50%      { opacity: 0.5; transform: scale(1.3); }
        }
        .dash-card:hover, .kpi-tile:hover {
            transform: translateY(-4px) scale(1.005);
            box-shadow: 0 12px 24px -8px rgba(0,0,0,0.12) !important;
            border-color: rgba(16,185,129,0.3) !important;
            z-index: 10;
        }
        .apply-btn:hover {
            transform: translateY(-2px) scale(1.05);
            box-shadow: 0 6px 16px rgba(59,130,246,0.3);
        }
        .sb-link {
            color: #4b5563 !important;
            font-family: Inter, sans-serif;
            font-weight: 500;
            padding: 10px 14px !important;
            border-radius: 10px !important;
            margin-bottom: 4px;
            transition: all 0.3s cubic-bezier(0.4,0,0.2,1);
            display: block;
            transform-origin: left center;
        }
        .sb-link:hover {
            background: linear-gradient(135deg,#3b82f6 0%,#ec4899 100%) !important;
            color: #ffffff !important;
            transform: scale(1.05) translateX(6px);
            box-shadow: 0 4px 14px rgba(59,130,246,0.25);
        }
        .sb-link:hover .sb-label { font-weight: 700 !important; }
        .sb-link:hover .fa-solid { color: #ffffff !important; transform: scale(1.1); transition: transform 0.2s ease-out; }
        .sb-link.active {
            background: linear-gradient(135deg,#3b82f6 0%,#ec4899 100%) !important;
            color: #ffffff !important;
            box-shadow: 0 4px 10px rgba(59,130,246,0.2);
        }
        .sb-link.active .sb-label { font-weight: 700 !important; }
        .sb-link.active .fa-solid { color: #ffffff !important; }
        #sidebar.open { left: 0 !important; }
        #overlay.show { display: block !important; }
        .fa-solid, .fa-regular { color: inherit; }
        #burger {
            border-radius: 50% !important; width: 40px !important; height: 40px !important;
            display: flex !important; align-items: center !important;
            justify-content: center !important;
            background: linear-gradient(135deg, rgba(59,130,246,0.12) 0%, rgba(236,72,153,0.10) 100%) !important;
            border: 1.5px solid rgba(59,130,246,0.25) !important;
            box-shadow: 0 2px 8px rgba(59,130,246,0.12) !important;
            transition: all 0.25s ease !important; position: relative;
        }
        #burger:hover {
            background: linear-gradient(135deg, rgba(59,130,246,0.22) 0%, rgba(236,72,153,0.18) 100%) !important;
            border-color: rgba(59,130,246,0.5) !important;
            box-shadow: 0 4px 16px rgba(59,130,246,0.25) !important;
            transform: scale(1.08) !important;
        }
        .Select-menu-outer {
            z-index: 9999 !important; position: absolute !important;
            background: #ffffff !important; border: 1px solid #e5e7eb !important;
            border-radius: 10px !important; box-shadow: 0 8px 28px rgba(0,0,0,0.12) !important;
        }
        .Select-control {
            background: #f9fafb !important; border: 1px solid #e5e7eb !important;
            border-radius: 8px !important; box-shadow: none !important;
        }
        .Select-value-label { color: #111827 !important; font-size: 12px !important; }

        /* ── Stat chip hover — colourful value + label ── */
        .statchip {
            padding: 4px 6px;
            border-radius: 8px;
            transition: background 0.25s ease, transform 0.2s ease;
        }
        .statchip:hover {
            background: rgba(0,0,0,0.03);
            transform: translateY(-2px);
        }
        .statchip:hover .chip-value {
            color: var(--chip-color) !important;
            font-weight: 700 !important;
        }
        .statchip:hover .chip-label {
            color: var(--chip-color) !important;
            opacity: 0.75;
        }
    </style>
</head>
<body>
    {%app_entry%}
    <footer>{%config%}{%scripts%}{%renderer%}</footer>
</body>
</html>
"""


# ── Callbacks ─────────────────────────────────────────────────────────────────

# Separate map-only refresh — interval updates ONLY the map figure, not the whole page
@app.callback(
    Output("live-map-graph", "figure"),
    Input("live-interval", "n_intervals"),
    prevent_initial_call=True,
)
def refresh_map(_n):
    vehicles = get_live_vehicles() if LIVE_DATA else []
    return chart_map(vehicles)
@app.callback(
    Output("sb-state", "data"),
    Input("burger",  "n_clicks"),
    Input("sb-close","n_clicks"),
    Input("overlay", "n_clicks"),
    Input("url",     "pathname"),
    State("sb-state","data"),
    prevent_initial_call=True,
)
def toggle_sb(b, c, o, path, open_):
    if ctx.triggered_id == "burger":
        return not open_
    return False


app.clientside_callback(
    """
    function(open){
        var sb = document.getElementById('sidebar');
        var ov = document.getElementById('overlay');
        if(!sb || !ov) return window.dash_clientside.no_update;
        if(open){ sb.classList.add('open'); ov.classList.add('show'); }
        else     { sb.classList.remove('open'); ov.classList.remove('show'); }
        return window.dash_clientside.no_update;
    }
    """,
    Output("sidebar", "className"),
    Input("sb-state", "data"),
)


@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname"),
)
def route_page(path):
    vehicles = get_live_vehicles() if LIVE_DATA else []
    p = path or "/"
    if p in ["", "/", "/overview"]:
        return render_overview(vehicles)
    if p == "/live-map":
        return render_livemap(vehicles)
    if p == "/trips":
        return render_trips()
    if p == "/performance":
        return render_performance()
    if p == "/routes":
        return render_routes()
    if p == "/alerts":
        return render_alerts()
    if p == "/reliability":
        return placeholder_page("Reliability", "fa-shield-halved", PURPLE,
                                "Service reliability & incident tracking — coming soon.")
    if p == "/stops":
        return placeholder_page("Stops", "fa-map-pin", AMBER,
                                "Stop-level analytics & activity — coming soon.")
    if p == "/data-quality":
        return placeholder_page("Data Quality", "fa-database", AMBER,
                                "Feed integrity & ingest validation — coming soon.")
    if p == "/reports":
        return placeholder_page("Reports", "fa-file-lines", GREEN,
                                "Scheduled reports & export engine — coming soon.")
    if p == "/settings":
        return placeholder_page("Settings", "fa-gear", MUTED,
                                "Configuration & user preferences — coming soon.")
    return render_overview(vehicles)


if __name__ == "__main__":
    app.run(debug=True)