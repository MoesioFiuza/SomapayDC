from __future__ import annotations

import json
from datetime import date

import pandas as pd
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from dash.exceptions import PreventUpdate

from app.components.chart_card import GRAPH_CONFIG, chart_card
from app.dicas_graficos import dica as dica_g
from app.components.kpi_card import kpi_card
from app.components.page_header import page_header
from app.components.states import banner, estado
from app.components.tabela import tabela_analitica
from app.filtros import VAZIO
from app.nomenclatura import DICA_OCORRENCIAS, DICA_UNICOS, OCORRENCIAS_PROC, PROCESSOS_UNICOS
from jusbr_analises import CapaAnalise
from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.indices import ROTULO_STATUS, status_instituicao
from jusbr_analises.processos import EXPORT_LIMITE, csv_recorte
from jusbr_analises.qualidade import (
    CAMPOS_HEAT,
    CLASSIF,
    DIMENSOES,
    REGRAS,
    heatmap_linhas,
    mensagem,
    ranking_ausencias,
    ranking_divergencias,
    regra,
    tabela_campos,
    tabela_regras,
)
from jusbr_analises.viz.figuras import figura_vazia
from jusbr_analises.viz.qualidade import (
    barras_completude,
    barras_idade,
    barras_regras,
    empilhado_na,
    heatmap_inst_campo,
    scatter_volume_ausencia,
)

_CAPA = CapaAnalise()
_ABAS = [
    ("panorama", "Panorama de qualidade"),
    ("completude", "Completude"),
    ("consistencia", "Consistência e integridade"),
    ("cobertura", "Cobertura e atualização"),
    ("auditoria", "Auditoria de registros"),
]
_CTRL0 = {
    "aba": "panorama",
    "heat": "pct",
    "rank": "n",
    "pagina": 1,
    "tam": 25,
    "regra": "Q-CAPA-INC",
    "dim": "",
    "classif": "",
}
_CLASSIF_COR = {
    "inconsistencia": "red",
    "incompleta": "yellow",
    "investigacao": "orange",
    "nao_aplicavel": "blue",
    "pendente": "blue",
}


def _fmt(n) -> str:
    try:
        return f"{int(round(float(n))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def _pct(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    return f"{100 * float(v):.1f}%".replace(".", ",")


def _records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    return json.loads(df.to_json(orient="records", date_format="iso"))


def _chip(rotulo, ident, ativo=False):
    return html.Button(rotulo, id=ident, n_clicks=0, type="button", className="ji-chip is-on" if ativo else "ji-chip")


def _pag(p) -> bool:
    return (p or "") == "qualidade"


def _ctrl(raw) -> dict:
    return {**_CTRL0, **(raw or {})}


def _row(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {}
    return {k: (None if pd.isna(v) else v) for k, v in df.iloc[0].to_dict().items()}


def _opcoes_regras():
    ops = [{"label": f"{r.id} — {r.nome}", "value": r.id} for r in REGRAS]
    ops.append({"label": "Q-DIV-CNJ — Divergências entre instituições", "value": "Q-DIV-CNJ"})
    return ops


def layout_qualidade() -> html.Div:
    return html.Div(
        [
            dcc.Store(id="store-qual-ctrl", data=_CTRL0),
            dcc.Store(id="store-qual-detalhe"),
            dcc.Download(id="qual-download"),
            page_header(
                titulo="Qualidade dos dados",
                lede=(
                    "Auditoria analítica da capa local: completude, validade, consistência, unicidade, "
                    "atualidade e cobertura. Diagnóstico somente — os registros de origem não são alterados. "
                    "Não há nota global de confiabilidade jurídica."
                ),
            ),
            html.Div(
                className="ji-filtros-locais",
                children=[
                    html.P("Filtros desta página (não alteram os demais módulos)", className="ji-local-kicker"),
                    html.Div(
                        className="ji-local-grid",
                        children=[
                            dcc.Dropdown(
                                id="qual-f-dim",
                                className="ji-dd",
                                placeholder="Dimensão",
                                options=[{"label": "Todas", "value": ""}] + [{"label": k, "value": k} for k in DIMENSOES],
                            ),
                            dcc.Dropdown(
                                id="qual-f-cls",
                                className="ji-dd",
                                placeholder="Classificação",
                                options=[{"label": "Todas", "value": ""}] + [{"label": v, "value": k} for k, v in CLASSIF.items()],
                            ),
                            dcc.Dropdown(id="qual-f-regra", className="ji-dd", placeholder="Regra de auditoria", options=_opcoes_regras(), value="Q-CAPA-INC"),
                            dcc.Input(id="qual-f-cnj", type="search", placeholder="CNJ (auditoria)", debounce=True, className="ji-input"),
                            html.Button("Limpar locais", id="qual-f-limpar", n_clicks=0, type="button", className="ji-btn ji-btn-ghost"),
                        ],
                    ),
                ],
            ),
            html.Div(className="ji-tabs", children=[_chip(r, {"tipo": "qual-aba", "aba": k}, k == "panorama") for k, r in _ABAS]),
            html.Div(id="qual-aviso"),
            html.Div(id="qual-panorama", children=_lay_panorama()),
            html.Div(id="qual-completude", style={"display": "none"}, children=_lay_compl()),
            html.Div(id="qual-consistencia", style={"display": "none"}, children=_lay_cons()),
            html.Div(id="qual-cobertura", style={"display": "none"}, children=_lay_cob()),
            html.Div(id="qual-auditoria", style={"display": "none"}, children=_lay_aud()),
            html.Div(id="qual-drawer", className="ji-drawer"),
        ]
    )


def _lay_panorama():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="qual-kpis", className="ji-span-12"),
            html.Div(id="qual-dims", className="ji-span-12"),
            chart_card(titulo="Regras com registros afetados", graph_id="qual-p-regras", className="ji-span-12", descricao="Quantidade de ocorrências da regra, não de registros únicos. Um registro pode violar várias regras.", dica=dica_g("qual-p-regras")),
            html.Div(id="qual-p-cat", className="ji-span-12"),
            html.Div(id="qual-p-recon", className="ji-span-6"),
            html.Div(id="qual-p-ticket", className="ji-span-6"),
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    html.Button("Validar dígitos verificadores CNJ (módulo 97)", id="qual-dv", n_clicks=0, type="button", className="ji-btn"),
                    html.Span(id="qual-dv-txt", className="ji-meta"),
                ],
            ),
        ],
    )


