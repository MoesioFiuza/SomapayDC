from __future__ import annotations

import json
from datetime import date

import pandas as pd
from dash import Dash, Input, Output, State, ctx, dcc, html
from dash.exceptions import PreventUpdate

from app.components.chart_card import GRAPH_CONFIG_ZOOM, chart_card
from app.dicas_graficos import dica as dica_g
from app.components.kpi_card import kpi_card
from app.components.page_header import page_header
from app.components.states import banner, estado
from app.components.tabela import tabela_analitica
from app.filtros import VAZIO
from app.nomenclatura import DICA_OCORRENCIAS, DICA_PROC_INST, DICA_UNICOS, OCORRENCIAS_PROC, PROCESSOS, PROCESSOS_UNICOS
from jusbr_analises import CapaAnalise
from jusbr_analises.queries import recorte_referencia
from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.metricas import CONTRATOS
from jusbr_analises.temporal import (
    VOLUME_PEQUENO,
    anomalías_mad,
    as_date,
    cagr,
    col_metrica,
    heatmap_sazonal,
    insights,
    janela_datas,
    media_mensal_calendario,
    media_movel,
    periodo_equivalente_anterior,
    periodo_incompleto,
    quadrantes,
    ranking_crescimento,
    serie_crescimento,
    variacao,
    ytd,
)
from jusbr_analises.viz.figuras import figura_vazia
from jusbr_analises.viz.temporal import (
    acumulado_ytd,
    barras_faixas,
    barras_variacao,
    heatmap_ano_mes,
    heatmap_dim_periodo,
    mapa_variacao,
    scatter_quadrantes,
    serie_temporal_fig,
)

_CAPA = CapaAnalise()
_ABAS = [
    ("panorama", "Panorama temporal"),
    ("crescimento", "Crescimento e tendências"),
    ("sazonalidade", "Sazonalidade e anomalias"),
    ("evolucao", "Assunto e região"),
    ("movimento", "Movimentação processual"),
]


def _fmt(n) -> str:
    try:
        return f"{int(round(float(n))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def _pct(v, signed=False) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    modelo = "{:+.1f}%" if signed else "{:.1f}%"
    return modelo.format(100 * float(v)).replace(".", ",")


def _records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    return json.loads(df.to_json(orient="records", date_format="iso"))


def _pag(p) -> bool:
    return (p or "") == "temporal"


def _data_ref() -> date:
    ref = _CAPA.referencia_temporal()
    d = as_date(ref.get("data_ref_ajuiz"))
    return d or date.today()


def _ctrl(data) -> dict:
    base = {
        "granularidade": "mes",
        "janela": "5a",
        "metrica": "ocorrencias",
        "modo": "linha",
        "comparar": False,
        "ma3": False,
        "ma6": False,
        "ma12": False,
        "origem": True,
        "ini": None,
        "fim": None,
    }
    return {**base, **(data or {})}


def _recorte(filtros, ctrl, data_ref: date) -> dict:
    rec = {**VAZIO, **(filtros or {})}
    ini, fim = janela_datas(data_ref, ctrl.get("janela") or "5a", ctrl.get("ini"), ctrl.get("fim"))
    rec["periodo_ini"] = ini.isoformat()
    rec["periodo_fim"] = fim.isoformat()
    return rec


def _rotulo_metrica(metrica: str, n_inst: int) -> str:
    if metrica == "unicos":
        return PROCESSOS if n_inst == 1 else PROCESSOS_UNICOS
    return OCORRENCIAS_PROC if n_inst != 1 else PROCESSOS


def _chip(rotulo, ident, ativo=False):
    return html.Button(rotulo, id=ident, n_clicks=0, type="button", className="ji-chip is-active" if ativo else "ji-chip")


