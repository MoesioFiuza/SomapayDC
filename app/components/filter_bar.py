from __future__ import annotations

from dash import dcc, html

from app.filtros import opcoes_instituicao, opcoes_ramo, opcoes_uf


def filter_bar(opcoes_assunto: list[dict]) -> html.Div:
    dd = dict(multi=True, searchable=True, clearable=True)
    return html.Div(
        className="ji-filter ji-filter-global",
        children=[
            html.Div(
                className="ji-filter-grid",
                children=[
                    _campo("Instituições", dcc.Dropdown(id="filtro-inst", options=opcoes_instituicao(), placeholder="Todas", **dd)),
                    _campo("UF", dcc.Dropdown(id="filtro-uf", options=opcoes_uf(), placeholder="Todas", **dd)),
                    _campo("Assunto", dcc.Dropdown(id="filtro-assunto", options=opcoes_assunto, placeholder="Todos os assuntos", **dd)),
                    _campo("Ramo da Justiça", dcc.Dropdown(id="filtro-ramo", options=opcoes_ramo(), placeholder="Todos", **dd)),
                    _campo(
                        "Ajuizamento (filtro global)",
                        html.Div(
                            className="ji-filter-anos",
                            children=[
                                dcc.Input(id="ajuiz-ini", type="number", placeholder="De", className="ano-campo"),
                                dcc.Input(id="ajuiz-fim", type="number", placeholder="Até", className="ano-campo"),
                            ],
                        ),
                    ),
                ],
            ),
            html.Div(
                className="ji-filter-actions",
                children=[
                    html.Div(
                        className="ji-seg",
                        children=[
                            html.Button("Todos", id="btn-todos", n_clicks=0, className="ji-btn is-active", type="button"),
                            html.Button("Só consignado", id="btn-consignado", n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
                        ],
                    ),
                    html.Button("Limpar filtros", id="btn-limpar", n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
                ],
            ),
            html.Div(id="recorte-ativo", className="ji-recorte"),
            html.Div(id="filtro-chips", className="ji-chips"),
            html.P(
                "O cadastro de instituições (8) não muda com o recorte. Os demais indicadores seguem os filtros globais. "
                "O intervalo 3/5/10 anos do gráfico temporal é só visual.",
                className="ji-filter-note",
            ),
        ],
    )


def _campo(rotulo: str, corpo) -> html.Div:
    return html.Div(
        className="ji-filter-field",
        children=[html.Label(rotulo, className="ji-filter-label"), corpo],
    )
