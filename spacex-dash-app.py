from pathlib import Path

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, dcc, html


csv_path = Path(__file__).with_name("spacex_launch_dash.csv")
spacex_df = pd.read_csv(csv_path)

payload_col = "Payload Mass (kg)"
min_payload = float(spacex_df[payload_col].min())
max_payload = float(spacex_df[payload_col].max())
launch_sites = sorted(spacex_df["Launch Site"].dropna().unique())

app = Dash(__name__)

app.layout = html.Div([
    html.H1(
        "SpaceX Launch Records Dashboard",
        style={"textAlign": "center", "color": "#503D36", "fontSize": 40},
    ),

    # TASK 1: Launch site dropdown
    html.Label("Launch site", htmlFor="site-dropdown"),
    dcc.Dropdown(
        id="site-dropdown",
        options=[
            {"label": "All Sites", "value": "ALL"},
            *[{"label": site, "value": site} for site in launch_sites],
        ],
        value="ALL",
        placeholder="Select a Launch Site here",
        searchable=True,
        clearable=False,
    ),

    # TASK 2: Success pie chart
    dcc.Graph(id="success-pie-chart"),

    # TASK 3: Payload range slider
    html.P("Payload range (kg)"),
    dcc.RangeSlider(
        id="payload-slider",
        min=0,
        max=10000,
        step=1000,
        marks={kg: str(kg) for kg in range(0, 10001, 2000)},
        value=[min_payload, max_payload],
        tooltip={"placement": "bottom"},
    ),

    # TASK 4: Payload vs. landing outcome scatter plot
    dcc.Graph(id="success-payload-scatter-chart"),
])


# TASK 2: Update the pie chart when the selected site changes.
@app.callback(
    Output("success-pie-chart", "figure"),
    Input("site-dropdown", "value"),
)
def update_pie(selected_site):
    if selected_site == "ALL":
        success_counts = (
            spacex_df.groupby("Launch Site", as_index=False)["class"]
            .sum()
            .rename(columns={"class": "Successful landings"})
        )
        return px.pie(
            success_counts,
            names="Launch Site",
            values="Successful landings",
            title="Successful landings by launch site",
        )

    site_df = spacex_df.loc[spacex_df["Launch Site"].eq(selected_site)]
    outcome_counts = (
        site_df["class"]
        .value_counts()
        .reindex([1, 0], fill_value=0)
        .rename_axis("class")
        .reset_index(name="Count")
    )
    outcome_counts["Outcome"] = outcome_counts["class"].map({
        1: "Success",
        0: "Failure",
    })

    return px.pie(
        outcome_counts,
        names="Outcome",
        values="Count",
        title=f"Landing outcomes at {selected_site}",
    )


# TASK 4: Update the scatter plot when the site or payload range changes.
@app.callback(
    Output("success-payload-scatter-chart", "figure"),
    Input("site-dropdown", "value"),
    Input("payload-slider", "value"),
)
def update_scatter(selected_site, payload_range):
    low, high = payload_range
    matches_filters = spacex_df[payload_col].between(low, high)

    if selected_site != "ALL":
        matches_filters &= spacex_df["Launch Site"].eq(selected_site)

    filtered = spacex_df.loc[matches_filters]
    site_label = "All Sites" if selected_site == "ALL" else selected_site

    fig = px.scatter(
        filtered,
        x=payload_col,
        y="class",
        color="Booster Version Category",
        hover_data=["Launch Site"],
        title=f"Payload mass vs. landing outcome — {site_label}",
        labels={"class": "Landing outcome"},
    )
    fig.update_yaxes(
        tickvals=[0, 1],
        ticktext=["Failure", "Success"],
        range=[-0.15, 1.15],
    )

    if filtered.empty:
        fig.add_annotation(
            text="No launches match the filters.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )

    return fig


if __name__ == "__main__":
    app.run(port=8050)