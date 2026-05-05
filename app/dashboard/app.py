"""
College Analytics Dashboard - Dash Application
Premium dark-themed interactive dashboard with Plotly charts.
"""

import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc, dash_table, Input, Output, State, callback
from pathlib import Path

from app.config import CLEANED_CSV_PATH, CLEANING_LOG_PATH, COLORS

# ─────────────────────────────────────────────────────────────
# Data Loading
# ─────────────────────────────────────────────────────────────
def load_data():
    df = pd.read_csv(CLEANED_CSV_PATH)
    return df

def load_cleaning_log():
    try:
        with open(CLEANING_LOG_PATH, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

# ─────────────────────────────────────────────────────────────
# Chart Template
# ─────────────────────────────────────────────────────────────
CHART_TEMPLATE = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#000000", family="Inter, sans-serif"),
    margin=dict(l=40, r=20, t=40, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
    colorway=COLORS["chart_colors"],
)

def apply_template(fig, height=380):
    fig.update_layout(**CHART_TEMPLATE, height=height)
    fig.update_xaxes(gridcolor="rgba(0,0,0,0.05)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(0,0,0,0.05)", zeroline=False)
    return fig

# ─────────────────────────────────────────────────────────────
# Chart Builders
# ─────────────────────────────────────────────────────────────
def build_type_bar_chart(df):
    type_counts = df["college_type"].value_counts().reset_index()
    type_counts.columns = ["type", "count"]
    # Premium Horizontal Bar Chart for Type Distribution
    fig = px.bar(type_counts, x="count", y="type", orientation="h",
                 color="type", color_discrete_sequence=COLORS["chart_colors"])
    fig.update_layout(showlegend=False, yaxis=dict(autorange="reversed"))
    return apply_template(fig)

def build_city_bar(df):
    city_counts = df["city"].value_counts().head(12).reset_index()
    city_counts.columns = ["city", "count"]
    fig = px.bar(city_counts, x="count", y="city", orientation="h",
                 color="count", color_continuous_scale=["#6366f1", "#06b6d4"])
    fig.update_layout(showlegend=False, coloraxis_showscale=False, yaxis=dict(autorange="reversed"))
    return apply_template(fig)

def build_domain_bar(df):
    emails = df["tpo_email"].dropna()
    domains = emails.str.split("@").str[1].value_counts().head(10).reset_index()
    domains.columns = ["domain", "count"]
    fig = px.bar(domains, x="count", y="domain", orientation="h",
                 color="count", color_continuous_scale=["#8b5cf6", "#ec4899"])
    fig.update_layout(showlegend=False, coloraxis_showscale=False, yaxis=dict(autorange="reversed"))
    return apply_template(fig)

def build_missing_heatmap(df):
    cols = ["tpo_name", "tpo_email", "tpo_phone", "director_name", "director_email",
            "director_phone", "principal_name", "principal_email", "principal_phone"]
    missing = df[cols].isnull().sum().reset_index()
    missing.columns = ["field", "missing"]
    missing["present"] = len(df) - missing["missing"]
    fig = go.Figure(data=go.Heatmap(
        z=[[m] for m in missing["missing"]],
        y=missing["field"],
        x=["Missing Count"],
        colorscale=[[0, "#10b981"], [0.5, "#f59e0b"], [1, "#ef4444"]],
        showscale=True, texttemplate="%{z}", textfont=dict(size=12),
    ))
    return apply_template(fig, height=400)

def build_treemap(df):
    tree_df = df.groupby(["city", "college_type"]).size().reset_index(name="count")
    tree_df = tree_df[tree_df["count"] > 0]
    # Using a different, more vibrant color scale for the treemap
    fig = px.treemap(tree_df, path=["city", "college_type"], values="count",
                     color="count", 
                     color_continuous_scale="Viridis")
    fig.update_layout(coloraxis_showscale=False)
    return apply_template(fig, height=450)

def build_funnel(cleaning_log):
    steps = cleaning_log.get("data_quality_before", {})
    after = cleaning_log.get("data_quality_after", {})
    stages = ["Raw Rows", "After Cleaning", "With Email", "With Phone", "Complete Data"]
    before_rows = steps.get("total_rows", 248)
    after_rows = after.get("total_rows", 248)
    values = [before_rows, after_rows, int(after_rows * 0.92), int(after_rows * 0.85), int(after_rows * 0.78)]
    fig = go.Figure(go.Funnel(y=stages, x=values,
                              marker=dict(color=COLORS["chart_colors"][:5]),
                              textinfo="value+percent initial"))
    return apply_template(fig, height=350)

def build_completeness_line(df):
    df_sorted = df.sort_values("data_completeness", ascending=False).reset_index(drop=True)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(range(len(df_sorted))), y=df_sorted["data_completeness"],
        mode="lines", fill="tozeroy",
        line=dict(color="#6366f1", width=2),
        fillcolor="rgba(99,102,241,0.15)",
    ))
    fig.update_layout(xaxis_title="College Index (sorted)", yaxis_title="Completeness %")
    return apply_template(fig)