def layout_temporal() -> html.Div:
    return html.Div(
        [
            dcc.Store(id="store-tmp-ctrl", data=_ctrl({})),
            dcc.Store(id="store-tmp-aba", data="panorama"),
            dcc.Store(id="store-tmp-foco"),
            page_header(titulo="Temporal", lede="Investigação de ajuizamentos e último movimento na capa local. Sem previsões e sem ticket médio."),
            html.Button("Investigar processos do recorte", id={"tipo": "ir-proc", "src": "tmp"}, n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
            html.Div(
                className="ji-local-ctrls",
                children=[
                    html.P("Controles da página Temporal — não substituem os filtros globais.", className="ji-local-kicker"),
                    html.Div(className="ji-chip-row", children=[
                        html.Span("Granularidade", className="ji-meta"),
                        _chip("Mensal", "tmp-g-mes", True),
                        _chip("Trimestral", "tmp-g-tri"),
                        _chip("Anual", "tmp-g-ano"),
                    ]),
                    html.Div(className="ji-chip-row", children=[
                        html.Span("Janela", className="ji-meta"),
                        _chip("12 meses", "tmp-j-12m"),
                        _chip("24 meses", "tmp-j-24m"),
                        _chip("3 anos", "tmp-j-3a"),
                        _chip("5 anos", "tmp-j-5a", True),
                        _chip("10 anos", "tmp-j-10a"),
                        _chip("Histórico", "tmp-j-all"),
                        _chip("Personalizado", "tmp-j-custom"),
                        dcc.Input(id="tmp-ini", type="text", placeholder="Início AAAA-MM-DD", className="ano-campo ji-date"),
                        dcc.Input(id="tmp-fim", type="text", placeholder="Fim AAAA-MM-DD", className="ano-campo ji-date"),
                    ]),
                    html.Div(className="ji-chip-row", children=[
                        html.Span("Métrica", className="ji-meta"),
                        _chip("Ocorrências processuais", "tmp-m-ocorr", True),
                        _chip("Processos únicos", "tmp-m-unicos"),
                        html.Span("Série", className="ji-meta"),
                        _chip("Linha", "tmp-s-linha", True),
                        _chip("Barras", "tmp-s-barra"),
                        _chip("Área empilhada", "tmp-s-area"),
                        _chip("Comparar período anterior", "tmp-cmp"),
                    ]),
                    html.Div(className="ji-chip-row", children=[
                        html.Span("Média móvel", className="ji-meta", title="Só na granularidade mensal. Exige 3, 6 ou 12 observações. Não preenche lacunas."),
                        _chip("3 meses", "tmp-ma3"),
                        _chip("6 meses", "tmp-ma6"),
                        _chip("12 meses", "tmp-ma12"),
                        _chip("Série original", "tmp-origem", True),
                    ]),
                    html.Div(id="tmp-universo", className="ji-meta"),
                ],
            ),
            html.Div(className="ji-tabs", children=[_chip(rotulo, {"tipo": "tmp-aba", "aba": chave}, chave == "panorama") for chave, rotulo in _ABAS]),
            html.Div(id="tmp-aviso", className="ji-span-12"),
            html.Div(id="tmp-panorama", children=_layout_panorama()),
            html.Div(id="tmp-crescimento", style={"display": "none"}, children=_layout_crescimento()),
            html.Div(id="tmp-sazonalidade", style={"display": "none"}, children=_layout_sazonal()),
            html.Div(id="tmp-evolucao", style={"display": "none"}, children=_layout_evo()),
            html.Div(id="tmp-movimento", style={"display": "none"}, children=_layout_mov()),
        ]
    )


def _layout_panorama():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="tmp-kpis", className="ji-span-12 ji-kpis-tmp"),
            html.Div(id="tmp-insights", className="ji-span-12"),
            chart_card(
                titulo="Evolução processual",
                graph_id="tmp-serie",
                className="ji-span-12",
                descricao="Clique em um período para inspecioná-lo nesta página. Isso não altera os filtros globais.",
                zoom=True,
                dica=dica_g("tmp-serie"),
            ),
            html.Div(id="tmp-foco-txt", className="ji-span-12"),
        ],
    )


def _layout_crescimento():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="tmp-ytd-kpis", className="ji-span-12 ji-kpis-tmp"),
            chart_card(titulo="Acumulado anual equivalente (YTD)", graph_id="tmp-ytd", className="ji-span-6", dica=dica_g("tmp-ytd")),
            chart_card(titulo="Ranking de crescimento interanual", graph_id="tmp-rank-cresc", className="ji-span-6", dica=dica_g("tmp-rank-cresc")),
            chart_card(titulo="Volume × crescimento", graph_id="tmp-quad", className="ji-span-12", descricao="Limiar de volume = mediana das instituições com variação calculável. Tamanho = consignado no período. Não é risco jurídico.", dica=dica_g("tmp-quad")),
            html.Div(id="tmp-tab-cresc", className="ji-span-12"),
        ],
    )


def _layout_sazonal():
    return html.Div(
        className="ji-grid",
        children=[
            chart_card(titulo="Ano × mês (anos civis completos)", graph_id="tmp-saz-heat", className="ji-span-8", dica=dica_g("tmp-saz-heat")),
            chart_card(titulo="Média por mês do calendário", graph_id="tmp-saz-mes", className="ji-span-4", dica=dica_g("tmp-saz-mes")),
            html.Div(id="tmp-tab-anom", className="ji-span-12"),
            chart_card(titulo="Série com períodos atípicos", graph_id="tmp-saz-serie", className="ji-span-12", dica=dica_g("tmp-saz-serie")),
        ],
    )


def _layout_evo():
    return html.Div(
        className="ji-grid",
        children=[
            chart_card(titulo="Assunto × período", graph_id="tmp-ass-heat", className="ji-span-12", descricao="A participação usa o total do recorte no período, não só os assuntos visíveis.", dica=dica_g("tmp-ass-heat")),
            html.Div(id="tmp-tab-ass", className="ji-span-12"),
            chart_card(titulo="UF × período", graph_id="tmp-uf-heat", className="ji-span-8", dica=dica_g("tmp-uf-heat")),
            chart_card(titulo="Variação percentual por UF", graph_id="tmp-uf-mapa", className="ji-span-4", dica=dica_g("tmp-uf-mapa")),
            html.Div(id="tmp-tab-uf", className="ji-span-12"),
        ],
    )


def _layout_mov():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="tmp-mov-kpis", className="ji-span-12 ji-kpis-tmp"),
            chart_card(titulo="Faixas de recência do último movimento", graph_id="tmp-mov-faixas", className="ji-span-6", descricao="Recência = data de referência da capa − último movimento válido. Ausência recente não significa processo encerrado.", dica=dica_g("tmp-mov-faixas")),
            chart_card(titulo="Mediana de dias por instituição", graph_id="tmp-mov-inst", className="ji-span-6", dica=dica_g("tmp-mov-inst")),
            html.Div(id="tmp-tab-mov", className="ji-span-12"),
            html.P("O intervalo ajuizamento → último movimento não é duração total do processo.", className="ji-span-12 ji-meta"),
        ],
    )


