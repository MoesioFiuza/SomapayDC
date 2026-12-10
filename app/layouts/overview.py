from __future__ import annotations

import json
from datetime import date

import pandas as pd
from dash import ALL, Dash, Input, Output, State, ctx, dcc, html
from dash.exceptions import PreventUpdate

from app.components.chart_card import GRAPH_CONFIG, ajuda_grafico, chart_card
from app.components.kpi_card import kpi_card
from app.components.page_header import page_header
from app.components.ranking import bloco_cr, ranking_institucional
from app.components.states import banner
from app.filtros import VAZIO, chips, novo, remover
from app.identity import CONSIGNADO
from jusbr_analises import CapaAnalise
from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.concentracao import concentracao_cr, hhi
from jusbr_analises.metricas import CONTRATOS
from jusbr_analises.viz.figuras import (
    barras_assunto,
    barras_uf,
    figura_vazia,
    heatmap_banco_uf,
    linhas_tempo,
    mapa_brasil_uf,
)

_CAPA = CapaAnalise()
_SLUG_POR_CURTO = {v: k for k, v in CURTO_POR_SLUG.items()}


def _fmt(n) -> str:
    try:
        return f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def _pct(valor) -> str:
    if valor is None:
        return "—"
    return f"{100 * float(valor):.1f}%".replace(".", ",")


def _records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    return json.loads(df.to_json(orient="records"))


def _pacote(filtros: dict, dados) -> dict:
    geracao = (filtros or {}).get("geracao")
    return {"geracao": int(geracao) if geracao is not None else 0, "dados": dados}


def _atual(pkt, filtros) -> bool:
    if not pkt or not isinstance(pkt, dict):
        return False
    if not filtros:
        return True
    return int(pkt.get("geracao", -1)) == int(filtros.get("geracao", 0))


def _anos_intervalo(registros: list, preset: str, ano_ini, ano_fim) -> tuple[int | None, int | None]:
    if not registros:
        return None, None
    anos = [int(r["ano_ok"]) for r in registros]
    minimo, maximo = min(anos), max(anos)
    hoje = date.today().year
    if preset == "3":
        return max(minimo, hoje - 2), maximo
    if preset == "5":
        return max(minimo, hoje - 4), maximo
    if preset == "10":
        return max(minimo, hoje - 9), maximo
    if preset == "custom" and ano_ini and ano_fim:
        return int(ano_ini), int(ano_fim)
    return minimo, maximo


def opcoes_assunto() -> list[dict]:
    try:
        df = _CAPA.assuntos(limite=40)
    except Exception:
        return []
    if df.empty or "assunto_folha" not in df.columns:
        return []
    folhas = (
        df.dropna(subset=["assunto_folha"])
        .groupby("assunto_folha", as_index=False)["n"]
        .sum()
        .sort_values("n", ascending=False)
    )
    opcoes = []
    vistos: set[str] = set()
    if (folhas["assunto_folha"] == CONSIGNADO).any():
        n = int(folhas.loc[folhas["assunto_folha"] == CONSIGNADO, "n"].iloc[0])
        opcoes.append({"label": f"Empréstimo consignado  ·  {_fmt(n)}", "value": CONSIGNADO})
        vistos.add(CONSIGNADO)
    for _, row in folhas.iterrows():
        nome = row["assunto_folha"]
        if nome in vistos:
            continue
        vistos.add(nome)
        opcoes.append({"label": f"{nome}  ·  {_fmt(row['n'])}", "value": nome})
    return opcoes


def _chips_ui(estado: dict):
    itens = []
    for item in chips(estado):
        itens.append(
            html.Button(
                [item["rotulo"], html.Span(" ×", className="ji-chip-x")],
                id={"tipo": "chip", "campo": item["tipo"], "valor": str(item["valor"])},
                n_clicks=0,
                className="ji-chip is-active",
                type="button",
            )
        )
    return itens


def _rotulo_recorte(estado: dict) -> str:
    n = len(chips(estado))
    if n == 0:
        return ""
    return f"Recorte ativo: {n} filtro(s)"


def _kpis_esqueleto() -> tuple[list, list]:
    panorama = [
        kpi_card(kpi_id="kpi-proc", titulo="Processos únicos", icone="file", accent="blue", carregando=True),
        kpi_card(kpi_id="kpi-vinc", titulo="Ocorrências processuais", icone="building", accent="cyan", carregando=True),
        kpi_card(kpi_id="kpi-mult", titulo="Processos em múltiplas instituições", icone="cross", accent="purple", carregando=True),
        kpi_card(kpi_id="kpi-inst", titulo="Instituições com registros", icone="shield", accent="green", carregando=True),
    ]
    cons = [
        kpi_card(kpi_id="kpi-cons-p", titulo="Processos únicos", icone="file", accent="amber", carregando=True),
        kpi_card(kpi_id="kpi-cons-v", titulo="Ocorrências de crédito consignado", icone="layout", accent="amber", carregando=True),
        kpi_card(kpi_id="kpi-part", titulo="Participação do consignado", icone="layout", accent="cyan", carregando=True),
    ]
    return panorama, cons