def _lay_compl():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    html.Span("Heatmap", className="ji-meta"),
                    _chip("% completude", "qual-h-pct", True),
                    _chip("Ausentes", "qual-h-aus"),
                    _chip("Inválidos", "qual-h-inv"),
                    html.Span("Ranking", className="ji-meta"),
                    _chip("Quantidade", "qual-r-n", True),
                    _chip("Percentual", "qual-r-pct"),
                ],
            ),
            html.Div(id="qual-c-leg", className="ji-span-12"),
            chart_card(titulo="Completude por campo (registros aplicáveis)", graph_id="qual-c-bar", className="ji-span-6", dica=dica_g("qual-c-bar")),
            chart_card(titulo="Preenchido, ausente e não aplicável", graph_id="qual-c-stack", className="ji-span-6", dica=dica_g("qual-c-stack")),
            chart_card(titulo="Instituição × campo — clique para auditar", graph_id="qual-c-heat", className="ji-span-12", descricao="Verde = maior completude. Amarelo/laranja = mais ausência. Cinza no hover: não aplicável ou sem coleta. Vermelho não é usado para ausência conhecida.", dica=dica_g("qual-c-heat")),
            html.Div(id="qual-c-rank", className="ji-span-6"),
            chart_card(titulo="Volume × percentual de ausência (capa incompleta)", graph_id="qual-c-disp", className="ji-span-6", descricao="Eixo X em escala log. Instituições com volume alto e ausência alta merecem prioridade de coleta.", dica=dica_g("qual-c-disp")),
            html.Div(id="qual-c-tab", className="ji-span-12"),
        ],
    )


def _lay_cons():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="qual-s-kpis", className="ji-span-12"),
            html.Div(id="qual-s-txt", className="ji-span-12"),
            html.Div(id="qual-s-divtab", className="ji-span-6"),
            html.Div(id="qual-s-uni", className="ji-span-6"),
            html.P("Clique em um CNJ da auditoria de divergências para comparar lado a lado. Nenhuma versão é marcada como correta.", className="ji-span-12 ji-meta"),
            html.Button("Abrir auditoria de divergências", id="qual-s-aud", n_clicks=0, type="button", className="ji-btn ji-span-4"),
            html.Button("Investigar processos do recorte", id={"tipo": "ir-proc", "src": "qual"}, n_clicks=0, type="button", className="ji-btn ji-btn-ghost ji-span-4"),
        ],
    )


def _lay_cob():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="qual-o-kpis", className="ji-span-12"),
            html.Div(id="qual-o-txt", className="ji-span-12"),
            chart_card(titulo="Idade da coleta (coletado_em, não último movimento)", graph_id="qual-o-idade", className="ji-span-12", dica=dica_g("qual-o-idade")),
            html.Div(id="qual-o-inst", className="ji-span-12"),
            html.Button("Ver instituições", id="btn-ir-inst-qual", n_clicks=0, type="button", className="ji-btn ji-btn-ghost ji-span-4"),
        ],
    )


def _lay_aud():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    html.Span("Página", className="ji-meta"),
                    dcc.Input(id="qual-e-pag", type="number", min=1, value=1, className="ji-input"),
                    dcc.Dropdown(
                        id="qual-e-tam",
                        className="ji-dd",
                        value=25,
                        clearable=False,
                        options=[{"label": f"{n} linhas", "value": n} for n in (25, 50, 100)],
                    ),
                    html.Button("Exportar CSV (máx. 5.000)", id="qual-e-csv", n_clicks=0, type="button", className="ji-btn"),
                ],
            ),
            html.Div(id="qual-e-meta", className="ji-span-12"),
            html.Div(id="qual-e-tab", className="ji-span-12", children=_tab_aud(pd.DataFrame(), [{"name": "CNJ", "id": "numero_processo"}])),
            html.Button("Fechar", id="qual-fechar", n_clicks=0, type="button", className="ji-sr-only"),
        ],
    )


