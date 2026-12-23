"""Tell: a 100% renewable default, against what the New England grid generates."""
from __future__ import annotations

from datetime import datetime

import plotly.graph_objects as go
from dash import dcc, html

import eia
from .card import tell_card

CARD_ID = "renewable-default"
CLAIM = "ACE Local Green, Arlington's default electricity product, is 100% renewable."
HEADLINE = "The contract is 100% renewable. The grid behind it isn't."

COLORS = {
    "nuclear": "#b7a6d9",
    "gas": "#9a8f85",
    "fossil_other": "#4a4541",
    "other": "#d6cfc6",
    "hydro": "#3f8fc4",
    "wind": "#2bb39a",
    "solar": "#f2b632",
}

SOURCES = [
    (
        "EIA Hourly Electric Grid Monitor",
        "https://www.eia.gov/electricity/gridmonitor/",
        "(Form EIA-930): hourly net generation by energy source for ISO New England.",
    ),
    (
        "Arlington Community Electricity",
        "https://ace.arlingtonma.gov/",
        "program options and renewable content, retrieved 2026-12-20.",
    ),
    (
        "ISO New England, Resource Mix",
        "https://www.iso-ne.com/about/key-stats/resource-mix",
        "2025 imports, distributed solar and annual generation shares, retrieved 2026-12-22.",
    ),
]


def _pct(value: float) -> str:
    return f"{value:.0f}%"


def _when(moment: datetime) -> str:
    hour = moment.hour % 12 or 12
    return f"{moment:%a %b} {moment.day}, {hour} {'AM' if moment.hour < 12 else 'PM'}"


def _chart(mix: eia.FuelMix) -> go.Figure:
    figure = go.Figure()
    for key, label, _ in eia.GROUPS:
        figure.add_trace(
            go.Scatter(
                x=mix.hours,
                y=mix.series[key],
                name=label,
                mode="lines",
                stackgroup="generation",
                line={"width": 0},
                fillcolor=COLORS[key],
                hovertemplate="%{y:,.0f} MWh",
            )
        )
    figure.update_layout(
        height=320,
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "system-ui, -apple-system, 'Segoe UI', sans-serif", "size": 12, "color": "#4b5661"},
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0, "traceorder": "normal"},
        xaxis={"showgrid": False, "tickformat": "%a %b %-d", "hoverformat": "%a %b %-d, %-I %p"},
        yaxis={"title": "MWh per hour", "gridcolor": "#e6e0d8", "tickformat": ",.0f", "rangemode": "tozero"},
    )
    return figure


def _visual(mix: eia.FuelMix):
    return [
        html.Div(
            className="versus",
            children=[
                html.Div(
                    className="versus__side versus__side--claim",
                    children=[
                        html.Span("100%", className="versus__number"),
                        html.Span("renewable on the contract, counted over a year", className="versus__label"),
                    ],
                ),
                html.Span("vs", className="versus__divider"),
                html.Div(
                    className="versus__side versus__side--data",
                    children=[
                        html.Span(_pct(mix.renewable_share), className="versus__number"),
                        html.Span(
                            "wind, solar and hydro in New England's generation, last 7 days",
                            className="versus__label",
                        ),
                    ],
                ),
            ],
        ),
        dcc.Graph(figure=_chart(mix), config={"displayModeBar": False}, className="tell-card__chart"),
    ]


def _unavailable():
    return tell_card(
        card_id=CARD_ID,
        wide=True,
        visual=html.P(
            "Grid data isn't available right now. Please check back in a few minutes.",
            className="tell-card__empty",
        ),
        claim=CLAIM,
        headline=HEADLINE,
        blurb="This card compares the annual claim with what New England's power plants generate hour by hour.",
        tell=["The comparison will appear here once the data loads."],
        limits=["Nothing yet: the hourly data couldn't be retrieved."],
        sources=SOURCES,
    )


def build():
    mix = eia.get_fuel_mix()
    if mix is None:
        return _unavailable()

    greenest_hour, greenest_share = mix.greenest
    least_hour, least_share = mix.least_green
    latest = _when(mix.hours[-1])

    return tell_card(
        card_id=CARD_ID,
        wide=True,
        visual=_visual(mix),
        claim=CLAIM,
        headline=HEADLINE,
        blurb=(
            "Arlington's default product matches all of its customers' electricity use with renewable "
            f"energy certificates. Over the last 7 days, wind, solar and hydro produced "
            f"{_pct(mix.renewable_share)} of what New England's power plants generated."
        ),
        tell=[
            "The tell is the gap between an annual claim and an hourly reality.",
            (
                "A renewable energy certificate (REC) records that one megawatt-hour of renewable power "
                "was generated in, or delivered to, New England. ACE buys enough of them to cover 100% "
                "of its Local Green customers' usage over a year. That is a real purchase, and RECs are "
                "the accepted legal way to make a renewable claim. What a REC can't do is change which "
                "power plants are running when you switch on a light."
            ),
            (
                f"In the last 7 days, natural gas supplied {_pct(mix.shares['gas'])} of the region's "
                f"generation and nuclear {_pct(mix.shares['nuclear'])}. The greenest hour was "
                f"{_when(greenest_hour)}, at {_pct(greenest_share)} wind, solar and hydro. The least "
                f"green was {_when(least_hour)}, at {_pct(least_share)}."
            ),
            (
                "So both numbers are true. One says who paid for renewable generation this year. The "
                "other says how far the grid itself still has to go."
            ),
        ],
        limits=[
            "It is the regional grid, not Arlington. Electricity can't be traced from a plant to a town.",
            (
                "Imports aren't included. ISO New England reports that about 7% of the region's "
                "electricity in 2025 came from New York, Québec and New Brunswick."
            ),
            (
                "The two percentages use different yardsticks. Here, renewable means wind, solar and "
                "hydro. Massachusetts Class I certificates have their own eligibility rules."
            ),
            (
                f"EIA's \"Other\" category ({_pct(mix.shares['other'])} here) is left out. ISO New "
                "England counts refuse, wood and landfill gas, about 4% of 2025 generation, as renewables."
            ),
            (
                "Rooftop solar is probably undercounted. ISO New England says most distributed solar "
                "is connected behind the meter, where the grid sees it as lower demand."
            ),
            "Battery and pumped storage are left out, because they re-deliver power generated earlier.",
        ],
        sources=SOURCES,
        note=(
            f"Latest hour shown: {latest} Eastern. EIA publishes about a day behind."
            if mix.is_live
            else f"EIA couldn't be reached, so this is saved data. Latest hour shown: {latest} Eastern."
        ),
    )
