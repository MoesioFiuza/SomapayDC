from __future__ import annotations

import os

from dash import dcc, html

from app.components.filter_bar import filter_bar
from app.components.header import header
from app.components.sidebar import sidebar
from app.filtros import VAZIO


def app_shell(visao, instituicoes, geografia, temporal, processos, cruzamentos, qualidade, filtros) -> html.Div:
    recolhida = os.environ.get("DASH_SIDEBAR_COLLAPSED") == "1"
    classe = "ji-shell is-collapsed" if recolhida else "ji-shell"
    return html.Div(
        id="ji-shell",
        className=classe,
        children=[
            dcc.Store(id="sidebar-collapsed", data=recolhida),
            dcc.Store(id="store-tema", data="light"),
            dcc.Store(id="store-pagina", data="visao-geral"),
            dcc.Store(id="store-filtros", data=VAZIO),
            dcc.Store(id="store-ranking"),
            dcc.Store(id="store-geo"),
            dcc.Store(id="store-banco-uf"),
            dcc.Store(id="store-assuntos"),
            dcc.Store(id="store-tempo"),
            dcc.Store(id="store-heat"),
            dcc.Store(id="store-kpis"),
            dcc.Store(id="store-rank-modo", data="volume"),
            dcc.Store(id="store-geo-view", data="mapa"),
            dcc.Store(id="store-assunto-n", data=12),
            sidebar(),
            html.Div(
                className="ji-workspace",
                children=[
                    header(),
                    html.Div(filtros, className="ji-filtros-globais"),
                    html.Main(
                        className="ji-main",
                        children=[
                            html.Div(id="pag-visao-geral", children=visao),
                            html.Div(id="pag-instituicoes", children=instituicoes, style={"display": "none"}),
                            html.Div(id="pag-geografia", children=geografia, style={"display": "none"}),
                            html.Div(id="pag-temporal", children=temporal, style={"display": "none"}),
                            html.Div(id="pag-processos", children=processos, style={"display": "none"}),
                            html.Div(id="pag-cruzamentos", children=cruzamentos, style={"display": "none"}),
                            html.Div(id="pag-qualidade", children=qualidade, style={"display": "none"}),
                        ],
                    ),
                ],
            ),
        ],
    )
