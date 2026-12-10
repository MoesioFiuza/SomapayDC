from __future__ import annotations

from dash import html


def page_header(filtros=None, titulo: str = "", lede: str = "") -> html.Div:
    return html.Div(
        className="ji-page-head",
        children=[
            html.Div(
                [
                    html.P("Análises", className="ji-kicker"),
                    html.H1(titulo, className="ji-title"),
                    html.P(lede, className="ji-lede") if lede else None,
                ]
            ),
            filtros,
        ],
    )
