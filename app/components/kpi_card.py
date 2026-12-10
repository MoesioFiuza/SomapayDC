from __future__ import annotations

from dash import html

from app.components import icons
from app.components.chart_card import ajuda_grafico
from app.components.states import skeleton_kpi

_ICONES = {
    "file": icons.file_stack,
    "building": icons.building,
    "cross": icons.cross,
    "shield": icons.shield,
    "map": icons.map_pin,
    "layout": icons.layout,
}


def kpi_card(
    *,
    kpi_id: str,
    titulo: str,
    valor: str = "—",
    alvo: float | None = None,
    kind: str = "int",
    complemento: str = "",
    dica: str | dict | None = "",
    icone: str = "layout",
    accent: str = "blue",
    carregando: bool = False,
    vazio: bool = False,
    erro: bool = False,
) -> html.Div:
    from app.dicas_graficos import kpi as dica_kpi

    dica = dica_kpi(kpi_id) or dica
    if carregando:
        return skeleton_kpi()
    if erro:
        valor, complemento, alvo = "—", "Falha ao consultar", None
    elif vazio:
        valor, complemento, alvo = "—", "Sem dados no recorte", None
    attrs = {
        "id": kpi_id,
        "className": "ji-kpi",
        "data-accent": accent,
    }
    valor_attrs = {"className": "ji-kpi-value ji-num", "id": f"{kpi_id}-val"}
    if alvo is not None and not erro and not vazio:
        valor_attrs["data-kpi-target"] = str(alvo)
        valor_attrs["data-kpi-kind"] = kind
    return html.Div(
        **attrs,
        children=[
            html.Div(
                className="ji-kpi-top",
                children=[
                    html.Div(
                        className="ji-kpi-title",
                        children=[
                            html.Span(_ICONES.get(icone, icons.layout)(), className="ji-kpi-ico"),
                            html.Span(titulo, className="ji-kpi-label"),
                        ],
                    ),
                    ajuda_grafico(dica, "Sobre o indicador"),
                ],
            ),
            html.Div(valor, **valor_attrs),
            html.Div(
                className="ji-progress",
                children=html.Div(
                    className="ji-progress-bar",
                    style={"width": f"{min(max(float(alvo), 0), 100):.1f}%"},
                ),
            )
            if kind == "pct" and alvo is not None and not erro and not vazio
            else None,
            html.Div(complemento, className="ji-kpi-hint") if complemento else None,
        ],
    )