def registrar(app: Dash) -> None:
    @app.callback(
        Output("store-tmp-ctrl", "data"),
        Input("tmp-g-mes", "n_clicks"),
        Input("tmp-g-tri", "n_clicks"),
        Input("tmp-g-ano", "n_clicks"),
        Input("tmp-j-12m", "n_clicks"),
        Input("tmp-j-24m", "n_clicks"),
        Input("tmp-j-3a", "n_clicks"),
        Input("tmp-j-5a", "n_clicks"),
        Input("tmp-j-10a", "n_clicks"),
        Input("tmp-j-all", "n_clicks"),
        Input("tmp-j-custom", "n_clicks"),
        Input("tmp-m-ocorr", "n_clicks"),
        Input("tmp-m-unicos", "n_clicks"),
        Input("tmp-s-linha", "n_clicks"),
        Input("tmp-s-barra", "n_clicks"),
        Input("tmp-s-area", "n_clicks"),
        Input("tmp-cmp", "n_clicks"),
        Input("tmp-ma3", "n_clicks"),
        Input("tmp-ma6", "n_clicks"),
        Input("tmp-ma12", "n_clicks"),
        Input("tmp-origem", "n_clicks"),
        Input("tmp-ini", "value"),
        Input("tmp-fim", "value"),
        State("store-tmp-ctrl", "data"),
        prevent_initial_call=True,
    )
    def _ctrl_cb(*args):
        estado = _ctrl(args[-1])
        trig = ctx.triggered_id
        mapa = {
            "tmp-g-mes": ("granularidade", "mes"),
            "tmp-g-tri": ("granularidade", "trimestre"),
            "tmp-g-ano": ("granularidade", "ano"),
            "tmp-j-12m": ("janela", "12m"),
            "tmp-j-24m": ("janela", "24m"),
            "tmp-j-3a": ("janela", "3a"),
            "tmp-j-5a": ("janela", "5a"),
            "tmp-j-10a": ("janela", "10a"),
            "tmp-j-all": ("janela", "all"),
            "tmp-j-custom": ("janela", "custom"),
            "tmp-m-ocorr": ("metrica", "ocorrencias"),
            "tmp-m-unicos": ("metrica", "unicos"),
            "tmp-s-linha": ("modo", "linha"),
            "tmp-s-barra": ("modo", "barra"),
            "tmp-s-area": ("modo", "area"),
        }
        if trig in mapa:
            k, v = mapa[trig]
            estado[k] = v
        elif trig == "tmp-cmp":
            estado["comparar"] = not estado.get("comparar")
        elif trig == "tmp-ma3":
            estado["ma3"] = not estado.get("ma3")
        elif trig == "tmp-ma6":
            estado["ma6"] = not estado.get("ma6")
        elif trig == "tmp-ma12":
            estado["ma12"] = not estado.get("ma12")
        elif trig == "tmp-origem":
            estado["origem"] = not estado.get("origem", True)
        estado["ini"] = args[-3]
        estado["fim"] = args[-2]
        return estado

    @app.callback(
        Output("tmp-g-mes", "className"),
        Output("tmp-g-tri", "className"),
        Output("tmp-g-ano", "className"),
        Output("tmp-j-12m", "className"),
        Output("tmp-j-24m", "className"),
        Output("tmp-j-3a", "className"),
        Output("tmp-j-5a", "className"),
        Output("tmp-j-10a", "className"),
        Output("tmp-j-all", "className"),
        Output("tmp-j-custom", "className"),
        Output("tmp-m-ocorr", "className"),
        Output("tmp-m-unicos", "className"),
        Output("tmp-s-linha", "className"),
        Output("tmp-s-barra", "className"),
        Output("tmp-s-area", "className"),
        Output("tmp-cmp", "className"),
        Output("tmp-ma3", "className"),
        Output("tmp-ma6", "className"),
        Output("tmp-ma12", "className"),
        Output("tmp-origem", "className"),
        Input("store-tmp-ctrl", "data"),
    )
    def _ctrl_cls(ctrl):
        c = _ctrl(ctrl)

        def on(cond):
            return "ji-chip is-active" if cond else "ji-chip"

        return (
            on(c["granularidade"] == "mes"),
            on(c["granularidade"] == "trimestre"),
            on(c["granularidade"] == "ano"),
            on(c["janela"] == "12m"),
            on(c["janela"] == "24m"),
            on(c["janela"] == "3a"),
            on(c["janela"] == "5a"),
            on(c["janela"] == "10a"),
            on(c["janela"] == "all"),
            on(c["janela"] == "custom"),
            on(c["metrica"] == "ocorrencias"),
            on(c["metrica"] == "unicos"),
            on(c["modo"] == "linha"),
            on(c["modo"] == "barra"),
            on(c["modo"] == "area"),
            on(c.get("comparar")),
            on(c.get("ma3")),
            on(c.get("ma6")),
            on(c.get("ma12")),
            on(c.get("origem", True)),
        )

    @app.callback(
        Output("store-tmp-aba", "data"),
        Input({"tipo": "tmp-aba", "aba": "panorama"}, "n_clicks"),
        Input({"tipo": "tmp-aba", "aba": "crescimento"}, "n_clicks"),
        Input({"tipo": "tmp-aba", "aba": "sazonalidade"}, "n_clicks"),
        Input({"tipo": "tmp-aba", "aba": "evolucao"}, "n_clicks"),
        Input({"tipo": "tmp-aba", "aba": "movimento"}, "n_clicks"),
        prevent_initial_call=True,
    )
    def _aba(*_):
        trig = ctx.triggered_id
        if isinstance(trig, dict):
            return trig.get("aba") or "panorama"
        raise PreventUpdate

    @app.callback(
        Output("tmp-panorama", "style"),
        Output("tmp-crescimento", "style"),
        Output("tmp-sazonalidade", "style"),
        Output("tmp-evolucao", "style"),
        Output("tmp-movimento", "style"),
        Output({"tipo": "tmp-aba", "aba": "panorama"}, "className"),
        Output({"tipo": "tmp-aba", "aba": "crescimento"}, "className"),
        Output({"tipo": "tmp-aba", "aba": "sazonalidade"}, "className"),
        Output({"tipo": "tmp-aba", "aba": "evolucao"}, "className"),
        Output({"tipo": "tmp-aba", "aba": "movimento"}, "className"),
        Input("store-tmp-aba", "data"),
    )
    def _mostrar_aba(aba):
        aba = aba or "panorama"
        vis, hid = {"display": "block"}, {"display": "none"}
        estilos = [vis if aba == k else hid for k, _ in _ABAS]
        cls = ["ji-chip is-active" if aba == k else "ji-chip" for k, _ in _ABAS]
        return (*estilos, *cls)

    @app.callback(
        Output("tmp-aviso", "children"),
        Output("tmp-universo", "children"),
        Output("tmp-kpis", "children"),
        Output("tmp-insights", "children"),
        Output("tmp-serie", "figure"),
        Output("tmp-foco-txt", "children"),
        Input("store-filtros", "data"),
        Input("store-tmp-ctrl", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
        Input("store-tmp-aba", "data"),
        Input("tmp-serie", "clickData"),
    )
    def _panorama(filtros, ctrl, tema, pagina, aba, clique):
        if not _pag(pagina) or (aba or "panorama") != "panorama":
            raise PreventUpdate
        tema = tema or "light"
        ctrl = _ctrl(ctrl)
        try:
            data_ref = _data_ref()
            rec = _recorte(filtros, ctrl, data_ref)
            insts = list(rec.get("instituicoes") or [])
            n_inst = len(insts)
            metrica = ctrl["metrica"]
            col = col_metrica(metrica)
            rotulo = _rotulo_metrica(metrica, n_inst)
            total = _CAPA.serie_temporal_total(recorte=rec, granularidade=ctrl["granularidade"])
            if total.empty:
                z = figura_vazia("Nenhum ajuizamento válido nesta janela.", tema=tema)
                return banner("Sem registros na janela local (interseção com os filtros globais)."), _universo(rec, data_ref, ctrl), [], None, z, None
            if n_inst == 1:
                serie = _CAPA.serie_temporal_instituicao(recorte=rec, granularidade=ctrl["granularidade"])
                serie = serie[serie["slug"] == insts[0]]
                plot = serie
            elif n_inst >= 2:
                serie = _CAPA.serie_temporal_instituicao(recorte=rec, granularidade=ctrl["granularidade"])
                serie = serie[serie["slug"].isin(insts)]
                plot = serie
            else:
                serie = total.copy()
                serie["banco_curto"] = "Total"
                plot = serie
            plot = plot.copy()
            if metrica == "unicos" and n_inst != 1:
                # não empilhar únicos
                pass
            if ctrl["modo"] == "area" and (metrica == "unicos" or n_inst <= 1):
                ctrl = {**ctrl, "modo": "linha"}
            cres = serie_crescimento(total, col, ctrl["granularidade"])
            mensal = total if ctrl["granularidade"] == "mes" else _CAPA.serie_temporal_total(recorte=rec, granularidade="mes")
            rec_ytd = recorte_referencia(rec, sem=("periodo_ini", "periodo_fim"))
            mensal_ytd = _CAPA.serie_temporal_total(recorte=rec_ytd, granularidade="mes")
            kpis = _kpis_panorama(total, mensal, mensal_ytd, col, rotulo, rec, data_ref, ctrl, n_inst)
            fig = _figura_serie(plot, total, ctrl, rotulo, tema, data_ref, insts)
            if ctrl.get("comparar"):
                ini, fim = as_date(rec.get("periodo_ini")), as_date(rec.get("periodo_fim"))
                if ini and fim:
                    ia, fa = periodo_equivalente_anterior(ini, fim)
                    t2 = _CAPA.serie_temporal_total(
                        recorte={**rec, "periodo_ini": ia.isoformat(), "periodo_fim": fa.isoformat()},
                        granularidade=ctrl["granularidade"],
                    )
                    if not t2.empty:
                        fig.add_scatter(
                            x=pd.to_datetime(t2["periodo"]),
                            y=t2[col],
                            name=f"Janela anterior ({ia} a {fa})",
                            mode="lines",
                            line=dict(dash="dash", width=2),
                        )
            rank = ranking_crescimento(
                _CAPA.serie_temporal_instituicao(recorte=rec, granularidade=ctrl["granularidade"]),
                col,
                ctrl["granularidade"],
            )
            if not rank.empty:
                rank["banco_curto"] = rank["slug"].map(CURTO_POR_SLUG)
            ins = insights(
                {
                    "pico_periodo": str(total.loc[total[col].idxmax(), "periodo"]) if col in total.columns else None,
                    "pico_valor": float(total[col].max()) if col in total.columns else None,
                },
                rank,
                pd.DataFrame(),
                pd.DataFrame(),
                pd.DataFrame(),
            )
            bloco_i = html.Div(
                [html.Div([html.Strong(i["titulo"] + ". "), html.Span(i["texto"])], className="ji-insight") for i in ins],
                className="ji-insights",
            ) if ins else None
            foco = None
            if clique and clique.get("points"):
                p = clique["points"][0].get("x")
                foco = banner(f"Investigando o período {p} nesta página. Os filtros globais não foram alterados.")
            return None, _universo(rec, data_ref, ctrl), kpis, bloco_i, fig, foco
        except Exception:
            z = figura_vazia("Consulta indisponível.", tema=tema)
            return banner("Consulta indisponível. Verifique APP_ENV=development e o PostgreSQL local.", erro=True), "", [], None, z, None

    @app.callback(
        Output("tmp-ytd-kpis", "children"),
        Output("tmp-ytd", "figure"),
        Output("tmp-rank-cresc", "figure"),
        Output("tmp-quad", "figure"),
        Output("tmp-tab-cresc", "children"),
        Input("store-filtros", "data"),
        Input("store-tmp-ctrl", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
        Input("store-tmp-aba", "data"),
    )
    def _crescimento(filtros, ctrl, tema, pagina, aba):
        if not _pag(pagina) or aba != "crescimento":
            raise PreventUpdate
        tema = tema or "light"
        ctrl = _ctrl(ctrl)
        data_ref = _data_ref()
        rec = _recorte(filtros, ctrl, data_ref)
        col = col_metrica(ctrl["metrica"])
        rotulo = _rotulo_metrica(ctrl["metrica"], len(rec.get("instituicoes") or []))
        rec_ytd = recorte_referencia(rec, sem=("periodo_ini", "periodo_fim"))
        mensal = _CAPA.serie_temporal_total(recorte=rec_ytd, granularidade="mes")
        mensal_janela = _CAPA.serie_temporal_total(recorte=rec, granularidade="mes")
        yt = ytd(mensal, col, data_ref)
        cg = cagr(mensal_janela, col, data_ref)
        inst = _CAPA.serie_temporal_instituicao(recorte=rec, granularidade=ctrl["granularidade"])
        if rec.get("instituicoes"):
            inst = inst[inst["slug"].isin(rec["instituicoes"])]
        rank = ranking_crescimento(inst, col, ctrl["granularidade"])
        if not rank.empty:
            rank["banco_curto"] = rank["slug"].map(CURTO_POR_SLUG)
            cons = inst.groupby("slug")["cons_ocorrencias"].sum() if "cons_ocorrencias" in inst.columns else None
            quad = quadrantes(rank, cons)
        else:
            quad = pd.DataFrame()
        ano = data_ref.year
        atual = mensal.copy()
        atual["periodo"] = pd.to_datetime(atual["periodo"])
        cur = atual[atual["periodo"].dt.year == ano]
        ant = atual[atual["periodo"].dt.year == ano - 1]
        kpis = [
            kpi_card(kpi_id="tmp-ytd-a", titulo="Acumulado atual", valor=_fmt(yt["atual"]), dica=CONTRATOS["ytd"].descricao, complemento=f"Até {yt.get('corte')}", icone="clock", accent="blue"),
            kpi_card(kpi_id="tmp-ytd-b", titulo="Acumulado anterior equivalente", valor=_fmt(yt["anterior"]), dica=CONTRATOS["ytd"].descricao, complemento=f"Até {yt.get('corte_ant')}", icone="clock", accent="cyan"),
            kpi_card(kpi_id="tmp-ytd-d", titulo="Diferença", valor=_fmt(yt.get("abs") or 0) if yt.get("abs") is not None else "—", complemento=_pct(yt.get("pct"), True) if yt.get("status") == "ok" else "Sem base comparável", icone="layout", accent="purple"),
            kpi_card(kpi_id="tmp-cagr", titulo="CAGR", valor=_pct(cg.get("cagr"), True) if cg.get("status") == "ok" else "—", dica="Somente anos civis completos e positivos.", complemento=cg.get("aviso") or (f"{cg.get('ini')}–{cg.get('fim')}" if cg.get("ini") else cg.get("status")), icone="clock", accent="amber"),
        ]
        linhas = []
        for _, r in (rank.head(20) if not rank.empty else pd.DataFrame()).iterrows():
            linhas.append(
                {
                    "Instituição": r.get("banco_curto"),
                    "Atual": r.get("atual"),
                    "Anterior equivalente": r.get("anterior"),
                    "Diferença": r.get("abs"),
                    "Variação %": None if r.get("pct") is None else round(100 * float(r["pct"]), 1),
                    "Situação": r.get("status"),
                }
            )
        tab = tabela_analitica(linhas, [{"name": c, "id": c} for c in (linhas[0].keys() if linhas else [])], "tbl-tmp-cresc", percentuais=["Variação %"]) if linhas else estado("Sem variação com denominador válido.")
        return kpis, acumulado_ytd(cur, ant, col, tema, rotulo), barras_variacao(rank, tema), scatter_quadrantes(quad, tema), tab

    @app.callback(
        Output("tmp-saz-heat", "figure"),
        Output("tmp-saz-mes", "figure"),
        Output("tmp-saz-serie", "figure"),
        Output("tmp-tab-anom", "children"),
        Input("store-filtros", "data"),
        Input("store-tmp-ctrl", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
        Input("store-tmp-aba", "data"),
    )
    def _sazonal(filtros, ctrl, tema, pagina, aba):
        if not _pag(pagina) or aba != "sazonalidade":
            raise PreventUpdate
        tema = tema or "light"
        ctrl = _ctrl(ctrl)
        data_ref = _data_ref()
        rec = _recorte(filtros, ctrl, data_ref)
        col = col_metrica(ctrl["metrica"])
        rotulo = _rotulo_metrica(ctrl["metrica"], len(rec.get("instituicoes") or []))
        mensal = _CAPA.serie_temporal_total(recorte=rec, granularidade="mes")
        heat = heatmap_sazonal(mensal, col, data_ref)
        cal = media_mensal_calendario(mensal, col, data_ref)
        fig_cal = figura_vazia("Sem padrão sazonal elegível.", tema=tema)
        if not cal.empty:
            import plotly.express as px
            fig_cal = px.bar(cal, x="mes", y="media", labels={"mes": "Mês", "media": rotulo})
            from jusbr_analises.viz.tema import aplicar
            fig_cal = aplicar(fig_cal, tema=tema)
        anom = anomalías_mad(mensal, col, data_ref, "mes")
        fig_s = serie_temporal_fig(mensal.assign(banco_curto="Total"), tema=tema, metrica=ctrl["metrica"], modo="linha", rotulo=rotulo)
        if not anom.empty:
            fig_s.add_scatter(
                x=pd.to_datetime(anom["periodo"]),
                y=anom["observado"],
                mode="markers",
                name="Atípico",
                marker=dict(size=11, color="#EA580C", symbol="diamond"),
            )
        linhas = []
        for _, r in anom.iterrows():
            linhas.append(
                {
                    "Período": r["periodo"],
                    "Instituição": "Recorte agregado",
                    "Observado": r["observado"],
                    "Referência": r["referencia"],
                    "Diferença": r["abs"],
                    "Diferença %": None if r["pct"] is None else round(100 * float(r["pct"]), 1),
                    "Escore": None if r["z"] is None else round(float(r["z"]), 2),
                    "Volume pequeno": "sim" if r["volume_pequeno"] else "não",
                    "Limitações": r["janela"],
                }
            )
        tab = tabela_analitica(linhas, [{"name": c, "id": c} for c in (linhas[0].keys() if linhas else [])], "tbl-tmp-anom", percentuais=["Diferença %"], decimais=["Escore", "Referência"]) if linhas else estado("Nenhum período atípico com a regra MAD (mín. 12 meses completos, limiar 3,5).")
        return heatmap_ano_mes(heat, tema, rotulo), fig_cal, fig_s, tab

    @app.callback(
        Output("tmp-ass-heat", "figure"),
        Output("tmp-tab-ass", "children"),
        Output("tmp-uf-heat", "figure"),
        Output("tmp-uf-mapa", "figure"),
        Output("tmp-tab-uf", "children"),
        Input("store-filtros", "data"),
        Input("store-tmp-ctrl", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
        Input("store-tmp-aba", "data"),
    )
    def _evo(filtros, ctrl, tema, pagina, aba):
        if not _pag(pagina) or aba != "evolucao":
            raise PreventUpdate
        tema = tema or "light"
        ctrl = _ctrl(ctrl)
        data_ref = _data_ref()
        rec = _recorte(filtros, ctrl, data_ref)
        col = col_metrica(ctrl["metrica"])
        rotulo = _rotulo_metrica(ctrl["metrica"], len(rec.get("instituicoes") or []))
        ass = _CAPA.serie_temporal_assunto(recorte=rec, granularidade=ctrl["granularidade"], limite=12)
        ufs = _CAPA.serie_temporal_uf(recorte=rec, granularidade=ctrl["granularidade"])
        idx = "assunto_folha" if ass is not None and not ass.empty and "assunto_folha" in ass.columns else "assunto"
        fig_a = heatmap_dim_periodo(ass, idx, tema, rotulo, col if col in (ass.columns if ass is not None and not ass.empty else []) else "ocorrencias")
        rank_a = ranking_dim(ass, idx, col, ctrl["granularidade"])
        linhas_a = _linhas_rank(rank_a, "Assunto")
        tab_a = tabela_analitica(linhas_a, [{"name": c, "id": c} for c in (linhas_a[0].keys() if linhas_a else [])], "tbl-tmp-ass", percentuais=["Variação %"]) if linhas_a else estado("Sem evolução de assunto.")
        fig_u = heatmap_dim_periodo(ufs, "uf", tema, rotulo, col if ufs is not None and not ufs.empty and col in ufs.columns else "ocorrencias")
        rank_u = ranking_dim(ufs, "uf", col, ctrl["granularidade"])
        fig_m = mapa_variacao(rank_u.rename(columns={"dim": "uf"}) if not rank_u.empty and "uf" not in rank_u.columns else rank_u, tema)
        linhas_u = _linhas_rank(rank_u, "UF")
        tab_u = tabela_analitica(linhas_u, [{"name": c, "id": c} for c in (linhas_u[0].keys() if linhas_u else [])], "tbl-tmp-uf", percentuais=["Variação %"]) if linhas_u else estado("Sem UF estadual no recorte.")
        return fig_a, tab_a, fig_u, fig_m, tab_u

    @app.callback(
        Output("tmp-mov-kpis", "children"),
        Output("tmp-mov-faixas", "figure"),
        Output("tmp-mov-inst", "figure"),
        Output("tmp-tab-mov", "children"),
        Input("store-filtros", "data"),
        Input("store-tmp-ctrl", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
        Input("store-tmp-aba", "data"),
    )
    def _mov(filtros, ctrl, tema, pagina, aba):
        if not _pag(pagina) or aba != "movimento":
            raise PreventUpdate
        tema = tema or "light"
        data_ref = _data_ref()
        rec = {**VAZIO, **(filtros or {})}
        df = _CAPA.recencia_movimento(recorte=rec, data_ref=data_ref.isoformat())
        if df.empty:
            z = figura_vazia("Sem movimento válido.", tema=tema)
            return [], z, z, estado("Sem último movimento válido no recorte global.")
        faixas = [
            ("Até 30 dias", int(df["f_30"].sum())),
            ("31 a 90", int(df["f_90"].sum())),
            ("91 a 180", int(df["f_180"].sum())),
            ("181 a 365", int(df["f_365"].sum())),
            ("366 a 730", int(df["f_730"].sum())),
            ("Mais de 730", int(df["f_730m"].sum())),
        ]
        fx = pd.DataFrame(faixas, columns=["faixa", "n"])
        p50 = pd.to_numeric(df["p50"], errors="coerce")
        med = float(p50.median()) if p50.notna().any() else None
        kpis = [
            kpi_card(kpi_id="tmp-mov-p50", titulo="Mediana de dias desde o último movimento", valor=_fmt(med) if med is not None else "—", complemento=f"Referência da capa: {data_ref.isoformat()}", dica="Exclui datas futuras, anteriores a 1990 e movimento antes do ajuizamento.", icone="clock", accent="blue"),
            kpi_card(kpi_id="tmp-mov-p25", titulo="P25 · P75 · P90", valor=f"{_fmt(df['p25'].median())} · {_fmt(df['p75'].median())} · {_fmt(df['p90'].median())}", icone="layout", accent="cyan"),
            kpi_card(kpi_id="tmp-mov-int", titulo="Mediana ajuizamento → movimento", valor=_fmt(df["med_intervalo_dias"].median()), complemento="Não é duração total do processo.", icone="file", accent="amber"),
            kpi_card(kpi_id="tmp-mov-sem", titulo="Sem movimento / futuro", valor=f"{_fmt(df['sem_mov'].sum())} / {_fmt(df['mov_futuro'].sum())}", icone="shield", accent="purple"),
        ]
        import plotly.express as px
        from jusbr_analises.viz.tema import aplicar
        inst = df.dropna(subset=["p50"]).sort_values("p50")
        fig_i = px.bar(inst, x="p50", y="banco_curto", orientation="h", labels={"p50": "Mediana de dias", "banco_curto": "Instituição"})
        fig_i = aplicar(fig_i, tema=tema)
        fig_i.update_layout(height=max(200, 28 * len(inst) + 64), margin=dict(l=96, r=16, t=8, b=40))
        linhas = []
        for _, r in df.iterrows():
            linhas.append(
                {
                    "Instituição": r.get("banco_curto"),
                    "Com movimento válido": int(r.get("com_mov_valido") or 0),
                    "Sem movimento": int(r.get("sem_mov") or 0),
                    "Futuro": int(r.get("mov_futuro") or 0),
                    "P25": r.get("p25"),
                    "P50": r.get("p50"),
                    "P75": r.get("p75"),
                    "P90": r.get("p90"),
                    "Intervalo mediano (dias)": r.get("med_intervalo_dias"),
                }
            )
        tab = tabela_analitica(linhas, [{"name": c, "id": c} for c in linhas[0].keys()], "tbl-tmp-mov", decimais=["P25", "P50", "P75", "P90", "Intervalo mediano (dias)"])
        return kpis, barras_faixas(fx, tema), fig_i, tab


def ranking_dim(df: pd.DataFrame, dim: str, col: str, granularidade: str) -> pd.DataFrame:
    if df is None or df.empty or dim not in df.columns:
        return pd.DataFrame()
    tmp = df.rename(columns={dim: "slug"}) if dim != "slug" else df
    # reuse lag logic per dimension
    linhas = []
    lag = {"mes": 12, "trimestre": 4, "ano": 1}[granularidade]
    for chave, g in df.groupby(dim):
        g = g.sort_values("periodo")
        if len(g) <= lag:
            continue
        a, b = g.iloc[-1], g.iloc[-1 - lag]
        var = variacao(a[col] if col in a else a.get("ocorrencias"), b[col] if col in b else b.get("ocorrencias"))
        linhas.append({"uf": chave, "dim": chave, dim: chave, "atual": float(a[col] if col in a else a.get("ocorrencias") or 0), "anterior": float(b[col] if col in b else 0), "abs": var["abs"], "pct": var["pct"], "status": var["status"]})
    return pd.DataFrame(linhas)


def _linhas_rank(rank: pd.DataFrame, nome: str) -> list[dict]:
    if rank is None or rank.empty:
        return []
    out = []
    for _, r in rank.sort_values("abs", ascending=False).head(20).iterrows():
        out.append(
            {
                nome: r.get("dim") or r.get("uf") or r.get("assunto_folha"),
                "Atual": r.get("atual"),
                "Anterior equivalente": r.get("anterior"),
                "Diferença": r.get("abs"),
                "Variação %": None if r.get("pct") is None else round(100 * float(r["pct"]), 1),
            }
        )
    return out


def _universo(rec, data_ref, ctrl) -> str:
    inst = rec.get("instituicoes") or []
    perfil = "Panorama agregado." if not inst else ("Perfil de " + ", ".join(CURTO_POR_SLUG.get(s, s) for s in inst) + ".")
    return (
        f"{perfil} Data de referência da capa: {data_ref.isoformat()}. "
        f"Janela {rec.get('periodo_ini')} a {rec.get('periodo_fim')} (interseção com o ajuizamento global). "
        f"Granularidade {ctrl.get('granularidade')}. Ajuizamentos <1990 ou futuros ficam de fora. Sem ticket médio: a capa local não tem valor monetário."
    )


def _kpis_panorama(total, mensal, mensal_ytd, col, rotulo, rec, data_ref, ctrl, n_inst):
    s = total.copy()
    s["periodo"] = pd.to_datetime(s["periodo"]).dt.date
    vol = float(s[col].sum()) if col in s.columns else 0
    n_per = int(len(s))
    cres = serie_crescimento(total, col, ctrl["granularidade"])
    last = None
    if not cres.empty:
        for i in range(len(cres) - 1, -1, -1):
            row = cres.iloc[i]
            p = as_date(row["periodo"])
            if p and not periodo_incompleto(p, ctrl["granularidade"], data_ref):
                last = row
                break
        if last is None:
            last = cres.iloc[-1]
    yoy = last.get("yoy_pct") if last is not None else None
    mom = last.get("mom_pct") if last is not None and ctrl["granularidade"] == "mes" else None
    mm = mensal.copy()
    mm["periodo"] = pd.to_datetime(mm["periodo"]).dt.date
    media = float(mm[col].mean()) if not mm.empty else None
    mediana = float(mm[col].median()) if not mm.empty else None
    pico_i = mm[col].idxmax() if not mm.empty else None
    pico_p = str(mm.loc[pico_i, "periodo"]) if pico_i is not None else "—"
    pico_v = float(mm.loc[pico_i, col]) if pico_i is not None else None
    yt = ytd(mensal_ytd, col, data_ref)
    dica = DICA_PROC_INST if n_inst == 1 else (DICA_UNICOS if col == "cnj_unicos" else DICA_OCORRENCIAS)
    unicos = float(s["cnj_unicos"].sum()) if "cnj_unicos" in s.columns and col != "cnj_unicos" else None
    # soma de únicos por período NÃO é o total único da janela — omitir soma; o total único só via query total da janela (já é COUNT DISTINCT por período). KPI de únicos no período usa soma só para ocorrências.
    vol_txt = _fmt(vol)
    extra_unicos = None
    if col == "ocorrencias":
        extra_unicos = f"Processos únicos não são a soma dos CNJs por período."
    return [
        kpi_card(kpi_id="tmp-vol", titulo=rotulo + " no período", valor=vol_txt, dica=dica, complemento=f"{n_per} períodos · {rec.get('periodo_ini')} a {rec.get('periodo_fim')}", icone="file", accent="blue"),
        kpi_card(kpi_id="tmp-yoy", titulo="Crescimento interanual", valor=_pct(yoy, True) if last is not None and last.get("equiv_ano") not in (None, 0) and pd.notna(yoy) else "—", dica=CONTRATOS["yoy"].descricao, complemento="Vs período equivalente do ano anterior" if yoy is not None and pd.notna(yoy) else "Sem base comparável", icone="clock", accent="cyan"),
        kpi_card(kpi_id="tmp-mom", titulo="MoM / média / mediana mensal", valor=_pct(mom, True) if mom is not None and pd.notna(mom) else "—", complemento=f"Média {_fmt(media)} · mediana {_fmt(mediana)}", icone="layout", accent="purple"),
        kpi_card(kpi_id="tmp-pico", titulo="Mês de maior volume", valor=_fmt(pico_v), complemento=str(pico_p), icone="clock", accent="amber"),
        kpi_card(kpi_id="tmp-acc", titulo="Acumulado no ano (YTD)", valor=_fmt(yt["atual"]), complemento=_pct(yt.get("pct"), True) if yt.get("status") == "ok" else "Sem base comparável", dica=CONTRATOS["ytd"].descricao, icone="file", accent="green"),
        kpi_card(kpi_id="tmp-nper", titulo="Períodos observados", valor=_fmt(n_per), complemento=extra_unicos or f"Ref. {data_ref.isoformat()}", icone="shield", accent="cyan"),
    ]


def _figura_serie(plot, total, ctrl, rotulo, tema, data_ref, insts):
    gran = ctrl["granularidade"]
    incompletos = []
    if gran == "mes" and not total.empty:
        for p in pd.to_datetime(total["periodo"]).dt.date:
            if periodo_incompleto(p, "mes", data_ref):
                incompletos.append(p)
    empilhar = ctrl["modo"] == "area" and ctrl["metrica"] != "unicos" and len(insts) != 1
    fig = serie_temporal_fig(
        plot,
        tema=tema,
        metrica=ctrl["metrica"],
        modo=ctrl["modo"],
        rotulo=rotulo,
        destaque=[CURTO_POR_SLUG.get(s, s) for s in insts] if len(insts) == 1 else None,
        incompletos=incompletos,
        empilhar=empilhar,
    )
    if gran == "mes" and not plot.empty and "ocorrencias" in plot.columns:
        base = plot.groupby("periodo", as_index=False)[col_metrica(ctrl["metrica"])].sum() if "banco_curto" in plot.columns else plot
        col = col_metrica(ctrl["metrica"])
        if col not in base.columns:
            return fig
        mm = media_movel(base, col)
        if not ctrl.get("origem", True):
            fig.data = ()
        from jusbr_analises.viz.tema import aplicar
        for k, flag in ((3, "ma3"), (6, "ma6"), (12, "ma12")):
            if ctrl.get(flag) and f"ma{k}" in mm.columns:
                fig.add_scatter(x=pd.to_datetime(mm["periodo"]), y=mm[f"ma{k}"], name=f"Média móvel {k} meses", mode="lines", line=dict(dash="dot", width=2))
        fig = aplicar(fig, tema=tema)
    return fig
