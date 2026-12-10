from __future__ import annotations

from dash import dash_table
from dash.dash_table.Format import Format, Group, Scheme

_FMT_INT = Format(scheme=Scheme.fixed, precision=0, group=Group.yes).group_delimiter(".").decimal_delimiter(",")
_FMT_DEC = Format(scheme=Scheme.fixed, precision=2, group=Group.yes).group_delimiter(".").decimal_delimiter(",")
_FMT_PCT = Format(scheme=Scheme.fixed, precision=1, group=Group.yes).group_delimiter(".").decimal_delimiter(",")


def tabela_analitica(
    linhas: list[dict],
    colunas: list[dict],
    tabela_id: str,
    pagina: int = 12,
    numericas: list[str] | None = None,
    percentuais: list[str] | None = None,
    decimais: list[str] | None = None,
    selecionavel: bool = False,
):
    percentuais = set(percentuais or [])
    decimais = set(decimais or [])
    if numericas is None:
        numericas = []
        if linhas:
            for chave, valor in linhas[0].items():
                if isinstance(valor, (int, float)) and not isinstance(valor, bool):
                    numericas.append(chave)
    numericas = set(numericas) | percentuais | decimais
    cols = []
    for col in colunas:
        item = dict(col)
        cid = item.get("id")
        if cid in percentuais:
            item["type"] = "numeric"
            item["format"] = _FMT_PCT
        elif cid in decimais:
            item["type"] = "numeric"
            item["format"] = _FMT_DEC
        elif cid in numericas:
            item["type"] = "numeric"
            item["format"] = _FMT_INT
        cols.append(item)
    alinhamento = [
        {"if": {"column_id": c["id"]}, "textAlign": "right" if c["id"] in numericas else "left"}
        for c in cols
        if c.get("id")
    ]
    return dash_table.DataTable(
        id=tabela_id,
        data=linhas,
        columns=cols,
        sort_action="native",
        filter_action="native",
        page_action="native",
        page_size=pagina,
        row_selectable="multi" if selecionavel else False,
        style_table={"overflowX": "auto", "minWidth": "100%"},
        style_cell={
            "fontFamily": "Inter, Segoe UI, sans-serif",
            "fontSize": "13px",
            "padding": "8px 10px",
            "backgroundColor": "var(--ji-surface)",
            "color": "var(--ji-text)",
            "border": "1px solid var(--ji-border)",
            "textAlign": "left",
        },
        style_cell_conditional=alinhamento,
        style_header={"fontWeight": "650", "backgroundColor": "var(--ji-elevated)", "textAlign": "left"},
        css=[{"selector": ".dash-spreadsheet", "rule": "max-width: 100%;"}],
    )
