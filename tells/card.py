"""Shared card layout. Every tell renders through tell_card()."""
from __future__ import annotations

from dash import html


def tell_card(*, card_id, visual, claim, headline, blurb, tell, limits, sources, note=None, wide=False):
    """One tell.

    visual   -- the data, shown first and largest
    claim    -- what is said or reported
    headline -- the tell in one line
    blurb    -- one or two sentences, always visible
    tell     -- list of paragraphs, revealed on click
    limits   -- list of things the data can't tell you
    sources  -- list of (label, url, detail) tuples
    note     -- optional status line, e.g. when data is stale
    """
    return html.Article(
        id=card_id,
        className="tell-card tell-card--wide" if wide else "tell-card",
        children=[
            html.Div(visual, className="tell-card__visual"),
            html.Div(
                className="tell-card__body",
                children=[
                    html.P(["The claim: ", html.Strong(claim)], className="tell-card__claim"),
                    html.H2(headline, className="tell-card__headline"),
                    html.P(blurb, className="tell-card__blurb"),
                    html.Details(
                        className="tell-card__reveal",
                        children=[
                            html.Summary(
                                [
                                    html.Span("Reveal the tell", className="when-closed"),
                                    html.Span("Hide the tell", className="when-open"),
                                ]
                            ),
                            html.Div(
                                className="tell-card__explanation",
                                children=[html.P(paragraph) for paragraph in tell]
                                + [
                                    html.H3("What this can't tell you"),
                                    html.Ul([html.Li(limit) for limit in limits]),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            html.Footer(
                className="tell-card__sources",
                children=[
                    html.H3("Sources"),
                    html.Ul(
                        [
                            html.Li([html.A(label, href=url, target="_blank", rel="noopener"), f" {detail}"])
                            for label, url, detail in sources
                        ]
                    ),
                ]
                + ([html.P(note, className="tell-card__note")] if note else []),
            ),
        ],
    )


def placeholder_card(title, description):
    """An empty slot for a tell that isn't built yet."""
    return html.Article(
        className="tell-card tell-card--placeholder",
        children=[
            html.P("Coming soon", className="tell-card__claim"),
            html.H2(title, className="tell-card__headline"),
            html.P(description, className="tell-card__blurb"),
        ],
    )
