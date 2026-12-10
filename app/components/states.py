from __future__ import annotations

from dash import html


def skeleton_kpi() -> html.Div:
    return html.Div(
        className="ji-kpi",
        children=[
            html.Div(className="ji-skel", style={"width": "42%"}),
            html.Div(className="ji-skel ji-skel-lg"),
        ],
        **{"aria-busy": "true"},
    )


def estado(mensagem: str, erro: bool = False) -> html.Div:
    return html.Div(
        mensagem,
        className="ji-state is-error" if erro else "ji-state",
        role="status",
    )


def banner(mensagem: str, erro: bool = False) -> html.Div:
    return html.Div(
        mensagem,
        className="ji-banner is-error" if erro else "ji-banner",
        role="alert" if erro else "status",
    )