def registrar(app: Dash) -> None:
    @app.callback(
        Output("store-qual-ctrl", "data"),
        Input({"tipo": "qual-aba", "aba": "panorama"}, "n_clicks"),
        Input({"tipo": "qual-aba", "aba": "completude"}, "n_clicks"),
        Input({"tipo": "qual-aba", "aba": "consistencia"}, "n_clicks"),
        Input({"tipo": "qual-aba", "aba": "cobertura"}, "n_clicks"),
        Input({"tipo": "qual-aba", "aba": "auditoria"}, "n_clicks"),
        Input("qual-h-pct", "n_clicks"),
        Input("qual-h-aus", "n_clicks"),
        Input("qual-h-inv", "n_clicks"),
        Input("qual-r-n", "n_clicks"),
        Input("qual-r-pct", "n_clicks"),
        Input("qual-s-aud", "n_clicks"),
        Input("qual-f-dim", "value"),
        Input("qual-f-cls", "value"),
        Input("qual-f-regra", "value"),
        Input("qual-e-pag", "value"),
        Input("qual-e-tam", "value"),
        Input("qual-c-heat", "clickData"),
        Input("qual-f-limpar", "n_clicks"),
        State("store-qual-ctrl", "data"),
        prevent_initial_call=True,
    )
    def _ctrl_cb(
        _p, _c, _s, _co, _a, _hp, _ha, _hi, _rn, _rp, _saud, dim, cls, regra_id, pag, tam, click, _limpar, estado_raw
    ):
        estado = _ctrl(estado_raw)
        trig = ctx.triggered_id
        if trig == "qual-f-limpar":
            return _CTRL0
        if isinstance(trig, dict) and trig.get("tipo") == "qual-aba":
            estado["aba"] = trig.get("aba") or "panorama"
            return estado
        if trig == "qual-s-aud":
            estado["aba"] = "auditoria"
            estado["regra"] = "Q-DIV-CNJ"
            estado["pagina"] = 1
            return estado
        mapa = {
            "qual-h-pct": ("heat", "pct"),
            "qual-h-aus": ("heat", "ausente"),
            "qual-h-inv": ("heat", "invalido"),
            "qual-r-n": ("rank", "n"),
            "qual-r-pct": ("rank", "pct"),
        }
        if trig in mapa:
            k, v = mapa[trig]
            estado[k] = v
        if trig == "qual-c-heat" and click:
            pt = (click.get("points") or [{}])[0]
            rid = {c[0]: c[3] for c in CAMPOS_HEAT}.get(pt.get("x"))
            if rid:
                estado["regra"] = rid
                estado["aba"] = "auditoria"
                estado["pagina"] = 1
                return estado
        estado["dim"] = dim or ""
        estado["classif"] = cls or ""
        if regra_id:
            estado["regra"] = regra_id
        estado["pagina"] = int(pag or 1)
        estado["tam"] = int(tam or 25)
        if trig in {"qual-e-tam", "qual-f-regra"}:
            estado["pagina"] = 1
        return estado

    @app.callback(
        Output("qual-panorama", "style"),
        Output("qual-completude", "style"),
        Output("qual-consistencia", "style"),
        Output("qual-cobertura", "style"),
        Output("qual-auditoria", "style"),
        Input("store-qual-ctrl", "data"),
    )
    def _vis(ctrl):
        aba = _ctrl(ctrl)["aba"]
        vis, hid = {"display": "block"}, {"display": "none"}
        return (
            vis if aba == "panorama" else hid,
            vis if aba == "completude" else hid,
            vis if aba == "consistencia" else hid,
            vis if aba == "cobertura" else hid,
            vis if aba == "auditoria" else hid,
        )

    @app.callback(
        Output("qual-aviso", "children"),
        Output("qual-kpis", "children"),
        Output("qual-dims", "children"),
        Output("qual-p-regras", "figure"),
        Output("qual-p-cat", "children"),
        Output("qual-p-recon", "children"),
        Output("qual-p-ticket", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-qual-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _panorama(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "panorama":
            raise PreventUpdate
        tema = tema or "light"
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        vazio = figura_vazia(tema=tema)
        try:
            tot = _row(_CAPA.qualidade_panorama(rec))
        except Exception as e:
            err = banner(f"Consulta indisponível: {e}", True)
            return err, [], None, vazio, None, None, None
        if not tot or int(tot.get("ocorrencias") or 0) == 0:
            msg = banner("Nenhum registro neste recorte.")
            return msg, [], None, vazio, None, None, banner("Ticket médio indisponível: a capa local não tem valor da causa.")
        oc = int(tot["ocorrencias"])
        cnj = int(tot["cnj_unicos"])
        capa_c = int(tot["capa_completa"])
        capa_i = int(tot["capa_incompleta"])
        obr = ["com_assunto", "com_classe", "com_tribunal", "com_orgao", "com_ramo", "com_ajuiz", "com_mov"]
        pct_obr = sum(int(tot[c]) for c in obr) / (oc * len(obr)) if oc else None
        inc_conf = int(tot["ajuiz_futuro"]) + int(tot["mov_futuro"]) + int(tot["mov_antes_ajuiz"]) + int(tot["cnj_formato_invalido"]) + int(tot["uf_invalida"])
        inves = int(tot["ajuiz_antes_1990"])
        ref = _CAPA.referencia_temporal()
        data_ref = str(ref.get("data_ref_ajuiz") or "")[:10]
        kpis = html.Div(
            className="ji-kpis-proc",
            children=[
                kpi_card(kpi_id="qk1", titulo="Registros avaliados", valor=_fmt(oc), dica="Linhas instituição × CNJ no recorte.", icone="shield", accent="blue"),
                kpi_card(kpi_id="qk2", titulo=PROCESSOS_UNICOS, valor=_fmt(cnj), dica=DICA_UNICOS, icone="file"),
                kpi_card(kpi_id="qk3", titulo="Capas completas", valor=_pct(capa_c / oc if oc else None), kind="pct", alvo=100 * capa_c / oc if oc else None, complemento=f"{_fmt(capa_c)} registros", dica="mais_tramitacoes não verdadeiro."),
                kpi_card(kpi_id="qk4", titulo="Capas incompletas", valor=_fmt(capa_i), accent="yellow", dica="mais_tramitacoes verdadeiro. Não soma outras regras."),
                kpi_card(kpi_id="qk5", titulo="Campos obrigatórios preenchidos", valor=_pct(pct_obr), kind="pct", alvo=100 * pct_obr if pct_obr else None, dica="Média de assunto, classe, tribunal, órgão, ramo, ajuizamento e movimento. Não é índice composto de qualidade."),
                kpi_card(kpi_id="qk6", titulo="Ocorrências de inconsistência confirmada", valor=_fmt(inc_conf), accent="red", dica="Soma de violações das regras temporais futuras, movimento antes do ajuizamento, CNJ formato e UF inválida. Um registro pode contar mais de uma vez."),
                kpi_card(kpi_id="qk7", titulo="Situações para investigação", valor=_fmt(inves), accent="orange", dica="Ajuizamento anterior a 1990. Não é erro automático."),
                kpi_card(kpi_id="qk8", titulo=OCORRENCIAS_PROC, valor=_fmt(oc), dica=DICA_OCORRENCIAS),
                kpi_card(kpi_id="qk9", titulo="Data de referência da base", valor=data_ref or "—", dica="Máximo ajuizamento válido da capa, não data de coleta."),
            ],
        )
        dim_cards = []
        for chave, desc in DIMENSOES.items():
            dim_cards.append(
                html.Div(
                    className="ji-insight",
                    children=[html.Strong(chave.capitalize()), html.P(desc, className="ji-meta")],
                )
            )
        regras = tabela_regras(tot, dv=None, div=None)
        df_r = pd.DataFrame([r for r in regras if r.get("afetados")])
        if not df_r.empty:
            df_r["nome"] = df_r["id"] + " · " + df_r["nome"].str.slice(0, 42)
        fig_r = barras_regras(df_r, tema) if not df_r.empty else vazio
        c = _ctrl(ctrl)
        cat = [x for x in regras if (not c.get("dim") or x["dimensao"] == c["dim"]) and (not c.get("classif") or x["classificacao"] == c["classif"])]
        tab = tabela_analitica(
            cat,
            [
                {"name": "Regra", "id": "id"},
                {"name": "Nome", "id": "nome"},
                {"name": "Dimensão", "id": "dimensao"},
                {"name": "Classificação", "id": "classificacao"},
                {"name": "Avaliados", "id": "avaliados"},
                {"name": "Afetados", "id": "afetados"},
                {"name": "%", "id": "percentual"},
            ],
            "qual-cat",
            percentuais=["percentual"],
            pagina=12,
        )
        recon = html.Div(
            [
                html.H3("Unicidade e reconciliação", className="ji-group-title"),
                html.P(f"Ocorrências {_fmt(oc)} · processos únicos {_fmt(cnj)} · compartilhados {_fmt(tot['compartilhados'])} · exclusivos {_fmt(tot['exclusivos'])}."),
                html.P(f"Duplicidade técnica instituição × CNJ: {_fmt(tot['pares_duplicados'])} pares. CNJ em várias instituições não é duplicata indevida."),
                html.P("Federal sem UF não entra como erro. Banrisul permanece instituição sem coleta conhecida, não ausência de processos judiciais."),
            ]
        )
        ticket = banner("Ticket médio e qualidade monetária indisponíveis: não há coluna de valor da causa, condenação, acordo ou pagamento na dump local. Ausência não foi substituída por zero.")
        aviso = banner(
            f"Fotografia local. Coleta min {str(tot.get('coleta_min') or '—')[:10]} · max {str(tot.get('coleta_max') or '—')[:10]}. "
            "Não há índice composto de confiabilidade. DV CNJ exige o botão desta aba."
        )
        return aviso, kpis, html.Div(className="ji-insights", children=dim_cards), fig_r, tab, recon, ticket

    @app.callback(
        Output("qual-dv-txt", "children"),
        Input("qual-dv", "n_clicks"),
        State("store-pagina", "data"),
        State("store-filtros", "data"),
        prevent_initial_call=True,
    )
    def _dv(n, pagina, filtros):
        if not n or not _pag(pagina):
            raise PreventUpdate
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        try:
            dv = _row(_CAPA.qualidade_cnj_dv(rec))
        except Exception as e:
            return f"Falha na validação DV: {e}"
        av = int(dv.get("avaliados") or 0)
        ok = int(dv.get("dv_ok") or 0)
        nok = int(dv.get("dv_invalido") or 0)
        return mensagem("Q-CNJ-DV", nok, av) + f" Conferem: {_fmt(ok)} de {_fmt(av)} com formato válido."

    @app.callback(
        Output("qual-c-leg", "children"),
        Output("qual-c-bar", "figure"),
        Output("qual-c-stack", "figure"),
        Output("qual-c-heat", "figure"),
        Output("qual-c-rank", "children"),
        Output("qual-c-disp", "figure"),
        Output("qual-c-tab", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-qual-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _compl(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "completude":
            raise PreventUpdate
        tema = tema or "light"
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        vazio = figura_vazia(tema=tema)
        tot = _row(_CAPA.qualidade_panorama(rec))
        inst = _CAPA.qualidade_por_instituicao(rec)
        campos = tabela_campos(tot)
        df_c = pd.DataFrame(campos)
        heat = pd.DataFrame(heatmap_linhas(inst))
        c = _ctrl(ctrl)
        fig_h = heatmap_inst_campo(heat, tema, c.get("heat") or "pct") if not heat.empty else vazio
        rank_src = ranking_ausencias(heat.to_dict("records") if not heat.empty else [])
        if c.get("rank") == "pct":
            rank_src = sorted(rank_src, key=lambda x: x["pct_ausencia"], reverse=True)[:20]
        else:
            rank_src = sorted(rank_src, key=lambda x: x["ausente"], reverse=True)[:20]
        tab_r = tabela_analitica(
            rank_src,
            [
                {"name": "Instituição", "id": "banco_curto"},
                {"name": "Campo", "id": "campo"},
                {"name": "Ausentes", "id": "ausente"},
                {"name": "Aplicáveis", "id": "aplicavel"},
                {"name": "% ausência", "id": "pct_ausencia"},
            ],
            "qual-cr",
            percentuais=["pct_ausencia"],
        )
        disp = pd.DataFrame()
        if not inst.empty:
            disp = inst.copy()
            disp["pct_ausencia"] = [((int(r.capa_incompleta) / int(r.n)) if int(r.n) else 0) for r in disp.itertuples()]
            disp = disp[disp["n"] > 0]
        leg = html.P(
            "Completude = preenchidos aplicáveis / aplicáveis. Não aplicável (UF federal, valor da causa) fica fora do denominador. "
            "NULL, vazio e sentinela '-' são ausência. Campo preenchido não é automaticamente válido. "
            "Cinza: não avaliado, não aplicável ou sem coleta. Clique numa célula do heatmap para abrir a auditoria da regra correspondente.",
            className="ji-meta",
        )
        tab_c = tabela_analitica(
            campos,
            [
                {"name": "Campo", "id": "campo"},
                {"name": "Aplicáveis", "id": "aplicavel"},
                {"name": "Preenchido", "id": "preenchido"},
                {"name": "Ausente", "id": "ausente"},
                {"name": "Inválido", "id": "invalido"},
                {"name": "Não aplicável", "id": "nao_aplicavel"},
                {"name": "Completude", "id": "completude"},
                {"name": "Status", "id": "status"},
            ],
            "qual-ct",
            percentuais=["completude"],
        )
        return leg, barras_completude(df_c[df_c["status"] == "avaliado"], tema), empilhado_na(df_c, tema), fig_h, tab_r, scatter_volume_ausencia(disp, tema) if not disp.empty else vazio, tab_c

    @app.callback(
        Output("qual-s-kpis", "children"),
        Output("qual-s-txt", "children"),
        Output("qual-s-divtab", "children"),
        Output("qual-s-uni", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-qual-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _cons(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "consistencia":
            raise PreventUpdate
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        tot = _row(_CAPA.qualidade_panorama(rec))
        div = _row(_CAPA.divergencias_cnj_recorte(rec))
        oc = int(tot.get("ocorrencias") or 0)
        kpis = html.Div(
            className="ji-kpis-proc",
            children=[
                kpi_card(kpi_id="qs1", titulo="CNJ formato inválido", valor=_fmt(tot.get("cnj_formato_invalido")), accent="red", dica="Não avalia dígito verificador."),
                kpi_card(kpi_id="qs2", titulo="Ajuizamento futuro", valor=_fmt(tot.get("ajuiz_futuro")), accent="red"),
                kpi_card(kpi_id="qs3", titulo="Movimento futuro", valor=_fmt(tot.get("mov_futuro")), accent="red", dica=mensagem("Q-MOV-FUT", int(tot.get("mov_futuro") or 0))),
                kpi_card(kpi_id="qs4", titulo="Movimento antes do ajuizamento", valor=_fmt(tot.get("mov_antes_ajuiz")), accent="red"),
                kpi_card(kpi_id="qs5", titulo="Ajuizamento < 1990", valor=_fmt(tot.get("ajuiz_antes_1990")), accent="orange", dica="Investigação, não erro automático."),
                kpi_card(kpi_id="qs6", titulo="UF inválida", valor=_fmt(tot.get("uf_invalida")), accent="red"),
                kpi_card(kpi_id="qs7", titulo="CNJs compartilhados", valor=_fmt(div.get("cnj_compartilhados")), dica="Associação legítima a várias instituições."),
                kpi_card(kpi_id="qs8", titulo="CNJs com divergência confirmável", valor=_fmt(div.get("cnj_div_confirmavel")), accent="orange", dica="Exclui divergência só de último movimento."),
                kpi_card(kpi_id="qs9", titulo="Pares duplicados instituição × CNJ", valor=_fmt(tot.get("pares_duplicados")), accent="red" if int(tot.get("pares_duplicados") or 0) else "blue"),
            ],
        )
        txt = html.Div(
            [
                html.P(mensagem("Q-MOV-FUT", int(tot.get("mov_futuro") or 0), int(tot.get("com_mov") or 0))),
                html.P(mensagem("Q-AJUIZ-1990", int(tot.get("ajuiz_antes_1990") or 0), int(tot.get("com_ajuiz") or 0))),
                html.P(
                    f"{_fmt(div.get('cnj_div_confirmavel'))} CNJs em mais de uma instituição divergem em atributos além do último movimento. "
                    f"Divergência só de movimento: {_fmt(div.get('dif_movimento'))} — pode ser momento distinto de coleta. "
                    "Nenhuma versão é consolidada."
                ),
                html.P("Formato CNJ válido não prova existência no tribunal. Ausência de movimento recente não prova encerramento."),
            ]
        )
        rk = ranking_divergencias(div)
        tab = tabela_analitica(
            rk,
            [
                {"name": "Atributo", "id": "campo"},
                {"name": "CNJs divergentes", "id": "cnj_divergentes"},
                {"name": "CNJs compartilhados", "id": "cnj_compartilhados"},
                {"name": "%", "id": "percentual"},
                {"name": "Nota", "id": "nota"},
            ],
            "qual-div",
            percentuais=["percentual"],
        )
        uni = html.Div(
            [
                html.H3("Unicidade", className="ji-group-title"),
                html.P(f"Registros {_fmt(oc)} · únicos {_fmt(tot.get('cnj_unicos'))} · exclusivos {_fmt(tot.get('exclusivos'))} · compartilhados {_fmt(tot.get('compartilhados'))}."),
                html.P("Granularidade esperada: uma linha por instituição × CNJ. Duplicidade técnica é o par repetido, não o CNJ compartilhado."),
            ]
        )
        return kpis, txt, tab, uni

    @app.callback(
        Output("qual-o-kpis", "children"),
        Output("qual-o-txt", "children"),
        Output("qual-o-idade", "figure"),
        Output("qual-o-inst", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-qual-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _cob(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "cobertura":
            raise PreventUpdate
        tema = tema or "light"
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        tot = _row(_CAPA.qualidade_panorama(rec))
        inst = _CAPA.qualidade_por_instituicao(rec)
        cob = _CAPA.cobertura_coleta()
        idade = _CAPA.qualidade_idade_coleta(rec)
        oc = int(tot.get("ocorrencias") or 0)
        est = int(tot.get("estadual") or 0)
        geo_ok = est - int(tot.get("uf_ausente_estadual") or 0)
        kpis = html.Div(
            className="ji-kpis-proc",
            children=[
                kpi_card(kpi_id="qo1", titulo="Cobertura geográfica estadual", valor=_pct(geo_ok / est if est else None), kind="pct", alvo=100 * geo_ok / est if est else None, dica="Denominador: registros com ramo estadual. Federal sem UF não é erro."),
                kpi_card(kpi_id="qo2", titulo="Federal sem UF (não aplicável)", valor=_fmt(tot.get("uf_nao_aplicavel_federal")), accent="blue"),
                kpi_card(kpi_id="qo3", titulo="UF nula em outro ramo", valor=_fmt(tot.get("uf_nula_outro")), accent="orange"),
                kpi_card(kpi_id="qo4", titulo="Com data de coleta", valor=_pct(int(tot.get("com_coleta") or 0) / oc if oc else None), kind="pct", alvo=100 * int(tot.get("com_coleta") or 0) / oc if oc else None),
                kpi_card(kpi_id="qo5", titulo="Sem data de coleta", valor=_fmt(tot.get("sem_coleta")), accent="yellow"),
                kpi_card(kpi_id="qo6", titulo="Última coleta no recorte", valor=str(tot.get("coleta_max") or "—")[:10], dica="Não afirma atraso: a periodicidade esperada da coleta não está nesta capa."),
            ],
        )
        txt = html.P(
            "Atualidade usa coletado_em / atualizado_em. Último movimento não é data de atualização da base. "
            "Há uma fotografia local — não se inventa histórico de coletas. Ausência de coleta conhecida (Banrisul) não é ausência de processos judiciais. "
            "Mapa por UF só é válido com denominador estadual; registros sem UF não são atribuídos a estados.",
            className="ji-meta",
        )
        n_coleta = {r.slug: int(r.ocorrencias) for r in cob.itertuples()} if not cob.empty else {}
        linhas = []
        for r in inst.itertuples() if not inst.empty else []:
            n = int(r.n)
            st = status_instituicao(n, n_coleta.get(r.slug, n))
            linhas.append(
                {
                    "banco_curto": CURTO_POR_SLUG.get(r.slug, r.slug),
                    "status": ROTULO_STATUS.get(st, st),
                    "registros": n,
                    "unicos": int(r.cnj_unicos),
                    "capa_completa": int(r.capa_completa),
                    "capa_incompleta": int(r.capa_incompleta),
                    "completude_capa": (int(r.capa_completa) / n) if n else None,
                    "ajuiz_futuro": int(r.ajuiz_futuro),
                    "mov_futuro": int(r.mov_futuro),
                    "ajuiz_1990": int(r.ajuiz_antes_1990),
                    "coleta_max": str(r.coleta_max or "—")[:10],
                }
            )
        tab = tabela_analitica(
            linhas,
            [
                {"name": "Instituição", "id": "banco_curto"},
                {"name": "Situação", "id": "status"},
                {"name": "Registros", "id": "registros"},
                {"name": "Únicos", "id": "unicos"},
                {"name": "Capa completa", "id": "capa_completa"},
                {"name": "Capa incompleta", "id": "capa_incompleta"},
                {"name": "% capa completa", "id": "completude_capa"},
                {"name": "Ajuiz. futuro", "id": "ajuiz_futuro"},
                {"name": "Mov. futuro", "id": "mov_futuro"},
                {"name": "<1990", "id": "ajuiz_1990"},
                {"name": "Coleta máx.", "id": "coleta_max"},
            ],
            "qual-oi",
            percentuais=["completude_capa"],
        )
        return kpis, txt, barras_idade(idade, tema), tab

    @app.callback(
        Output("qual-e-meta", "children"),
        Output("qual-e-tab", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-qual-ctrl", "data"),
        Input("qual-f-cnj", "value"),
    )
    def _aud(pagina, filtros, ctrl, cnj):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "auditoria":
            raise PreventUpdate
        c = _ctrl(ctrl)
        rid = c.get("regra") or "Q-CAPA-INC"
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        if cnj:
            rec["cnj"] = cnj
        r = regra(rid)
        try:
            n = _CAPA.auditoria_contar(rid, rec)
            df = _CAPA.auditoria_pagina(rid, rec, pagina=c.get("pagina") or 1, tamanho=c.get("tam") or 25)
        except Exception as e:
            return banner(f"Consulta indisponível: {e}", True), estado("Falha.")
        paginas = max(1, (n + int(c.get("tam") or 25) - 1) // int(c.get("tam") or 25))
        cls = CLASSIF.get(r.classificacao, r.classificacao) if r else CLASSIF.get("investigacao")
        expl = mensagem(rid, n) if r else (tabela_regras({}, None, None) and "")
        if not r and rid == "Q-DIV-CNJ":
            expl = f"{_fmt(n)} CNJs com divergência confirmável (exceto só último movimento)."
        meta = html.Div(
            [
                html.P(f"Regra {rid} · {r.nome if r else 'Divergências entre instituições'} · {cls}."),
                html.P(expl),
                html.P(f"{_fmt(n)} registros afetados nesta página {c.get('pagina')}/{paginas}. Paginação no servidor. Sem edição."),
            ]
        )
        if df.empty:
            return meta, estado("Nenhum registro nesta página.")
        if rid == "Q-DIV-CNJ":
            cols = [{"name": k, "id": k} for k in df.columns]
            tab = _tab_aud(df, cols)
            return meta, tab
        df = df.copy()
        df["regra"] = rid
        df["classificacao"] = cls
        df["campo"] = r.campos if r else ""
        for col in df.columns:
            if "data" in col or col.endswith("_em"):
                df[col] = df[col].astype(str).str.slice(0, 19)
        cols = [
            {"name": "CNJ", "id": "numero_processo"},
            {"name": "Instituição", "id": "banco_curto"},
            {"name": "Regra", "id": "regra"},
            {"name": "Campo", "id": "campo"},
            {"name": "Classificação", "id": "classificacao"},
            {"name": "Assunto", "id": "assunto_folha"},
            {"name": "Tribunal", "id": "tribunal"},
            {"name": "Ajuizamento", "id": "data_ajuizamento_dt"},
            {"name": "Último mov.", "id": "data_ultimo_movimento_dt"},
            {"name": "Coletado em", "id": "coletado_em"},
        ]
        return meta, _tab_aud(df, cols)

    @app.callback(
        Output("qual-download", "data"),
        Input("qual-e-csv", "n_clicks"),
        State("store-pagina", "data"),
        State("store-filtros", "data"),
        State("store-qual-ctrl", "data"),
        State("qual-f-cnj", "value"),
        prevent_initial_call=True,
    )
    def _csv(_n, pagina, filtros, ctrl, cnj):
        if not _pag(pagina):
            raise PreventUpdate
        c = _ctrl(ctrl)
        rid = c.get("regra") or "Q-CAPA-INC"
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        if cnj:
            rec["cnj"] = cnj
        df = _CAPA.auditoria_pagina(rid, rec, pagina=1, tamanho=EXPORT_LIMITE, limite_max=EXPORT_LIMITE)
        drop = [x for x in ("partes", "nome") if x in df.columns]
        df = df.drop(columns=drop, errors="ignore")
        meta = {
            "modulo": "qualidade",
            "regra": rid,
            "data_exportacao": date.today().isoformat(),
            "limite": EXPORT_LIMITE,
            "n_exportado": len(df),
            "aviso": "Diagnóstico. Não corrige a origem. Ambiente local de desenvolvimento.",
        }
        return dict(content=csv_recorte(df, meta), filename=f"juris-qualidade-{rid}.csv", type="text/csv")

    @app.callback(
        Output("store-qual-detalhe", "data"),
        Input("qual-exp-table", "active_cell"),
        State("qual-exp-table", "data"),
        prevent_initial_call=True,
    )
    def _cel(cell, data):
        if not cell or not data:
            raise PreventUpdate
        return data[cell["row"]].get("numero_processo")

    @app.callback(
        Output("qual-drawer", "children"),
        Input("store-qual-detalhe", "data"),
        Input("qual-fechar", "n_clicks"),
        prevent_initial_call=True,
    )
    def _drawer(cnj, _f):
        if ctx.triggered_id == "qual-fechar" or not cnj:
            return []
        df = _CAPA.explorer_detalhe(str(cnj))
        if df.empty:
            return html.Div(className="ji-drawer-panel", children=[html.Button("Fechar", id="qual-fechar", n_clicks=0), estado("CNJ não encontrado.")])
        campos = ["assunto", "classe", "tribunal", "orgao_julgador", "ramo", "uf", "data_ajuizamento_dt", "data_ultimo_movimento_dt", "mais_tramitacoes"]
        blocos = []
        for campo in campos:
            vals = [str(v) if pd.notna(v) else "—" for v in df[campo]]
            diverge = len(set(vals)) > 1
            blocos.append(
                html.Div(
                    className="ji-diff is-diff" if diverge else "ji-diff",
                    children=[
                        html.Strong(campo),
                        html.Ul([html.Li(f"{CURTO_POR_SLUG.get(s, s)}: {v}") for s, v in zip(df["slug"], vals)]),
                    ],
                )
            )
        d0 = df.iloc[0]
        return html.Div(
            className="ji-drawer-panel",
            children=[
                html.Div(className="ji-drawer-head", children=[html.H2("Comparador de ocorrências"), html.Button("Fechar", id="qual-fechar", n_clicks=0, type="button", className="ji-btn ji-btn-ghost")]),
                html.P("Campos com valores diferentes entre instituições aparecem destacados. Nenhuma versão é a correta por padrão."),
                dcc.Clipboard(content=str(d0.get("numero_processo") or ""), title="Copiar CNJ", className="ji-btn"),
                html.P(f"CNJ {d0.get('numero_processo')} · {len(df)} registros."),
                html.P(f"Coleta: {', '.join(str(x)[:19] for x in df.get('coletado_em', [])) }"),
                *blocos,
                html.Button("Abrir no Explorador de processos", id={"tipo": "ir-proc", "src": "qual-drawer"}, n_clicks=0, type="button", className="ji-btn"),
            ],
        )


def _tab_aud(df: pd.DataFrame, colunas):
    from dash import dash_table

    ids = [c["id"] for c in colunas]
    data = [{k: rec.get(k) for k in ids} for rec in _records(df)]
    return dash_table.DataTable(
        id="qual-exp-table",
        columns=colunas,
        data=data,
        page_action="none",
        sort_action="none",
        style_table={"overflowX": "auto"},
        style_cell={"fontSize": "12px", "padding": "8px", "fontFamily": "inherit", "whiteSpace": "nowrap"},
        style_header={"fontWeight": "600"},
        cell_selectable=True,
    )