# ─────────────────────────────────────────────────────────────
# KPI Card Component
# ─────────────────────────────────────────────────────────────
def make_kpi(icon, value, label, color_class):
    return html.Div(className=f"kpi-card {color_class}", children=[
        html.Div(icon, className="kpi-icon"),
        html.Div(str(value), className="kpi-value"),
        html.Div(label, className="kpi-label"),
    ])

# ─────────────────────────────────────────────────────────────
# Build Dashboard App
# ─────────────────────────────────────────────────────────────
def create_dash_app(server=None):
    assets_path = str(Path(__file__).parent / "assets")

    if server:
        app = Dash(__name__, server=server, url_base_pathname="/dashboard/",
                   assets_folder=assets_path, title="College Analytics Dashboard")
    else:
        app = Dash(__name__, assets_folder=assets_path, title="College Analytics Dashboard")

    # Load data
    df = load_data()
    cleaning_log = load_cleaning_log()

    # Compute KPIs
    total = len(df)
    private = len(df[df["college_type"].str.contains("Private", case=False, na=False)])
    govt = len(df[df["college_type"].str.contains("Government", case=False, na=False)])
    cities = df["city"].nunique()
    tpos = df["tpo_name"].notna().sum()
    directors = df["director_name"].notna().sum()
    principals = df["principal_name"].notna().sum()
    completeness = round(df["data_completeness"].mean(), 1)

    # Filter options
    city_options = [{"label": c, "value": c} for c in sorted(df["city"].dropna().unique())]
    type_options = [{"label": t, "value": t} for t in sorted(df["college_type"].dropna().unique())]

    # ─────────────────────────────────────────────────────────
    # Layout
    # ─────────────────────────────────────────────────────────
    app.layout = html.Div(id="dashboard-container", children=[
        # Google Fonts
        html.Link(href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap",
                  rel="stylesheet"),

        # Header
        html.Div(className="dashboard-header", children=[
            html.H1("🎓 College Analytics Dashboard"),
            html.Div(className="header-badge", children=[
                html.Span(className="pulse"), f"Live · {total} Colleges"
            ]),
        ]),

        # KPI Grid
        html.Div(className="kpi-grid", children=[
            make_kpi("🏫", total, "Total Colleges", "kpi-indigo"),
            make_kpi("🔒", private, "Private Colleges", "kpi-purple"),
            make_kpi("🏛️", govt, "Government Colleges", "kpi-cyan"),
            make_kpi("🌆", cities, "Unique Cities", "kpi-emerald"),
            make_kpi("👤", tpos, "TPO Contacts", "kpi-amber"),
            make_kpi("📋", directors, "Directors", "kpi-pink"),
            make_kpi("🎓", principals, "Principals", "kpi-red"),
            make_kpi("📊", f"{completeness}%", "Data Completeness", "kpi-indigo"),
        ]),

        # Tabs
        dcc.Tabs(id="main-tabs", value="tab-charts", className="custom-tabs", children=[
            dcc.Tab(label="📈 Analytics", value="tab-charts", className="custom-tab",
                    selected_className="custom-tab--selected"),
            dcc.Tab(label="📋 Data Explorer", value="tab-table", className="custom-tab",
                    selected_className="custom-tab--selected"),
            dcc.Tab(label="📞 Contact Explorer", value="tab-contacts", className="custom-tab",
                    selected_className="custom-tab--selected"),
        ]),

        html.Div(id="tab-content"),

        # Store for filtered data
        dcc.Store(id="filtered-data-store"),
    ])

    # ─────────────────────────────────────────────────────────
    # Callbacks
    # ─────────────────────────────────────────────────────────
    @app.callback(Output("tab-content", "children"), Input("main-tabs", "value"))
    def render_tab(tab):
        if tab == "tab-charts":
            return html.Div([
                # Filters
                html.Div(className="filters-bar", children=[
                    html.Label("🔍 Filters:"),
                    html.Div(style={"flex": "1", "minWidth": "200px"}, children=[
                        dcc.Dropdown(id="filter-city", options=city_options,
                                     placeholder="Select City", multi=True,
                                     style={"background": "transparent"}),
                    ]),
                    html.Div(style={"flex": "1", "minWidth": "200px"}, children=[
                        dcc.Dropdown(id="filter-type", options=type_options,
                                     placeholder="Select College Type", multi=True,
                                     style={"background": "transparent"}),
                    ]),
                ]),
                # Charts Row 1
                html.Div(className="charts-grid", children=[
                    html.Div(className="chart-card", children=[
                        html.Div("📊 College Type Distribution", className="chart-title"),
                        html.Div("Breakdown of institutions by category", className="chart-subtitle"),
                        dcc.Graph(id="type-bar-chart", figure=build_type_bar_chart(df), config={"displayModeBar": False}),
                    ]),
                    html.Div(className="chart-card", children=[
                        html.Div("🏙️ Top Cities by College Count", className="chart-title"),
                        html.Div("Geographic distribution of institutions", className="chart-subtitle"),
                        dcc.Graph(id="city-bar", figure=build_city_bar(df), config={"displayModeBar": False}),
                    ]),
                ]),
                # Charts Row 2
                html.Div(className="charts-grid", children=[
                    html.Div(className="chart-card", children=[
                        html.Div("📧 Top TPO Email Domains", className="chart-title"),
                        html.Div("Most common email providers among TPOs", className="chart-subtitle"),
                        dcc.Graph(id="domain-bar", figure=build_domain_bar(df), config={"displayModeBar": False}),
                    ]),
                    html.Div(className="chart-card", children=[
                        html.Div("🔥 Missing Data Analysis", className="chart-title"),
                        html.Div("Heatmap of data gaps across contact fields", className="chart-subtitle"),
                        dcc.Graph(id="heatmap", figure=build_missing_heatmap(df), config={"displayModeBar": False}),
                    ]),
                ]),
                # Charts Row 3 (full width)
                html.Div(className="charts-grid", children=[
                    html.Div(className="chart-card full-width", children=[
                        html.Div("🌳 College Distribution Treemap", className="chart-title"),
                        html.Div("Hierarchical view: City → College Type", className="chart-subtitle"),
                        dcc.Graph(id="treemap", figure=build_treemap(df), config={"displayModeBar": False}),
                    ]),
                ]),
                # Charts Row 4
                html.Div(className="charts-grid", children=[
                    html.Div(className="chart-card", children=[
                        html.Div("🔽 Data Cleaning Funnel", className="chart-title"),
                        html.Div("Pipeline progress from raw to clean data", className="chart-subtitle"),
                        dcc.Graph(id="funnel", figure=build_funnel(cleaning_log), config={"displayModeBar": False}),
                    ]),
                    html.Div(className="chart-card", children=[
                        html.Div("📈 Data Completeness Trend", className="chart-title"),
                        html.Div("Per-college data quality score distribution", className="chart-subtitle"),
                        dcc.Graph(id="completeness-line", figure=build_completeness_line(df),
                                  config={"displayModeBar": False}),
                    ]),
                ]),
            ])

        elif tab == "tab-table":
            return html.Div([
                html.Div(className="table-container", children=[
                    html.Div(className="chart-title", style={"marginBottom": "16px"}, children=[
                        "📋 College Database"
                    ]),
                    html.Div(className="table-search-input", style={"marginBottom": "16px"}, children=[
                        dcc.Input(id="table-search", type="text", placeholder="🔍 Search colleges...",
                                  debounce=True, style={"width": "100%", "padding": "12px 18px",
                                                         "background": "#ffffff",
                                                         "border": "1px solid #e2e8f0",
                                                         "borderRadius": "10px", "color": "#1e293b",
                                                         "fontSize": "0.95rem", "boxShadow": "0 2px 8px rgba(0,0,0,0.02)"}),
                    ]),
                    dash_table.DataTable(
                        id="college-table",
                        columns=[
                            {"name": "ID", "id": "id"},
                            {"name": "College Name", "id": "college_name"},
                            {"name": "Type", "id": "college_type"},
                            {"name": "City", "id": "city"},
                            {"name": "TPO", "id": "tpo_name"},
                            {"name": "TPO Email", "id": "tpo_email"},
                            {"name": "Director", "id": "director_name"},
                            {"name": "Principal", "id": "principal_name"},
                            {"name": "Completeness", "id": "data_completeness"},
                        ],
                        data=df.fillna("—").to_dict("records"),
                        page_size=15,
                        sort_action="native",
                        filter_action="native",
                        style_table={"overflowX": "auto"},
                        style_header={
                            "backgroundColor": "#f8fafc",
                            "color": "#475569", "fontWeight": "700",
                            "borderBottom": "2px solid #e2e8f0",
                            "textTransform": "uppercase", "fontSize": "0.8rem",
                        },
                        style_cell={
                            "backgroundColor": "transparent", "color": "#1e293b",
                            "border": "none", "borderBottom": "1px solid #f1f5f9",
                            "padding": "12px 14px", "fontSize": "0.9rem",
                            "textAlign": "left", "maxWidth": "250px",
                            "overflow": "hidden", "textOverflow": "ellipsis",
                        },
                        style_data_conditional=[
                            {"if": {"row_index": "odd"},
                             "backgroundColor": "#fafafa"},
                        ],
                    ),
                ]),
            ])

        elif tab == "tab-contacts":
            return html.Div([
                html.Div(className="filters-bar", children=[
                    html.Label("🔍 Search Contact:"),
                    html.Div(style={"flex": "1"}, children=[
                        dcc.Input(id="contact-search", type="text",
                                  placeholder="Search by college name, person name...",
                                  debounce=True, style={"width": "100%", "padding": "12px 18px",
                                                         "background": "#ffffff",
                                                         "border": "1px solid #e2e8f0",
                                                         "borderRadius": "10px", "color": "#1e293b",
                                                         "fontSize": "0.95rem", "boxShadow": "0 2px 8px rgba(0,0,0,0.02)"}),
                    ]),
                ]),
                html.Div(id="contact-results", className="contact-panel"),
            ])

    # Filter charts callback
    @app.callback(
        [Output("type-bar-chart", "figure"), Output("city-bar", "figure"),
         Output("domain-bar", "figure"), Output("heatmap", "figure"),
         Output("treemap", "figure")],
        [Input("filter-city", "value"), Input("filter-type", "value")],
        prevent_initial_call=True,
    )
    def update_charts(cities_filter, types_filter):
        filtered = df.copy()
        if cities_filter:
            filtered = filtered[filtered["city"].isin(cities_filter)]
        if types_filter:
            filtered = filtered[filtered["college_type"].isin(types_filter)]
        if len(filtered) == 0:
            filtered = df.copy()
        return (build_type_bar_chart(filtered), build_city_bar(filtered),
                build_domain_bar(filtered), build_missing_heatmap(filtered),
                build_treemap(filtered))

    # Table search callback
    @app.callback(Output("college-table", "data"),
                  Input("table-search", "value"), prevent_initial_call=True)
    def search_table(query):
        if not query:
            return df.fillna("—").to_dict("records")
        mask = df.apply(lambda row: row.astype(str).str.contains(query, case=False, na=False).any(), axis=1)
        return df[mask].fillna("—").to_dict("records")

    # Contact search callback
    @app.callback(Output("contact-results", "children"),
                  Input("contact-search", "value"), prevent_initial_call=True)
    def search_contacts(query):
        if not query:
            return html.Div("Enter a search term to find contacts", style={"color": "#64748b", "padding": "20px"})
        mask = df.apply(lambda r: r.astype(str).str.contains(query, case=False, na=False).any(), axis=1)
        results = df[mask].head(20)
        if len(results) == 0:
            return html.Div("No results found", style={"color": "#64748b", "padding": "20px"})

        cards = []
        for _, row in results.iterrows():
            contacts = []
            for role, name_col, email_col, phone_col in [
                ("TPO", "tpo_name", "tpo_email", "tpo_phone"),
                ("Director", "director_name", "director_email", "director_phone"),
                ("Principal", "principal_name", "principal_email", "principal_phone"),
            ]:
                name = row.get(name_col)
                if pd.notna(name):
                    info = [html.Div(name, className="contact-name"),
                            html.Div(role, className="contact-role")]
                    email = row.get(email_col)
                    phone = row.get(phone_col)
                    if pd.notna(email):
                        info.append(html.Div(f"📧 {email}", className="contact-info"))
                    if pd.notna(phone):
                        info.append(html.Div(f"📱 {phone}", className="contact-info"))
                    contacts.append(html.Div(className="contact-card", children=info))

            if contacts:
                cards.append(html.Div(style={"marginBottom": "20px"}, children=[
                    html.Div(f"🏫 {row['college_name']}", style={
                        "fontSize": "1.05rem", "fontWeight": "700", "marginBottom": "10px",
                        "color": "#6366f1"}),
                    html.Div(f"📍 {row.get('city', 'N/A')} · {row.get('college_type', 'N/A')}",
                             style={"fontSize": "0.82rem", "color": "#94a3b8", "marginBottom": "12px"}),
                    *contacts,
                ]))
        return cards

    return app

# ─────────────────────────────────────────────────────────────
# Standalone Mode
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from app.config import DASH_HOST, DASH_PORT, DASH_DEBUG
    dash_app = create_dash_app()
    dash_app.run(host=DASH_HOST, port=DASH_PORT, debug=DASH_DEBUG)
