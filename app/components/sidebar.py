from __future__ import annotations

from dash import html

from app.components import icons
from app.identity import (
    AMBIENTE_DEV,
    FONTE_DADOS,
    PAGINA_VISAO_GERAL,
    PRODUTO,
    SNAPSHOT_ROTULO,
)

_NAV = [
    ("visao-geral", PAGINA_VISAO_GERAL, icons.layout, True),
    ("instituicoes", "Instituições", icons.building, True),
    ("geografia", "Geografia", icons.map_pin, True),
    ("temporal", "Temporal", icons.clock, True),
    ("processos", "Processos", icons.file_stack, True),
    ("cruzamentos", "Cruzamentos", icons.cross, True),
    ("qualidade", "Qualidade dos dados", icons.shield, True),
]


def sidebar() -> html.Aside:
    itens = []
    for chave, rotulo, icone, ativo in _NAV:
        classes = "ji-nav-item is-active" if chave == "visao-geral" else ("ji-nav-item" if ativo else "ji-nav-item is-soon")
        itens.append(
            html.Button(
                [
                    icone(),
                    html.Span(rotulo, className="ji-nav-label"),
                    None if ativo else html.Span("em breve", className="ji-nav-soon"),
                ],
                id={"tipo": "nav", "pagina": chave},
                className=classes,
                title=rotulo if ativo else f"{rotulo} — módulo ainda não disponível",
                disabled=not ativo,
                n_clicks=0,
                type="button",
            )
        )
    return html.Aside(
        className="ji-sidebar",
        children=[
            html.Div(
                className="ji-brand",
                children=[icons.mark(), html.Span(PRODUTO, className="ji-brand-name")],
                title=PRODUTO,
            ),
            html.Nav(
                className="ji-nav",
                children=[html.Div("Análises", className="ji-nav-group-title"), *itens],
                **{"aria-label": "Análises"},
            ),
            html.Div(
                className="ji-sidebar-foot ji-meta",
                children=[
                    html.Div(f"Ambiente {AMBIENTE_DEV}"),
                    html.Div(FONTE_DADOS),
                    html.Div(SNAPSHOT_ROTULO),
                ],
            ),
        ],
    )
