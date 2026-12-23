"""The Tell: a Dash app. Run locally with `python app.py`."""
from __future__ import annotations

from pathlib import Path

from dash import Dash, Input, Output, dcc, html

from tells import TELLS, UPCOMING
from tells.card import placeholder_card

ASSETS = Path(__file__).parent / "assets"
SPLASH_PHOTO_NAMES = ("splash.jpg", "splash.jpeg", "splash.png", "splash.webp")

app = Dash(
    __name__,
    title="The Tell",
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
server = app.server  # WSGI entry point for PythonAnywhere


def splash_photo_url() -> str | None:
    """URL of the splash photo, if one has been added to assets/."""
    for name in SPLASH_PHOTO_NAMES:
        if (ASSETS / name).exists():
            return app.get_asset_url(name)
    return None


def splash():
    photo = splash_photo_url()
    style = {"backgroundImage": f"linear-gradient(rgba(11, 22, 30, 0.55), rgba(11, 22, 30, 0.75)), url({photo})"} if photo else {}
    return html.Main(
        className="splash",
        style=style,
        children=html.Div(
            className="splash__inner",
            children=[
                html.H1("The Tell", className="splash__title"),
                html.P("Tell me without telling me.", className="splash__tagline"),
                html.P(
                    "Public data that quietly shows what sustainability claims leave out.",
                    className="splash__sub",
                ),
                dcc.Link("See the tells", href=app.get_relative_path("/tells"), className="splash__enter"),
            ],
        ),
    )


def tells_page():
    return html.Div(
        className="page",
        children=[
            html.Header(
                className="page__header",
                children=[
                    dcc.Link("The Tell", href=app.get_relative_path("/"), className="page__wordmark"),
                    html.P(
                        "Each card sets a sustainability claim beside a dataset that wasn't built to check it.",
                        className="page__intro",
                    ),
                ],
            ),
            html.Main(
                className="tell-grid",
                children=[build() for build in TELLS]
                + [placeholder_card(title, description) for title, description in UPCOMING],
            ),
            html.Footer(
                "An independent project. Not affiliated with the Town of Arlington, Arlington Community "
                "Electricity, Eversource, ISO New England or the U.S. Energy Information Administration.",
                className="page__footer",
            ),
        ],
    )


app.layout = html.Div([dcc.Location(id="url"), html.Div(id="page")])


@app.callback(Output("page", "children"), Input("url", "pathname"))
def render(pathname):
    if app.strip_relative_path(pathname or "/") == "tells":
        return tells_page()
    return splash()


if __name__ == "__main__":
    app.run(debug=True)
