from __future__ import annotations

from dash import html

from app.components.chart_card import ajuda_grafico
from app.dicas_graficos import HHI, dica as dica_g
from jusbr_analises.indices import ROTULO_STATUS
from jusbr_analises.viz.tema import COR_SEM_REGISTRO, CORES_POR_SLUG


def _fmt(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def ranking_institucional(linhas: list[dict], modo: str = "volume") -> html.Div:
    total = sum(int(r.get("n") or 0) for r in linhas)
    ordenado = sorted(linhas, key=lambda r: int(r.get("n") or 0), reverse=True)
    itens = []
    pos = 0
    for row in ordenado:
        n = int(row.get("n") or 0)
        slug = row.get("slug") or ""
        nome = row.get("banco_curto") or slug
        pos += 1
        part = (n / total) if total else 0
        largura = 100 * (n / total) if total and n else 0
        status = row.get("status_inst") or ("com_registros" if n else "sem_coleta")
        cor = CORES_POR_SLUG.get(slug, COR_SEM_REGISTRO) if n else COR_SEM_REGISTRO
        valor = _fmt(n) if modo != "pct" else f"{100 * part:.1f}%".replace(".", ",")
        itens.append(
            html.Button(
                [
                    html.Span(f"{pos:02d}", className="ji-rank-pos ji-num"),
                    html.Span(nome, className="ji-rank-nome"),
                    html.Span(valor, className="ji-rank-val ji-num"),
                    html.Div(
                        className="ji-rank-track",
                        children=html.Div(className="ji-rank-fill", style={"width": f"{largura:.2f}%", "background": cor}),
                    ),
                    html.Span(ROTULO_STATUS.get(status, status), className="ji-rank-zero") if status != "com_registros" else None,
                ],
                id={"tipo": "rank-inst", "slug": slug},
                n_clicks=0,
                className="ji-rank-row" + ("" if n > 0 else " is-empty"),
                type="button",
                title="Filtrar por esta instituição",
            )
        )
    return html.Div(itens, className="ji-rank-list")


def bloco_cr(cr3: dict, cr5: dict, hhi: dict | None = None) -> html.Div:
    itens = [_card_cr("CR3", cr3), _card_cr("CR5", cr5)]
    if hhi:
        pct = None if hhi.get("hhi") is None else min(1.0, float(hhi["hhi"]) / 10_000)
        itens.append(
            _card_cr(
                "HHI",
                {
                    "k": None,
                    "pct": pct,
                    "nomes": [],
                    "volume": hhi.get("hhi") or 0,
                    "total": 10_000,
                    "aviso": hhi.get("aviso")
                    or "HHI (Índice de Herfindahl-Hirschman): soma dos quadrados das participações (0–10.000). Não é classificação de mercado.",
                },
                formato="hhi",
            )
        )
    return html.Div(itens, className="ji-cr")


def _card_cr(nome: str, dados: dict, formato: str = "pct") -> html.Div:
    if formato == "hhi":
        texto = "—" if dados.get("volume") in (None, 0) and dados.get("aviso") else f"{float(dados.get('volume') or 0):,.0f}".replace(",", ".")
        if dados.get("pct") is None and dados.get("aviso"):
            texto = "—"
    else:
        pct = dados.get("pct")
        texto = "—" if pct is None else f"{100 * pct:.1f}%".replace(".", ",")
    nomes = ", ".join(dados.get("nomes") or []) or ""
    ajuda = dica_g("inst-cr")
    if nome == "HHI":
        ajuda = {
            "mostra": "HHI das ocorrências processuais entre as instituições do recorte.",
            "ler": dados.get("aviso")
            or "Perto de 0 = volume diluído; perto de 10.000 = uma instituição concentra quase tudo. Não é classificação de mercado bancário nem risco jurídico.",
            "porque": "Um número resume a concentração de toda a distribuição, não só das 3 ou 5 maiores.",
            "siglas": [HHI],
        }
    elif nome in ("CR3", "CR5"):
        k = dados.get("k") or (3 if nome == "CR3" else 5)
        ajuda = {
            "mostra": f"Soma das ocorrências das {k} instituições com mais volume, dividida pelo total do recorte.",
            "ler": "CR alto = poucas instituições respondem por quase todas as linhas da capa. Os nomes abaixo do número são essas instituições. Não mede mercado nem risco jurídico.",
            "porque": "Um percentual executivo acompanha o ranking sem repetir a lista inteira.",
            "siglas": [
                (nome, f"Concentration ratio das {k} maiores instituições do recorte."),
            ],
        }
    barra = 0 if dados.get("pct") is None else min(100, 100 * dados["pct"])
    return html.Div(
        className="ji-cr-card",
        children=[
            html.Div(
                className="ji-chart-title-row",
                children=[html.Div(nome, className="ji-cr-kicker"), ajuda_grafico(ajuda)],
            ),
            html.Div(texto, className="ji-cr-pct ji-num"),
            html.Div(className="ji-progress", children=html.Div(className="ji-progress-bar", style={"width": f"{barra:.1f}%"})),
            html.Div(nomes, className="ji-cr-nomes") if nomes else None,
        ],
    )
