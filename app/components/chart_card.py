from __future__ import annotations

from dash import dcc, html

from app.components import icons

GRAPH_CONFIG = {
    "displayModeBar": False,
    "responsive": True,
    "locale": "pt-BR",
}

GRAPH_CONFIG_ZOOM = {
    "displayModeBar": True,
    "displaylogo": False,
    "responsive": True,
    "locale": "pt-BR",
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
}


_ROTULOS_DICA = (
    ("mostra", "O que mostra"),
    ("ler", "O que observar"),
    ("porque", "Por que este gráfico"),
)


def ajuda_grafico(
    dica: str | dict | None,
    rotulo: str = "Sobre este gráfico",
    etiqueta: str | None = None,
) -> html.Div | None:
    """Ícone (e opcionalmente o rótulo Ajuda) ao lado do título. Texto longo fica no painel."""
    if not dica:
        return None
    if isinstance(dica, str):
        corpo = [html.P(dica)]
    else:
        corpo = []
        for chave, secao in _ROTULOS_DICA:
            texto = (dica.get(chave) or "").strip()
            if texto:
                corpo.append(
                    html.P(
                        [html.Span(secao, className="ji-tip-k"), " ", texto],
                        className="ji-tip-p",
                    )
                )
        siglas = dica.get("siglas")
        if siglas:
            itens = []
            pares = siglas.items() if isinstance(siglas, dict) else siglas
            for item in pares:
                if isinstance(item, (tuple, list)) and len(item) >= 2:
                    chave, texto = item[0], item[1]
                else:
                    continue
                itens.append(html.Li([html.Strong(f"{chave} — "), texto]))
            if itens:
                corpo.append(
                    html.Div(
                        [
                            html.Span("Siglas", className="ji-tip-k"),
                            html.Ul(itens, className="ji-tip-siglas"),
                        ],
                        className="ji-tip-p",
                    )
                )
        if not corpo:
            return None
    botao = [icons.info()]
    classes = "ji-info"
    if etiqueta:
        botao.append(html.Span(etiqueta, className="ji-info-txt"))
        classes += " ji-info-chip"
    return html.Div(
        className="ji-tip",
        children=[
            html.Button(
                botao,
                className=classes,
                type="button",
                **{"aria-label": rotulo},
            ),
            html.Div(corpo, className="ji-tip-box", role="tooltip"),
        ],
    )


def chart_card(
    *,
    titulo: str,
    graph_id: str,
    descricao: str = "",
    dica: str | dict | None = None,
    className: str = "ji-span-12",
    controles=None,
    zoom: bool = False,
    corpo=None,
) -> html.Div:
    from app.dicas_graficos import dica as dica_por_id

    dica = dica_por_id(graph_id) or dica
    ajuda = ajuda_grafico(dica, etiqueta="Ajuda")
    ferramentas = list(controles or [])
    if ajuda:
        ferramentas.insert(0, ajuda)
    ferramentas.append(
        html.Button(
            "Tela cheia",
            id={"tipo": "full", "alvo": graph_id},
            n_clicks=0,
            className="ji-chip ji-full-btn",
            type="button",
        )
    )
    corpo = corpo or dcc.Loading(
        dcc.Graph(
            id=graph_id,
            config=GRAPH_CONFIG_ZOOM if zoom else GRAPH_CONFIG,
            style={"height": "100%", "minHeight": "280px"},
        ),
        type="dot",
        color="#2563EB",
    )
    return html.Div(
        id=f"card-{graph_id}",
        className=f"ji-chart {className}",
        children=[
            html.Div(
                className="ji-chart-head",
                children=[
                    html.Div(
                        [
                            html.Div(
                                className="ji-chart-title-row",
                                children=[
                                    html.H2(titulo, className="ji-chart-title"),
                                    ajuda_grafico(dica),
                                ],
                            ),
                            html.P(descricao, className="ji-chart-desc") if descricao else None,
                        ]
                    ),
                    html.Div(ferramentas, className="ji-chart-tools"),
                ],
            ),
            html.Div(className="ji-chart-body", children=corpo),
        ],
    )


def painel_card(
    *,
    titulo: str,
    dica_id: str,
    corpo_id: str,
    className: str = "ji-span-12",
    descricao: str = "",
) -> html.Div:
    """Card com o mesmo botão Ajuda dos gráficos, para painéis e tabelas."""
    from app.dicas_graficos import dica as dica_por_id

    ajuda = ajuda_grafico(dica_por_id(dica_id), etiqueta="Ajuda")
    return html.Div(
        className=f"ji-chart {className}",
        children=[
            html.Div(
                className="ji-chart-head",
                children=[
                    html.Div(
                        [
                            html.Div(
                                className="ji-chart-title-row",
                                children=[
                                    html.H2(titulo, className="ji-chart-title"),
                                    ajuda_grafico(dica_por_id(dica_id)),
                                ],
                            ),
                            html.P(descricao, className="ji-chart-desc") if descricao else None,
                        ]
                    ),
                    html.Div([ajuda], className="ji-chart-tools") if ajuda else None,
                ],
            ),
            html.Div(id=corpo_id, className="ji-chart-body ji-chart-body-pad"),
        ],
    )
