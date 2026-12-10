from __future__ import annotations

from dash import html

from app.components import icons
from app.identity import AMBIENTE_DEV, PAGINA_VISAO_GERAL, SECAO_ANALISES


def header() -> html.Header:
    return html.Header(
        className="ji-topbar",
        children=[
            html.Div(
                style={"display": "flex", "alignItems": "center", "gap": "12px"},
                children=[
                    html.Button(
                        icons.panel(),
                        id="btn-sidebar",
                        n_clicks=0,
                        className="ji-icon-btn",
                        title="Recolher ou expandir o menu",
                        type="button",
                    ),
                    html.Div(
                        className="ji-breadcrumb",
                        children=[
                            html.Span(SECAO_ANALISES),
                            html.Span("/", className="ji-meta"),
                            html.Strong(PAGINA_VISAO_GERAL, id="topo-pagina"),
                        ],
                    ),
                ],
            ),
            html.Div(
                className="ji-topbar-actions",
                children=[
                    html.Div(f"ambiente · {AMBIENTE_DEV}", className="ji-env-pill"),
                    html.Button(
                        icons.sun(),
                        id="btn-tema",
                        n_clicks=0,
                        className="ji-icon-btn",
                        title="Alternar tema claro ou escuro",
                        type="button",
                    ),
                ],
            ),
        ],
    )