def layout_visao_geral() -> html.Div:
    panorama, cons = _kpis_esqueleto()
    return html.Div(
        [
            page_header(None, titulo="Visão geral", lede=""),
            html.Button("Investigar processos", id={"tipo": "ir-proc", "src": "visao"}, n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
            html.Div(
                id="visao-grid",
                className="ji-grid",
                children=[
                    html.Div(id="aviso-visao", className="ji-span-12"),
                    html.Div("Panorama processual", className="ji-span-12 ji-group-title"),
                    html.Div(
                        className="ji-span-12",
                        children=dcc.Loading(
                            html.Div(id="kpis-panorama", className="ji-kpis-primary", children=panorama),
                            type="dot",
                            color="#2563EB",
                        ),
                    ),
                    html.Div("Crédito consignado", className="ji-span-12 ji-group-title"),
                    html.Div(
                        className="ji-span-12",
                        children=dcc.Loading(
                            html.Div(id="kpis-consignado", className="ji-kpis-consignado", children=cons),
                            type="dot",
                            color="#2563EB",
                        ),
                    ),
                    chart_card(
                        titulo="Ranking institucional",
                        descricao="Clique para filtrar. Participação = ocorrências da instituição / ocorrências do recorte.",
                        dica={
                            "mostra": "Instituições da capa ordenadas por ocorrências processuais ou pela participação no recorte. Banrisul aparece com zero quando não há coleta conhecida.",
                            "ler": "Quem concentra o volume monitorado neste recorte. Não é participação de mercado nem ranking de risco. A participação usa ocorrências da instituição / ocorrências do recorte.",
                            "porque": "Com poucas instituições, a lista ranqueada com barras relativas compara magnitudes sem distorcer fatias. Um gráfico de pizza falharia com instituição sem coleta e sugeriria um ‘todo’ de mercado que esta capa não representa.",
                            "siglas": [
                                ("CNJ", "Conselho Nacional de Justiça. O número CNJ é o identificador único do processo no padrão nacional."),
                                ("Ocorrência", "Linha instituição + processo na capa. O mesmo CNJ em duas instituições conta duas ocorrências."),
                            ],
                        },
                        graph_id="ranking-exec",
                        className="ji-span-8",
                        controles=[
                            html.Button("Volume", id="rank-vol", n_clicks=0, className="ji-chip is-active", type="button"),
                            html.Button("Participação", id="rank-pct", n_clicks=0, className="ji-chip", type="button"),
                        ],
                        corpo=dcc.Loading(html.Div(id="ranking-executivo", className="ji-rank-wrap"), type="dot"),
                    ),
                    html.Div(
                        className="ji-chart ji-span-4",
                        children=[
                            html.Div(
                                className="ji-chart-head",
                                children=[
                                    html.Div(
                                        [
                                            html.Div(
                                                className="ji-chart-title-row",
                                                children=[
                                                    html.H2("Concentração institucional", className="ji-chart-title"),
                                                    ajuda_grafico(
                                                        {
                                                            "mostra": "Três medidas de concentração do volume da capa entre as instituições do recorte: CR3, CR5 e HHI.",
                                                            "ler": "CR alto = poucas instituições respondem por quase todas as ocorrências. HHI alto (perto de 10.000) = volume ainda mais concentrado; HHI baixo (perto de 0) = volume diluído. Não é concentração do mercado bancário brasileiro nem risco jurídico.",
                                                            "porque": "Três números executivos resumem concentração sem repetir o ranking ao lado.",
                                                            "siglas": [
                                                                ("CR3", "Concentration ratio das 3 maiores: soma das ocorrências das três instituições com mais volume, dividida pelo total do recorte."),
                                                                ("CR5", "O mesmo para as cinco instituições com mais volume."),
                                                                ("HHI", "Índice de Herfindahl-Hirschman. Soma dos quadrados das participações de cada instituição (escala 0–10.000). Ex.: se uma instituição tiver 100% do volume, HHI = 10.000; se dez tiverem 10% cada, HHI = 1.000."),
                                                            ],
                                                        }
                                                    ),
                                                ],
                                            ),
                                            html.P("CR3, CR5 e HHI sobre ocorrências processuais do recorte.", className="ji-chart-desc"),
                                        ]
                                    )
                                ],
                            ),
                            dcc.Loading(html.Div(id="bloco-cr", className="ji-chart-body"), type="dot"),
                        ],
                    ),
                    chart_card(
                        titulo="Mapa do Brasil",
                        descricao="UF estadual na capa. Clique para filtrar. Federal sem UF fica de fora.",
                        dica={
                            "mostra": "Ocorrências com UF estadual preenchida na capa. Justiça federal sem UF não entra e não é inferida.",
                            "ler": "Onde os registros monitorados se concentram no território. Cor mais intensa é mais volume na capa, não taxa por habitante nem litigiosidade nacional. Clique aplica o filtro de UF.",
                            "porque": "O mapa coroplético preserva vizinhança e o recorte geográfico brasileiro. O modo Ranking existe porque UFs de baixo volume somem na escala de cor; barras horizontais tornam esses estados comparáveis.",
                            "siglas": [
                                ("UF", "Unidade Federativa: o estado (SP, RJ, MG…). Justiça federal muitas vezes não informa UF na capa; isso não é erro e não é preenchido por inferência."),
                            ],
                        },
                        graph_id="graf-mapa",
                        className="ji-span-8",
                        controles=[
                            html.Button("Mapa", id="geo-mapa", n_clicks=0, className="ji-chip is-active", type="button"),
                            html.Button("Ranking", id="geo-rank", n_clicks=0, className="ji-chip", type="button"),
                            html.Button("Limpar UFs", id="btn-limpar-uf", n_clicks=0, className="ji-chip", type="button"),
                        ],
                        corpo=html.Div(
                            [
                                html.Div(
                                    id="wrap-mapa",
                                    children=dcc.Graph(
                                        id="graf-mapa",
                                        config=GRAPH_CONFIG,
                                        style={"height": "100%", "minHeight": "420px"},
                                    ),
                                ),
                                html.Div(
                                    id="wrap-ufs",
                                    style={"display": "none"},
                                    children=dcc.Graph(
                                        id="graf-ufs",
                                        config=GRAPH_CONFIG,
                                        style={"height": "100%", "minHeight": "420px"},
                                    ),
                                ),
                            ]
                        ),
                    ),
                    html.Div(
                        className="ji-span-4 ji-stack",
                        children=[
                            dcc.Loading(html.Div(id="kpi-geo", className="ji-geo-side"), type="dot"),
                            html.P("Ocorrências com UF preenchida. Sem inferência de estado federal.", className="ji-meta"),
                        ],
                    ),
                    chart_card(
                        titulo="Principais assuntos",
                        descricao="Clique para filtrar. A % usa o total de assuntos do recorte, não só as barras visíveis.",
                        dica={
                            "mostra": "Os N assuntos com mais ocorrências no recorte. A participação percentual usa o total de assuntos do recorte, não a soma das barras visíveis.",
                            "ler": "Quais temas predominam na capa. Clique filtra o assunto. Reduzir 20 → 8 corta só o que aparece; o denominador da % permanece o universo do recorte.",
                            "porque": "Barras horizontais acomodam os nomes longos da TPU e comparam volumes. Um pizza ou um 100% empilhado sugeriria que o Top N soma o recorte inteiro, o que não é verdade.",
                            "siglas": [
                                ("TPU", "Tabela Processual Unificada do CNJ: códigos oficiais de assunto e classe processual que aparecem na capa (ex.: 11806 = empréstimo consignado)."),
                                ("Top N", "Só as N categorias com mais volume. A % continua usando o total do recorte, não a soma dessas N barras."),
                            ],
                        },
                        graph_id="graf-assuntos",
                        className="ji-span-12 ji-chart-tight",
                        controles=[
                            html.Button("8", id="ass-8", n_clicks=0, className="ji-chip", type="button"),
                            html.Button("12", id="ass-12", n_clicks=0, className="ji-chip is-active", type="button"),
                            html.Button("20", id="ass-20", n_clicks=0, className="ji-chip", type="button"),
                        ],
                    ),
                    chart_card(
                        titulo="Ajuizamentos por ano",
                        descricao="3/5/10 anos só neste gráfico. O ajuizamento da barra superior recorta a dashboard.",
                        dica={
                            "mostra": "Quantidade de ajuizamentos por ano civil na capa. Os botões 3, 5 e 10 anos alteram só a janela deste gráfico. O filtro global de ajuizamento (barra superior) recorta toda a dashboard.",
                            "ler": "O ritmo de entrada dos processos monitorados. Não é crescimento comprovado da litigiosidade nacional nem histórico de coletas. Data de ajuizamento ≠ data de coleta.",
                            "porque": "Série anual é o formato natural para tendência e rupturas no tempo. Janelas curtas evitam comprimir décadas numa tela; o modo Histórico existe para quem precisa da série longa.",
                            "siglas": [
                                ("Ajuizamento", "Data em que o processo foi proposto na Justiça, na capa. Não é a data em que o registro foi coletado."),
                            ],
                        },
                        graph_id="graf-tempo",
                        className="ji-span-12",
                        zoom=True,
                        controles=[
                            html.Button("3 anos", id="tempo-3", n_clicks=0, className="ji-chip", type="button"),
                            html.Button("5 anos", id="tempo-5", n_clicks=0, className="ji-chip is-active", type="button"),
                            html.Button("10 anos", id="tempo-10", n_clicks=0, className="ji-chip", type="button"),
                            html.Button("Histórico", id="tempo-all", n_clicks=0, className="ji-chip", type="button"),
                            dcc.Input(id="ano-ini", type="number", placeholder="De", className="ano-campo"),
                            dcc.Input(id="ano-fim", type="number", placeholder="Até", className="ano-campo"),
                            dcc.Store(id="store-tempo-preset", data="5"),
                        ],
                    ),
                    chart_card(
                        titulo="Instituição × UF",
                        descricao="Célula filtra instituição e UF. Linear/log muda só a cor.",
                        dica={
                            "mostra": "Ocorrências processuais em cada combinação instituição × UF estadual. Linear e logarítmica mudam só a escala de cor; o número no hover é o mesmo.",
                            "ler": "Onde cada instituição aparece com mais registros na capa. Clique filtra instituição e UF juntos. A escala log revela estados menores ofuscados por SP e similares. Sem UF federal inferida.",
                            "porque": "O heatmap compacta duas dimensões categóricas numa grade. Barras agrupadas estouram com 8 instituições × dezenas de UFs e dificultam achar a célula de interesse.",
                            "siglas": [
                                ("UF", "Unidade Federativa (estado). Sem UF preenchida o registro não entra nesta grade."),
                                ("Heatmap", "Mapa de calor: cada célula é uma combinação; a cor indica o volume."),
                            ],
                        },
                        graph_id="graf-heatmap",
                        className="ji-span-12",
                        controles=[
                            html.Button("Linear", id="heat-lin", n_clicks=0, className="ji-chip is-active", type="button"),
                            html.Button("Logarítmica", id="heat-log", n_clicks=0, className="ji-chip", type="button"),
                            html.Span(id="heat-escala-label", className="ji-meta", children="Escala linear"),
                            dcc.Store(id="store-heat-escala", data="linear"),
                        ],
                    ),
                ],
            ),
        ]
    )


def _montar_panorama(q) -> list:
    return [
        kpi_card(
            kpi_id="kpi-proc",
            titulo="Processos únicos",
            valor=_fmt(q["cnj_unicos"]),
            alvo=int(q["cnj_unicos"]),
            dica=CONTRATOS["cnj_unicos"].descricao,
            icone="file",
            accent="blue",
        ),
        kpi_card(
            kpi_id="kpi-vinc",
            titulo="Ocorrências processuais",
            valor=_fmt(q["ocorrencias"]),
            alvo=int(q["ocorrencias"]),
            dica=CONTRATOS["ocorrencias"].descricao,
            icone="building",
            accent="cyan",
        ),
        kpi_card(
            kpi_id="kpi-mult",
            titulo="Processos em múltiplas instituições",
            valor=_fmt(q["compartilhados"]),
            alvo=int(q["compartilhados"]),
            dica=CONTRATOS["compartilhados"].descricao,
            icone="cross",
            accent="purple",
        ),
        kpi_card(
            kpi_id="kpi-inst",
            titulo="Instituições com registros",
            valor=_fmt(q["inst_recorte"]),
            alvo=int(q["inst_recorte"]),
            complemento=f"{_fmt(q['inst_cadastradas'])} no cadastro (não segue o recorte)",
            dica=CONTRATOS["inst_recorte"].descricao + " O cadastro (8) e a existência de coleta na base completa não mudam com filtros.",
            icone="shield",
            accent="green",
        ),
    ]


def _montar_consignado(q, recorte) -> list:
    trivial = CapaAnalise.recorte_consignado_trivial(recorte)
    cards = [
        kpi_card(
            kpi_id="kpi-cons-p",
            titulo="Processos únicos",
            valor=_fmt(q["cnj_consignado"]),
            alvo=int(q["cnj_consignado"]),
            dica=CONTRATOS["consignado_unicos"].descricao,
            icone="file",
            accent="amber",
        ),
        kpi_card(
            kpi_id="kpi-cons-v",
            titulo="Ocorrências de crédito consignado",
            valor=_fmt(q["ocorrencias_consignado"]),
            alvo=int(q["ocorrencias_consignado"]),
            dica=CONTRATOS["consignado_ocorrencias"].descricao,
            icone="layout",
            accent="amber",
        ),
    ]
    if trivial:
        cards.append(
            kpi_card(
                kpi_id="kpi-part",
                titulo="Participação do consignado",
                valor="—",
                complemento="Oculta: o recorte já é o próprio critério de consignado.",
                dica=CONTRATOS["consignado_part_ocorrencias"].descricao,
                icone="layout",
                accent="cyan",
            )
        )
    else:
        pct = q["part_consignado_ocorrencias"]
        cards.append(
            kpi_card(
                kpi_id="kpi-part",
                titulo="Participação do consignado",
                valor=_pct(pct),
                alvo=None if pct is None else round(100 * float(pct), 1),
                kind="pct",
                dica=CONTRATOS["consignado_part_ocorrencias"].descricao,
                icone="layout",
                accent="cyan",
            )
        )
    return cards


def _geo_side(q) -> html.Div:
    ocorr = int(q["ocorrencias"] or 0)
    com = int(q["com_uf"] or 0)
    part = (com / ocorr) if ocorr else None
    return html.Div(
        className="ji-kpi",
        children=[
            html.Div("Cobertura geográfica", className="ji-kpi-label"),
            html.Div(_fmt(com), className="ji-kpi-value ji-num", **{"data-kpi-target": str(com), "data-kpi-kind": "int"}),
            html.Div(
                f"{_pct(part)} das ocorrências do recorte têm UF estadual" if part is not None else "Sem ocorrências no recorte",
                className="ji-kpi-hint",
            ),
            html.P(
                "Exceção: instituições no cadastro e instituições com coleta na base completa não usam este recorte.",
                className="ji-meta",
            ),
        ],
    )


def registrar(app: Dash) -> None:
    @app.callback(
        Output("store-filtros", "data"),
        Input("filtro-inst", "value"),
        Input("filtro-uf", "value"),
        Input("filtro-assunto", "value"),
        Input("filtro-ramo", "value"),
        Input("ajuiz-ini", "value"),
        Input("ajuiz-fim", "value"),
        Input("btn-todos", "n_clicks"),
        Input("btn-consignado", "n_clicks"),
        Input("btn-limpar", "n_clicks"),
        Input("btn-limpar-uf", "n_clicks"),
        Input("graf-mapa", "clickData"),
        Input("graf-ufs", "clickData"),
        Input("graf-assuntos", "clickData"),
        Input("graf-heatmap", "clickData"),
        Input({"tipo": "rank-inst", "slug": ALL}, "n_clicks"),
        Input({"tipo": "chip", "campo": ALL, "valor": ALL}, "n_clicks"),
        State("store-filtros", "data"),
        prevent_initial_call=True,
    )
    def _atualizar_filtros(
        inst, uf, assunto, ramo, ajuiz_ini, ajuiz_fim,
        _todos, _cons, _limpar, _limpar_uf,
        click_mapa, click_ufs, click_ass, click_heat, _rank, _chips, estado,
    ):
        estado = {**VAZIO, **(estado or {})}
        trig = ctx.triggered_id
        if trig is None:
            raise PreventUpdate
        disparo = (ctx.triggered or [{}])[0]
        if isinstance(trig, dict) and disparo.get("value") in (None, 0, [], {}):
            raise PreventUpdate

        if trig == "btn-limpar":
            return novo(VAZIO)
        if trig == "btn-todos":
            return novo({**estado, "assuntos": [], "consignado": False})
        if trig == "btn-consignado":
            return novo({**estado, "consignado": True, "assuntos": []})
        if trig == "btn-limpar-uf":
            return novo({**estado, "ufs": []})

        if isinstance(trig, dict) and trig.get("tipo") == "chip":
            valor = trig.get("valor")
            campo = trig.get("campo")
            if campo == "consignado":
                return remover(estado, "consignado", True)
            if campo == "ajuiz":
                return remover(estado, "ajuiz", None)
            return remover(estado, campo, valor)

        if isinstance(trig, dict) and trig.get("tipo") == "rank-inst":
            slug = trig.get("slug")
            atuais = list(estado.get("instituicoes") or [])
            if slug in atuais:
                atuais = [s for s in atuais if s != slug]
            else:
                atuais.append(slug)
            return novo({**estado, "instituicoes": atuais})

        if trig in ("graf-mapa", "graf-ufs"):
            clique = click_mapa if trig == "graf-mapa" else click_ufs
            if not clique:
                raise PreventUpdate
            pt = (clique.get("points") or [{}])[0]
            uf_click = pt.get("location") or pt.get("y")
            if not uf_click and isinstance(pt.get("customdata"), list):
                uf_click = pt["customdata"][0]
            if not uf_click:
                raise PreventUpdate
            atuais = list(estado.get("ufs") or [])
            uf_click = str(uf_click)
            if uf_click in atuais:
                atuais = [u for u in atuais if u != uf_click]
            else:
                atuais.append(uf_click)
            return novo({**estado, "ufs": atuais})

        if trig == "graf-assuntos" and click_ass:
            folha = (click_ass.get("points") or [{}])[0].get("y")
            if not folha:
                raise PreventUpdate
            atuais = list(estado.get("assuntos") or [])
            if folha in atuais:
                atuais = [a for a in atuais if a != folha]
            else:
                atuais = [folha]
            return novo({**estado, "assuntos": atuais})

        if trig == "graf-heatmap" and click_heat:
            pt = (click_heat.get("points") or [{}])[0]
            uf_c = pt.get("x")
            curto = pt.get("y")
            slug = _SLUG_POR_CURTO.get(curto)
            patch = dict(estado)
            if uf_c:
                ufs = list(estado.get("ufs") or [])
                uf_c = str(uf_c)
                patch["ufs"] = [u for u in ufs if u != uf_c] if uf_c in ufs else ufs + [uf_c]
            if slug:
                insts = list(estado.get("instituicoes") or [])
                patch["instituicoes"] = [s for s in insts if s != slug] if slug in insts else insts + [slug]
            return novo(patch)

        proposto = novo(
            {
                **estado,
                "instituicoes": inst or [],
                "ufs": uf or [],
                "assuntos": assunto or [],
                "ramos": ramo or [],
                "ajuiz_ini": ajuiz_ini,
                "ajuiz_fim": ajuiz_fim,
            }
        )
        chaves = ("instituicoes", "ufs", "assuntos", "ramos", "ajuiz_ini", "ajuiz_fim")
        if all((proposto.get(k) or None) == (estado.get(k) or None) for k in chaves):
            raise PreventUpdate
        return proposto

    @app.callback(
        Output("filtro-inst", "value"),
        Output("filtro-uf", "value"),
        Output("filtro-assunto", "value"),
        Output("filtro-ramo", "value"),
        Output("ajuiz-ini", "value"),
        Output("ajuiz-fim", "value"),
        Output("btn-todos", "className"),
        Output("btn-consignado", "className"),
        Output("filtro-chips", "children"),
        Output("recorte-ativo", "children"),
        Input("store-filtros", "data"),
    )
    def _sincronizar(estado):
        estado = {**VAZIO, **(estado or {})}
        cons = bool(estado.get("consignado"))
        return (
            estado.get("instituicoes") or [],
            estado.get("ufs") or [],
            estado.get("assuntos") or [],
            estado.get("ramos") or [],
            estado.get("ajuiz_ini"),
            estado.get("ajuiz_fim"),
            "ji-btn ji-btn-ghost" if cons else "ji-btn is-active",
            "ji-btn is-active" if cons else "ji-btn ji-btn-ghost",
            _chips_ui(estado),
            _rotulo_recorte(estado),
        )

    @app.callback(
        Output("store-tempo-preset", "data"),
        Output("tempo-3", "className"),
        Output("tempo-5", "className"),
        Output("tempo-10", "className"),
        Output("tempo-all", "className"),
        Input("tempo-3", "n_clicks"),
        Input("tempo-5", "n_clicks"),
        Input("tempo-10", "n_clicks"),
        Input("tempo-all", "n_clicks"),
        Input("ano-ini", "value"),
        Input("ano-fim", "value"),
    )
    def _preset_tempo(_a, _b, _c, _d, ini, fim):
        trig = ctx.triggered_id
        chips_cls = ["ji-chip"] * 4
        if trig in ("ano-ini", "ano-fim") and ini and fim:
            return "custom", *chips_cls
        mapa = {"tempo-3": "3", "tempo-5": "5", "tempo-10": "10", "tempo-all": "all"}
        preset = mapa.get(trig, "5")
        idx = {"3": 0, "5": 1, "10": 2, "all": 3}.get(preset, 1)
        chips_cls[idx] = "ji-chip is-active"
        return preset, *chips_cls

    @app.callback(
        Output("store-heat-escala", "data"),
        Output("heat-lin", "className"),
        Output("heat-log", "className"),
        Output("heat-escala-label", "children"),
        Input("heat-lin", "n_clicks"),
        Input("heat-log", "n_clicks"),
    )
    def _escala(_a, _b):
        if ctx.triggered_id == "heat-log":
            return "log", "ji-chip", "ji-chip is-active", "Escala logarítmica (cor); valores do hover inalterados"
        return "linear", "ji-chip is-active", "ji-chip", "Escala linear"

    @app.callback(
        Output("store-rank-modo", "data"),
        Output("rank-vol", "className"),
        Output("rank-pct", "className"),
        Input("rank-vol", "n_clicks"),
        Input("rank-pct", "n_clicks"),
    )
    def _modo_rank(_a, _b):
        if ctx.triggered_id == "rank-pct":
            return "pct", "ji-chip", "ji-chip is-active"
        return "volume", "ji-chip is-active", "ji-chip"

    @app.callback(
        Output("store-geo-view", "data"),
        Output("geo-mapa", "className"),
        Output("geo-rank", "className"),
        Output("wrap-mapa", "style"),
        Output("wrap-ufs", "style"),
        Input("geo-mapa", "n_clicks"),
        Input("geo-rank", "n_clicks"),
    )
    def _geo_view(_a, _b):
        if ctx.triggered_id == "geo-rank":
            return "rank", "ji-chip", "ji-chip is-active", {"display": "none"}, {"display": "block"}
        return "mapa", "ji-chip is-active", "ji-chip", {"display": "block"}, {"display": "none"}

    @app.callback(
        Output("store-assunto-n", "data"),
        Output("ass-8", "className"),
        Output("ass-12", "className"),
        Output("ass-20", "className"),
        Input("ass-8", "n_clicks"),
        Input("ass-12", "n_clicks"),
        Input("ass-20", "n_clicks"),
    )
    def _assunto_n(_a, _b, _c):
        mapa = {"ass-8": 8, "ass-12": 12, "ass-20": 20}
        n = mapa.get(ctx.triggered_id, 12)
        cls = ["ji-chip"] * 3
        cls[{8: 0, 12: 1, 20: 2}[n]] = "ji-chip is-active"
        return n, *cls

    @app.callback(
        Output("aviso-visao", "children"),
        Output("kpis-panorama", "children"),
        Output("kpis-consignado", "children"),
        Output("kpi-geo", "children"),
        Output("store-kpis", "data"),
        Input("store-filtros", "data"),
        Input("store-pagina", "data"),
    )
    def _qualidade(filtros, pagina):
        if (pagina or "visao-geral") != "visao-geral":
            raise PreventUpdate
        recorte = {**VAZIO, **(filtros or {})}
        try:
            qdf = _CAPA.qualidade(recorte=recorte)
        except Exception:
            err = banner("Consulta indisponível. Verifique APP_ENV=development e o PostgreSQL local.", erro=True)
            p, c = _kpis_esqueleto()
            return err, p, c, None, _pacote(recorte, None)
        if qdf.empty:
            vazio = [kpi_card(kpi_id=f"kpi-v{i}", titulo="—", vazio=True) for i in range(4)]
            return banner("Nenhuma ocorrência neste recorte."), vazio, vazio[:3], None, _pacote(recorte, {})
        q = qdf.iloc[0]
        return None, _montar_panorama(q), _montar_consignado(q, recorte), _geo_side(q), _pacote(recorte, q.to_dict())

    @app.callback(Output("store-ranking", "data"), Input("store-filtros", "data"), Input("store-pagina", "data"))
    def _ranking(filtros, pagina):
        if (pagina or "visao-geral") != "visao-geral":
            raise PreventUpdate
        recorte = {**VAZIO, **(filtros or {})}
        try:
            bancos = _CAPA.bancos(recorte=recorte)
        except Exception:
            return _pacote(recorte, [])
        cols = [c for c in ("slug", "banco_curto", "n", "status_inst", "n_coleta") if c in bancos.columns]
        return _pacote(recorte, _records(bancos[cols] if cols else bancos))

    @app.callback(Output("store-banco-uf", "data"), Input("store-filtros", "data"), Input("store-pagina", "data"))
    def _banco_uf(filtros, pagina):
        if (pagina or "visao-geral") != "visao-geral":
            raise PreventUpdate
        recorte = {**VAZIO, **(filtros or {})}
        try:
            df = _CAPA.banco_uf(recorte=recorte)
        except Exception:
            return _pacote(recorte, [])
        cols = [c for c in ("slug", "banco_curto", "uf", "n", "ramo") if c in df.columns]
        return _pacote(recorte, _records(df[cols] if cols else df))

    @app.callback(Output("store-assuntos", "data"), Input("store-filtros", "data"), Input("store-pagina", "data"))
    def _assuntos(filtros, pagina):
        if (pagina or "visao-geral") != "visao-geral":
            raise PreventUpdate
        recorte = {**VAZIO, **(filtros or {})}
        try:
            df = _CAPA.assuntos(limite=80, recorte=recorte)
        except Exception:
            return _pacote(recorte, [])
        pkt = _pacote(recorte, _records(df))
        if not df.empty and "total_n" in df.columns:
            pkt["total"] = int(df["total_n"].iloc[0] or 0)
        else:
            pkt["total"] = int(df["n"].sum()) if not df.empty else 0
        return pkt

    @app.callback(Output("store-tempo", "data"), Input("store-filtros", "data"), Input("store-pagina", "data"))
    def _tempo(filtros, pagina):
        if (pagina or "visao-geral") != "visao-geral":
            raise PreventUpdate
        recorte = {**VAZIO, **(filtros or {})}
        try:
            tempo = _CAPA.ajuizamento(recorte=recorte)
        except Exception:
            return _pacote(recorte, [])
        if tempo.empty:
            return _pacote(recorte, [])
        serie = _records(tempo.groupby(["ano_ok", "banco_curto"], as_index=False)["n"].sum())
        return _pacote(recorte, serie)

    @app.callback(
        Output("ranking-executivo", "children"),
        Output("bloco-cr", "children"),
        Input("store-ranking", "data"),
        Input("store-rank-modo", "data"),
        State("store-filtros", "data"),
    )
    def _desenhar_ranking(pkt, modo, filtros):
        if not _atual(pkt, filtros):
            raise PreventUpdate
        linhas = pkt.get("dados") or []
        df = pd.DataFrame(linhas)
        cr3 = concentracao_cr(df, 3)
        cr5 = concentracao_cr(df, 5)
        return ranking_institucional(linhas, modo=modo or "volume"), bloco_cr(cr3, cr5, hhi(df))

    @app.callback(
        Output("graf-mapa", "figure"),
        Output("graf-ufs", "figure"),
        Input("store-banco-uf", "data"),
        Input("store-tema", "data"),
        State("store-filtros", "data"),
    )
    def _desenhar_mapa(pkt, tema, filtros):
        if not _atual(pkt, filtros):
            raise PreventUpdate
        tema = tema or "light"
        rows = pkt.get("dados") or []
        df = pd.DataFrame(rows)
        if df.empty or "uf" not in df.columns:
            geo = pd.DataFrame(columns=["uf", "n"])
        else:
            so = df[df["uf"].notna() & (df["uf"].astype(str) != "")]
            geo = so.groupby("uf", as_index=False)["n"].sum()
        sel = list((filtros or {}).get("ufs") or [])
        fig_mapa = mapa_brasil_uf(geo, tema=tema, selecionadas=sel)
        fig_rank = barras_uf(geo, titulo=None, tema=tema) if not geo.empty else figura_vazia("Sem UF neste recorte.", tema=tema)
        return fig_mapa, fig_rank

    @app.callback(
        Output("graf-assuntos", "figure"),
        Input("store-assuntos", "data"),
        Input("store-tema", "data"),
        Input("store-assunto-n", "data"),
        State("store-filtros", "data"),
    )
    def _desenhar_assuntos(pkt, tema, limite, filtros):
        if not _atual(pkt, filtros):
            raise PreventUpdate
        rows = pkt.get("dados") or []
        if not rows:
            return figura_vazia("Sem assunto neste recorte.", tema=tema or "light")
        return barras_assunto(
            pd.DataFrame(rows),
            titulo=None,
            tema=tema or "light",
            limite=int(limite or 12),
            total_universo=pkt.get("total"),
        )

    @app.callback(
        Output("graf-tempo", "figure"),
        Input("store-tempo", "data"),
        Input("store-tema", "data"),
        Input("store-tempo-preset", "data"),
        Input("ano-ini", "value"),
        Input("ano-fim", "value"),
        State("store-filtros", "data"),
    )
    def _desenhar_tempo(pkt, tema, preset, ano_ini, ano_fim, filtros):
        if not _atual(pkt, filtros):
            raise PreventUpdate
        rows = pkt.get("dados") or []
        if not rows:
            return figura_vazia("Sem série temporal neste recorte.", tema=tema or "light")
        a0, a1 = _anos_intervalo(rows, preset or "5", ano_ini, ano_fim)
        return linhas_tempo(pd.DataFrame(rows), titulo=None, tema=tema or "light", ano_min=a0, ano_max=a1)

    @app.callback(
        Output("graf-heatmap", "figure"),
        Input("store-banco-uf", "data"),
        Input("store-tema", "data"),
        Input("store-heat-escala", "data"),
        State("store-filtros", "data"),
    )
    def _desenhar_heat(pkt, tema, escala, filtros):
        if not _atual(pkt, filtros):
            raise PreventUpdate
        rows = pkt.get("dados") or []
        df = pd.DataFrame(rows)
        if df.empty or "uf" not in df.columns:
            return figura_vazia("Sem UF preenchida neste recorte.", tema=tema or "light")
        so = df[df["uf"].notna() & (df["uf"].astype(str) != "")]
        if so.empty:
            return figura_vazia("Sem UF preenchida neste recorte.", tema=tema or "light")
        matriz = (
            so.pivot_table(index="banco_curto", columns="uf", values="n", aggfunc="sum", fill_value=0)
            .astype(int)
            .sort_index()
        )
        dest = {
            "ufs": list((filtros or {}).get("ufs") or []),
            "instituicoes_curto": [CURTO_POR_SLUG.get(s, s) for s in (filtros or {}).get("instituicoes") or []],
        }
        return heatmap_banco_uf(matriz, titulo=None, tema=tema or "light", escala=escala or "linear", destaque=dest)
