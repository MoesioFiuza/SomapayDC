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
from app.nomenclatura import (
    DICA_CONS,
    DICA_HHI,
    DICA_OCORRENCIAS,
    DICA_UNICOS,
    OCORRENCIAS_PROC,
    PROCESSOS_UNICOS,
)
from jusbr_analises import CapaAnalise
from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.indices import VOLUME_PEQUENO
from jusbr_analises.processos import (
    EXPORT_LIMITE,
    cobertura_media,
    csv_recorte,
    diversidade,
    matriz_similaridade,
    similaridade_cosseno,
)
from jusbr_analises.queries import EXPORT_LIMITE as Q_EXPORT
from jusbr_analises.viz.figuras import figura_vazia
from jusbr_analises.viz.processos import (
    barras_ranking,
    empilhado_inst,
    heatmap_cruzado,
    heatmap_iep,
    heatmap_sim,
    linhas_serie,
    scatter_iep,
    sunburst_cadeia,
)

_CAPA = CapaAnalise()
_ABAS = [
    ("panorama", "Panorama processual"),
    ("assuntos", "Assuntos processuais"),
    ("classes", "Classes processuais"),
    ("tribunais", "Tribunais e órgãos"),
    ("explorador", "Explorador"),
]
_CTRL0 = {
    "aba": "panorama",
    "top_n": 10,
    "pct": False,
    "cruz_modo": "n",
    "gran": "ano",
    "exp_modo": "ocorrencia",
    "pagina": 1,
    "tam": 25,
    "ordem": "ajuiz",
    "desc": True,
}
_LOCAL0 = {
    "classes": [],
    "tribunais": [],
    "orgao": "",
    "tpu": "",
    "capa": None,
    "recencia": None,
    "cnj": "",
}
_LOCAIS = set(_LOCAL0)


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
    return (p or "") == "processos"


def _ctrl(raw) -> dict:
    return {**_CTRL0, **(raw or {})}


def fundir(globais: dict | None, locais: dict | None) -> dict:
    rec = dict(globais or {})
    rec.pop("geracao", None)
    for k, v in (locais or {}).items():
        if k not in _LOCAIS:
            continue
        if v in (None, "", [], False):
            continue
        rec[k] = v
    return rec


def _rotulos(df: pd.DataFrame, coluna: str) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    out = df.copy()
    if coluna == "assunto" and "assunto_folha" in out.columns:
        out["rotulo"] = out["assunto_folha"].fillna(out.get("assunto"))
    elif coluna == "classe" and "classe_nome" in out.columns:
        out["rotulo"] = out["classe_nome"].fillna(out.get("classe"))
    elif coluna == "ramo" and "ramo_rotulo" in out.columns:
        out["rotulo"] = out["ramo_rotulo"]
    elif "rotulo" not in out.columns:
        out["rotulo"] = out.iloc[:, 0]
    return out


def layout_processos() -> html.Div:
    return html.Div(
        [
            dcc.Store(id="store-proc-ctrl", data=_CTRL0),
            dcc.Store(id="store-proc-local", data=_LOCAL0),
            dcc.Store(id="store-proc-detalhe"),
            dcc.Download(id="proc-download"),
            page_header(
                titulo="Processos",
                lede="Investigação da capa processual no recorte atual. Associação institucional pela pesquisa de CNPJ, não polo comprovado. Sem ticket médio nesta base.",
            ),
            html.Div(
                className="ji-filtros-locais",
                children=[
                    html.P("Filtros desta página (não alteram Visão geral, Instituições, Geografia nem Temporal)", className="ji-local-kicker"),
                    html.Div(
                        className="ji-local-grid",
                        children=[
                            dcc.Dropdown(id="proc-f-classe", multi=True, placeholder="Classe processual", className="ji-dd"),
                            dcc.Dropdown(id="proc-f-trib", multi=True, placeholder="Tribunal", className="ji-dd"),
                            dcc.Input(id="proc-f-orgao", type="search", placeholder="Órgão julgador (texto)", debounce=True, className="ji-input"),
                            dcc.Input(id="proc-f-tpu", type="search", placeholder="Código TPU", debounce=True, className="ji-input"),
                            dcc.Dropdown(
                                id="proc-f-capa",
                                className="ji-dd",
                                placeholder="Completude da capa",
                                options=[
                                    {"label": "Todas", "value": ""},
                                    {"label": "Capa completa", "value": "completa"},
                                    {"label": "Capa incompleta (mais trâmite)", "value": "incompleta"},
                                ],
                            ),
                            dcc.Dropdown(
                                id="proc-f-rec",
                                className="ji-dd",
                                placeholder="Faixa de recência do último movimento",
                                options=[
                                    {"label": "Todas", "value": ""},
                                    {"label": "Até 30 dias", "value": "0_30"},
                                    {"label": "31 a 90 dias", "value": "31_90"},
                                    {"label": "91 a 180 dias", "value": "91_180"},
                                    {"label": "181 a 365 dias", "value": "181_365"},
                                    {"label": "Mais de 365 dias", "value": "365mais"},
                                    {"label": "Sem movimento", "value": "sem_mov"},
                                ],
                            ),
                            dcc.Input(id="proc-f-cnj", type="search", placeholder="CNJ (com ou sem máscara)", debounce=True, className="ji-input"),
                            html.Button("Limpar locais", id="proc-f-limpar", n_clicks=0, type="button", className="ji-btn ji-btn-ghost"),
                        ],
                    ),
                ],
            ),
            html.Div(className="ji-tabs", children=[_chip(r, {"tipo": "proc-aba", "aba": k}, k == "panorama") for k, r in _ABAS]),
            html.Div(id="proc-aviso"),
            html.Div(id="proc-panorama", children=_lay_panorama()),
            html.Div(id="proc-assuntos", style={"display": "none"}, children=_lay_assuntos()),
            html.Div(id="proc-classes", style={"display": "none"}, children=_lay_classes()),
            html.Div(id="proc-tribunais", style={"display": "none"}, children=_lay_trib()),
            html.Div(id="proc-explorador", style={"display": "none"}, children=_lay_exp()),
            html.Div(id="proc-drawer", className="ji-drawer"),
        ]
    )


def _lay_panorama():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="proc-kpis", className="ji-span-12"),
            chart_card(titulo="Principais assuntos", graph_id="proc-p-ass", className="ji-span-6", dica=dica_g("proc-p-ass")),
            chart_card(titulo="Principais classes", graph_id="proc-p-cls", className="ji-span-6", dica=dica_g("proc-p-cls")),
            chart_card(titulo="Ramo da Justiça", graph_id="proc-p-ramo", className="ji-span-4", dica=dica_g("proc-p-ramo")),
            chart_card(titulo="Tribunais", graph_id="proc-p-trib", className="ji-span-8", dica=dica_g("proc-p-trib")),
            chart_card(titulo="Composição por instituição", graph_id="proc-p-inst", className="ji-span-12", descricao="Cada ocorrência tem um assunto na capa; as barras somam 100% das ocorrências da instituição.", dica=dica_g("proc-p-inst")),
            html.Div(id="proc-p-qual", className="ji-span-6"),
            html.Div(id="proc-p-div", className="ji-span-6"),
            html.Div(id="proc-p-sim", className="ji-span-12"),
            chart_card(titulo="Similaridade de perfil (assuntos)", graph_id="proc-p-simfig", className="ji-span-12", descricao="Cosseno entre participações. Não indica os mesmos processos.", dica=dica_g("proc-p-simfig")),
            html.Div(id="proc-p-ticket", className="ji-span-12"),
        ],
    )


def _lay_assuntos():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    html.Span("Top N", className="ji-meta"),
                    _chip("5", "proc-n5"),
                    _chip("10", "proc-n10", True),
                    _chip("15", "proc-n15"),
                    _chip("20", "proc-n20"),
                    html.Span("Exibição", className="ji-meta"),
                    _chip("Absoluto", "proc-abs", True),
                    _chip("Percentual", "proc-pct"),
                ],
            ),
            html.Div(id="proc-a-div", className="ji-span-12"),
            chart_card(titulo="Ranking de assuntos", graph_id="proc-a-rank", className="ji-span-8", dica=dica_g("proc-a-rank")),
            html.Div(id="proc-a-tab", className="ji-span-4"),
            chart_card(titulo="Assunto × instituição", graph_id="proc-a-inst", className="ji-span-12", dica=dica_g("proc-a-inst")),
            chart_card(titulo="Assunto × UF", graph_id="proc-a-uf", className="ji-span-6", descricao="Só registros com UF preenchida.", dica=dica_g("proc-a-uf")),
            chart_card(titulo="Assunto × tribunal", graph_id="proc-a-trib", className="ji-span-6", dica=dica_g("proc-a-trib")),
            chart_card(titulo="Evolução dos principais assuntos", graph_id="proc-a-serie", className="ji-span-12", zoom=True, dica=dica_g("proc-a-serie")),
            chart_card(titulo="Hierarquia TPU (quando a cadeia existir)", graph_id="proc-a-sun", className="ji-span-6", dica=dica_g("proc-a-sun")),
            html.Div(id="proc-a-iep-txt", className="ji-span-6"),
            chart_card(titulo="IEP instituição × assunto", graph_id="proc-a-iep", className="ji-span-12", dica=dica_g("proc-a-iep")),
            chart_card(titulo="Volume × IEP", graph_id="proc-a-disp", className="ji-span-12", dica=dica_g("proc-a-disp")),
            html.Div(id="proc-a-iep-tab", className="ji-span-12"),
        ],
    )


def _lay_classes():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="proc-c-div", className="ji-span-12"),
            chart_card(titulo="Ranking de classes", graph_id="proc-c-rank", className="ji-span-8", dica=dica_g("proc-c-rank")),
            html.Div(id="proc-c-tab", className="ji-span-4"),
            chart_card(titulo="Classe × instituição", graph_id="proc-c-inst", className="ji-span-12", dica=dica_g("proc-c-inst")),
            chart_card(titulo="Classe × UF", graph_id="proc-c-uf", className="ji-span-6", dica=dica_g("proc-c-uf")),
            chart_card(titulo="Classe × tribunal", graph_id="proc-c-trib", className="ji-span-6", dica=dica_g("proc-c-trib")),
            chart_card(titulo="Evolução das principais classes", graph_id="proc-c-serie", className="ji-span-12", zoom=True, dica=dica_g("proc-c-serie")),
            html.P("Cruzamento assunto × classe — modos com denominador explícito. Não é o futuro módulo de processos compartilhados.", className="ji-span-12 ji-meta"),
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    _chip("Volume", "proc-x-n", True),
                    _chip("% no assunto", "proc-x-a"),
                    _chip("% na classe", "proc-x-c"),
                    _chip("% no recorte", "proc-x-u"),
                ],
            ),
            chart_card(titulo="Assunto × classe", graph_id="proc-c-heat", className="ji-span-12", dica=dica_g("proc-c-heat")),
            html.Div(id="proc-c-xtab", className="ji-span-12"),
        ],
    )


def _lay_trib():
    return html.Div(
        className="ji-grid",
        children=[
            html.P("Drill-down: clique em um ramo, tribunal ou órgão para filtrar localmente. Não infere município nem UF federal.", className="ji-span-12 ji-meta"),
            chart_card(titulo="Ramo da Justiça", graph_id="proc-t-ramo", className="ji-span-4", dica=dica_g("proc-t-ramo")),
            chart_card(titulo="Tribunais", graph_id="proc-t-trib", className="ji-span-8", dica=dica_g("proc-t-trib")),
            chart_card(titulo="Órgãos julgadores", graph_id="proc-t-org", className="ji-span-12", dica=dica_g("proc-t-org")),
            chart_card(titulo="Tribunal × instituição", graph_id="proc-t-inst", className="ji-span-12", dica=dica_g("proc-t-inst")),
            chart_card(titulo="Assuntos predominantes por tribunal", graph_id="proc-t-ass", className="ji-span-6", dica=dica_g("proc-t-ass")),
            chart_card(titulo="Classes predominantes por tribunal", graph_id="proc-t-cls", className="ji-span-6", dica=dica_g("proc-t-cls")),
            chart_card(titulo="Ajuizamentos por tribunal", graph_id="proc-t-serie", className="ji-span-12", zoom=True, dica=dica_g("proc-t-serie")),
            html.Button("Ver processos deste recorte", id="proc-t-exp", n_clicks=0, type="button", className="ji-btn ji-span-12"),
            html.Div(id="proc-t-coorte", className="ji-span-12"),
        ],
    )


def _lay_exp():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    _chip("Ocorrências (instituição × CNJ)", "proc-e-ocr", True),
                    _chip("CNJ distinto", "proc-e-cnj"),
                    html.Span("Página", className="ji-meta"),
                    dcc.Input(id="proc-e-pag", type="number", min=1, value=1, className="ji-input"),
                    dcc.Dropdown(
                        id="proc-e-tam",
                        className="ji-dd",
                        value=25,
                        clearable=False,
                        options=[{"label": f"{n} linhas", "value": n} for n in (25, 50, 100)],
                    ),
                    dcc.Dropdown(
                        id="proc-e-ord",
                        className="ji-dd",
                        value="ajuiz",
                        clearable=False,
                        options=[
                            {"label": "Ajuizamento", "value": "ajuiz"},
                            {"label": "Último movimento", "value": "mov"},
                            {"label": "CNJ", "value": "cnj"},
                            {"label": "Tribunal", "value": "tribunal"},
                            {"label": "Classe", "value": "classe"},
                        ],
                    ),
                    html.Button("Exportar CSV (máx. 5.000)", id="proc-e-csv", n_clicks=0, type="button", className="ji-btn"),
                ],
            ),
            html.Div(id="proc-e-meta", className="ji-span-12"),
            html.Div(id="proc-e-tab", className="ji-span-12"),
        ],
    )


def registrar(app: Dash) -> None:
    @app.callback(
        Output("store-proc-ctrl", "data"),
        Input({"tipo": "proc-aba", "aba": "panorama"}, "n_clicks"),
        Input({"tipo": "proc-aba", "aba": "assuntos"}, "n_clicks"),
        Input({"tipo": "proc-aba", "aba": "classes"}, "n_clicks"),
        Input({"tipo": "proc-aba", "aba": "tribunais"}, "n_clicks"),
        Input({"tipo": "proc-aba", "aba": "explorador"}, "n_clicks"),
        Input("proc-n5", "n_clicks"),
        Input("proc-n10", "n_clicks"),
        Input("proc-n15", "n_clicks"),
        Input("proc-n20", "n_clicks"),
        Input("proc-abs", "n_clicks"),
        Input("proc-pct", "n_clicks"),
        Input("proc-x-n", "n_clicks"),
        Input("proc-x-a", "n_clicks"),
        Input("proc-x-c", "n_clicks"),
        Input("proc-x-u", "n_clicks"),
        Input("proc-e-ocr", "n_clicks"),
        Input("proc-e-cnj", "n_clicks"),
        Input("proc-t-exp", "n_clicks"),
        Input("proc-e-pag", "value"),
        Input("proc-e-tam", "value"),
        Input("proc-e-ord", "value"),
        State("store-proc-ctrl", "data"),
        prevent_initial_call=True,
    )
    def _ctrl_cb(*args):
        estado = _ctrl(args[-1])
        trig = ctx.triggered_id
        if isinstance(trig, dict) and trig.get("tipo") == "proc-aba":
            estado["aba"] = trig.get("aba") or "panorama"
            estado["pagina"] = 1
            return estado
        mapa = {
            "proc-n5": ("top_n", 5),
            "proc-n10": ("top_n", 10),
            "proc-n15": ("top_n", 15),
            "proc-n20": ("top_n", 20),
            "proc-abs": ("pct", False),
            "proc-pct": ("pct", True),
            "proc-x-n": ("cruz_modo", "n"),
            "proc-x-a": ("cruz_modo", "assunto"),
            "proc-x-c": ("cruz_modo", "classe"),
            "proc-x-u": ("cruz_modo", "universo"),
            "proc-e-ocr": ("exp_modo", "ocorrencia"),
            "proc-e-cnj": ("exp_modo", "cnj"),
            "proc-t-exp": ("aba", "explorador"),
        }
        if not isinstance(trig, dict) and trig in mapa:
            k, v = mapa[trig]
            estado[k] = v
            if k in {"exp_modo", "aba"}:
                estado["pagina"] = 1
        estado["pagina"] = int(args[-4] or 1)
        estado["tam"] = int(args[-3] or 25)
        estado["ordem"] = args[-2] or "ajuiz"
        if trig in {"proc-e-tam", "proc-e-ord", "proc-e-ocr", "proc-e-cnj"}:
            estado["pagina"] = 1
        return estado

    @app.callback(
        Output("store-proc-local", "data", allow_duplicate=True),
        Input("proc-f-classe", "value"),
        Input("proc-f-trib", "value"),
        Input("proc-f-orgao", "value"),
        Input("proc-f-tpu", "value"),
        Input("proc-f-capa", "value"),
        Input("proc-f-rec", "value"),
        Input("proc-f-cnj", "value"),
        Input("proc-f-limpar", "n_clicks"),
        prevent_initial_call=True,
    )
    def _local(cls, trib, orgao, tpu, capa, rec, cnj, _limpar):
        if ctx.triggered_id == "proc-f-limpar":
            return _LOCAL0
        return {
            "classes": cls or [],
            "tribunais": trib or [],
            "orgao": orgao or "",
            "tpu": tpu or "",
            "capa": capa or None,
            "recencia": rec or None,
            "cnj": cnj or "",
        }

    @app.callback(
        Output("proc-panorama", "style"),
        Output("proc-assuntos", "style"),
        Output("proc-classes", "style"),
        Output("proc-tribunais", "style"),
        Output("proc-explorador", "style"),
        Input("store-proc-ctrl", "data"),
    )
    def _vis_abas(ctrl):
        aba = _ctrl(ctrl)["aba"]
        vis, hid = {"display": "block"}, {"display": "none"}
        return (
            vis if aba == "panorama" else hid,
            vis if aba == "assuntos" else hid,
            vis if aba == "classes" else hid,
            vis if aba == "tribunais" else hid,
            vis if aba == "explorador" else hid,
        )

    @app.callback(
        Output("proc-f-classe", "options"),
        Output("proc-f-trib", "options"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
    )
    def _dims(pagina, filtros):
        if not _pag(pagina):
            raise PreventUpdate
        rec = dict(filtros or VAZIO)
        rec.pop("geracao", None)
        try:
            cls = _CAPA.dim_classes(rec)
            trib = _CAPA.dim_tribunais(rec)
        except Exception:
            return [], []
        oc = [{"label": f"{r.valor} ({_fmt(r.n)})", "value": r.valor} for r in cls.itertuples()]
        ot = [{"label": f"{r.valor} ({_fmt(r.n)})", "value": r.valor} for r in trib.itertuples()]
        return oc, ot

    @app.callback(
        Output("proc-aviso", "children"),
        Output("proc-kpis", "children"),
        Output("proc-p-ass", "figure"),
        Output("proc-p-cls", "figure"),
        Output("proc-p-ramo", "figure"),
        Output("proc-p-trib", "figure"),
        Output("proc-p-inst", "figure"),
        Output("proc-p-qual", "children"),
        Output("proc-p-div", "children"),
        Output("proc-p-sim", "children"),
        Output("proc-p-simfig", "figure"),
        Output("proc-p-ticket", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-proc-local", "data"),
        Input("store-proc-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _panorama(pagina, filtros, local, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "panorama":
            raise PreventUpdate
        tema = tema or "light"
        rec = fundir(filtros, local)
        vazio = figura_vazia(tema=tema)
        try:
            pan = _CAPA.panorama_processual(rec)
        except Exception as e:
            return banner(f"Consulta indisponível: {e}", True), [], vazio, vazio, vazio, vazio, vazio, None, None, None, vazio, None
        if pan.empty or int(pan.iloc[0]["ocorrencias"] or 0) == 0:
            msg = banner("Nenhuma ocorrência neste recorte.")
            return msg, [], vazio, vazio, vazio, vazio, vazio, None, None, None, vazio, banner("Ticket médio indisponível: a capa local não tem valor da causa, condenação, acordo nem pagamento.")
        r = pan.iloc[0].to_dict()
        oc, cnj = int(r["ocorrencias"]), int(r["cnj_unicos"])
        cons_o, cons_c = int(r["ocorrencias_consignado"]), int(r["cnj_consignado"])
        cob = cobertura_media(r)
        n_inst = len(filtros.get("instituicoes") or []) if filtros else 0
        perfil = "Panorama agregado" if n_inst == 0 else ("Perfil da instituição selecionada" if n_inst == 1 else f"Comparação de {n_inst} instituições")
        kpis = html.Div(
            className="ji-kpis-proc",
            children=[
                kpi_card(kpi_id="pk1", titulo=PROCESSOS_UNICOS, valor=_fmt(cnj), dica=DICA_UNICOS, icone="file"),
                kpi_card(kpi_id="pk2", titulo=OCORRENCIAS_PROC, valor=_fmt(oc), dica=DICA_OCORRENCIAS, icone="file"),
                kpi_card(kpi_id="pk3", titulo="Consignado (únicos)", valor=_fmt(cons_c), dica=DICA_CONS, icone="file"),
                kpi_card(kpi_id="pk4", titulo="Participação consignado", valor=_pct(cons_o / oc if oc else None), kind="pct", alvo=100 * cons_o / oc if oc else None, dica=DICA_CONS),
                kpi_card(kpi_id="pk5", titulo="Assuntos distintos", valor=_fmt(r["n_assuntos"])),
                kpi_card(kpi_id="pk6", titulo="Classes distintas", valor=_fmt(r["n_classes"])),
                kpi_card(kpi_id="pk7", titulo="Tribunais", valor=_fmt(r["n_tribunais"])),
                kpi_card(kpi_id="pk8", titulo="Órgãos julgadores", valor=_fmt(r["n_orgaos"])),
                kpi_card(kpi_id="pk9", titulo="Cobertura dos campos", valor=_pct(cob), kind="pct", alvo=100 * cob if cob else None, dica="Média das taxas de preenchimento de classe, assunto, tribunal, órgão, ramo, ajuizamento e movimento."),
            ],
        )
        topn = 10
        ass = _rotulos(_CAPA.ranking_dimensao("assunto", rec, topn), "assunto")
        cls = _rotulos(_CAPA.ranking_dimensao("classe", rec, topn), "classe")
        ramo = _rotulos(_CAPA.ranking_dimensao("ramo", rec, 8), "ramo")
        trib = _rotulos(_CAPA.ranking_dimensao("tribunal", rec, 12), "tribunal")
        inst_ass = _CAPA.inst_por_dimensao("assunto", rec, 8)
        if not inst_ass.empty:
            inst_ass = inst_ass.rename(columns={"assunto_folha": "rotulo"}) if "assunto_folha" in inst_ass.columns else inst_ass
            if "rotulo" not in inst_ass.columns:
                inst_ass["rotulo"] = inst_ass.get("assunto", inst_ass.iloc[:, 1])
        fig_inst = empilhado_inst(inst_ass, tema)
        qual_linhas = [
            {"campo": "Classe", "preenchido": int(r["com_classe"]), "part": int(r["com_classe"]) / oc},
            {"campo": "Assunto", "preenchido": int(r["com_assunto"]), "part": int(r["com_assunto"]) / oc},
            {"campo": "Tribunal", "preenchido": int(r["com_tribunal"]), "part": int(r["com_tribunal"]) / oc},
            {"campo": "Órgão", "preenchido": int(r["com_orgao"]), "part": int(r["com_orgao"]) / oc},
            {"campo": "Ramo", "preenchido": int(r["com_ramo"]), "part": int(r["com_ramo"]) / oc},
            {"campo": "UF", "preenchido": int(r["com_uf"]), "part": int(r["com_uf"]) / oc},
            {"campo": "Ajuizamento", "preenchido": int(r["com_ajuiz"]), "part": int(r["com_ajuiz"]) / oc},
            {"campo": "Último movimento", "preenchido": int(r["com_mov"]), "part": int(r["com_mov"]) / oc},
            {"campo": "Capa incompleta", "preenchido": int(r["capa_incompleta"]), "part": int(r["capa_incompleta"]) / oc},
        ]
        tab_q = tabela_analitica(qual_linhas, [{"name": "Campo", "id": "campo"}, {"name": "Preenchido", "id": "preenchido"}, {"name": "Part.", "id": "part"}], "proc-tq", percentuais=["part"])
        dist = diversidade(_CAPA.ranking_completo("assunto", rec))
        txt_div = html.Div(
            [
                html.H3("Concentração temática", className="ji-group-title"),
                html.P(f"Três principais assuntos: {_pct(dist['top3'])} das ocorrências. Cinco principais: {_pct(dist['top5'])}."),
                html.P(f"HHI de assuntos: {_fmt(dist['hhi'])} (0–10.000 sobre ocorrências). {DICA_HHI}"),
                html.P(f"Entropia de Shannon: {dist['entropia']:.2f} nats. Número efetivo de assuntos: {dist['n_efetivo']:.1f} (exp(H)). Não é nota de risco nem limite antitruste."),
            ]
        )
        shares = _CAPA.shares_inst("assunto", rec)
        pares = similaridade_cosseno(shares)
        slugs = sorted(shares["slug"].unique()) if not shares.empty else []
        mat = matriz_similaridade(pares, slugs)
        if pares.empty:
            sim_txt = estado("Similaridade exige ao menos duas instituições com assuntos no recorte.")
        else:
            top = pares.head(5)
            linhas = [f"{CURTO_POR_SLUG.get(a, a)} × {CURTO_POR_SLUG.get(b, b)}: {c:.3f}" for a, b, c in zip(top["a"], top["b"], top["cosseno"])]
            sim_txt = html.Div([html.H3("Pares mais semelhantes (perfil de assuntos)", className="ji-group-title"), html.Ul([html.Li(x) for x in linhas])])
        ticket = banner("Ticket médio indisponível nesta etapa: não há coluna de valor da causa, condenação, acordo ou pagamento na dump local. Ausência não foi substituída por zero.")
        aviso = banner(f"{perfil}. Data de referência da capa conforme ajuizamento válido. Partes não são interpretadas como polo.")
        return (
            aviso,
            kpis,
            barras_ranking(ass, tema),
            barras_ranking(cls, tema),
            barras_ranking(ramo, tema),
            barras_ranking(trib, tema),
            fig_inst,
            tab_q,
            txt_div,
            sim_txt,
            heatmap_sim(mat, tema),
            ticket,
        )

    @app.callback(
        Output("proc-a-div", "children"),
        Output("proc-a-rank", "figure"),
        Output("proc-a-tab", "children"),
        Output("proc-a-inst", "figure"),
        Output("proc-a-uf", "figure"),
        Output("proc-a-trib", "figure"),
        Output("proc-a-serie", "figure"),
        Output("proc-a-sun", "figure"),
        Output("proc-a-iep-txt", "children"),
        Output("proc-a-iep", "figure"),
        Output("proc-a-disp", "figure"),
        Output("proc-a-iep-tab", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-proc-local", "data"),
        Input("store-proc-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _assuntos(pagina, filtros, local, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "assuntos":
            raise PreventUpdate
        tema = tema or "light"
        rec = fundir(filtros, local)
        n = int(_ctrl(ctrl).get("top_n") or 10)
        n = min(max(n, 5), 20)
        pct = bool(_ctrl(ctrl).get("pct"))
        vazio = figura_vazia(tema=tema)
        rank = _rotulos(_CAPA.ranking_dimensao("assunto", rec, n), "assunto")
        completo = _CAPA.ranking_completo("assunto", rec)
        dist = diversidade(completo)
        txt = html.P(
            f"Diversidade no recorte completo ({_fmt(dist['n_cats'])} assuntos): Top 3 {_pct(dist['top3'])}, "
            f"Top 5 {_pct(dist['top5'])}, HHI {_fmt(dist['hhi'])}, N efetivo {dist['n_efetivo']:.1f}. "
            f"O Top N só corta barras; o percentual de cada assunto permanece o do universo do recorte."
        )
        if rank.empty:
            return txt, vazio, estado("Sem assuntos."), vazio, vazio, vazio, vazio, vazio, None, vazio, vazio, None
        rank = rank.copy()
        rank["part"] = rank["n"] / rank["total_n"]
        tab = tabela_analitica(
            _records(rank.assign(tpu=rank.get("assunto_folha_codigo"))[["rotulo", "n", "part", "tpu"]].fillna("")),
            [{"name": "Assunto", "id": "rotulo"}, {"name": "Ocorrências", "id": "n"}, {"name": "% recorte", "id": "part"}, {"name": "TPU", "id": "tpu"}],
            "proc-at",
            percentuais=["part"],
        )
        inst = _CAPA.inst_por_dimensao("assunto", rec, n)
        if not inst.empty:
            inst["rotulo"] = inst.get("assunto_folha", inst.get("assunto"))
        uf = _CAPA.cruzamento_dims("assunto", "uf", rec, n * 8)
        if not uf.empty:
            uf = uf.rename(columns={"dim_a": "rotulo"})
            uf["dim_a"] = uf["rotulo"].astype(str).str.slice(0, 40)
        trib = _CAPA.cruzamento_dims("assunto", "tribunal", rec, n * 6)
        if not trib.empty:
            trib["dim_a"] = trib["dim_a"].astype(str).str.slice(0, 40)
        serie = _CAPA.serie_dimensao("assunto", rec, _ctrl(ctrl).get("gran") or "ano", min(n, 8))
        sun = sunburst_cadeia(rank, tema) if "assunto_cadeia" in rank.columns else vazio
        iep = _CAPA.iep(rec, limite_assunto=n)
        iep_txt = html.P(
            f"IEP = (N(i,a)/N(i)) / (N(a)/N). Universo de referência omite filtros de instituição, assunto e consignado. "
            f"Volume pequeno: menos de {VOLUME_PEQUENO} ocorrências na célula ou no assunto. IEP ≠ risco jurídico."
        )
        if iep.empty:
            iep_tab = estado("Sem IEP.")
            fig_iep = fig_disp = vazio
        else:
            iep = iep.copy()
            iep["part_i"] = iep["n"] / iep["n_b"]
            iep["part_ref"] = iep["n_a"] / iep["n_total"]
            iep_tab = tabela_analitica(
                _records(iep.sort_values("iep", ascending=False).head(40)[["banco_curto", "assunto_folha", "n", "part_i", "part_ref", "iep", "volume_pequeno"]]),
                [
                    {"name": "Instituição", "id": "banco_curto"},
                    {"name": "Assunto", "id": "assunto_folha"},
                    {"name": "N", "id": "n"},
                    {"name": "Part. inst.", "id": "part_i"},
                    {"name": "Part. ref.", "id": "part_ref"},
                    {"name": "IEP", "id": "iep"},
                    {"name": "Vol. pequeno", "id": "volume_pequeno"},
                ],
                "proc-iep",
                percentuais=["part_i", "part_ref"],
                decimais=["iep"],
            )
            fig_iep = heatmap_iep(iep, tema)
            fig_disp = scatter_iep(iep, tema)
        return (
            txt,
            barras_ranking(rank, tema, percentual=pct),
            tab,
            empilhado_inst(inst, tema) if not inst.empty else vazio,
            heatmap_cruzado(uf, tema) if not uf.empty else vazio,
            heatmap_cruzado(trib, tema) if not trib.empty else vazio,
            linhas_serie(serie, tema),
            sun,
            iep_txt,
            fig_iep,
            fig_disp,
            iep_tab,
        )

    @app.callback(
        Output("proc-c-div", "children"),
        Output("proc-c-rank", "figure"),
        Output("proc-c-tab", "children"),
        Output("proc-c-inst", "figure"),
        Output("proc-c-uf", "figure"),
        Output("proc-c-trib", "figure"),
        Output("proc-c-serie", "figure"),
        Output("proc-c-heat", "figure"),
        Output("proc-c-xtab", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-proc-local", "data"),
        Input("store-proc-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _classes(pagina, filtros, local, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "classes":
            raise PreventUpdate
        tema = tema or "light"
        rec = fundir(filtros, local)
        n = int(_ctrl(ctrl).get("top_n") or 10)
        pct = bool(_ctrl(ctrl).get("pct"))
        vazio = figura_vazia(tema=tema)
        rank = _rotulos(_CAPA.ranking_dimensao("classe", rec, n), "classe")
        dist = diversidade(_CAPA.ranking_completo("classe", rec))
        txt = html.P(
            f"Diversidade de classes no recorte: {_fmt(dist['n_cats'])} categorias. Top 3 {_pct(dist['top3'])}. "
            f"HHI {_fmt(dist['hhi'])}, N efetivo {dist['n_efetivo']:.1f}. Classe não indica se o processo está ativo ou encerrado."
        )
        if rank.empty:
            return txt, vazio, estado("Sem classes."), vazio, vazio, vazio, vazio, vazio, None
        rank = rank.copy()
        rank["part"] = rank["n"] / rank["total_n"]
        tab = tabela_analitica(
            _records(rank.assign(cod=rank.get("classe_codigo"))[["rotulo", "n", "part", "cod"]].fillna("")),
            [{"name": "Classe", "id": "rotulo"}, {"name": "Ocorrências", "id": "n"}, {"name": "%", "id": "part"}, {"name": "Código", "id": "cod"}],
            "proc-ct",
            percentuais=["part"],
        )
        inst = _CAPA.inst_por_dimensao("classe", rec, n)
        if not inst.empty:
            inst["rotulo"] = inst.get("classe_nome", inst.get("classe"))
        uf = _CAPA.cruzamento_dims("classe", "uf", rec, n * 8)
        trib = _CAPA.cruzamento_dims("classe", "tribunal", rec, n * 6)
        serie = _CAPA.serie_dimensao("classe", rec, "ano", min(n, 8))
        cruz = _CAPA.heatmap_assunto_classe(rec)
        modo = _ctrl(ctrl).get("cruz_modo") or "n"
        if cruz.empty:
            heat, xtab = vazio, estado("Sem cruzamento.")
        else:
            cruz = cruz.copy()
            cruz["pct_assunto"] = cruz["n"] / cruz["n_assunto"]
            cruz["pct_classe"] = cruz["n"] / cruz["n_classe"]
            cruz["pct_univ"] = cruz["n"] / cruz["total_n"]
            valor = {"n": "n", "assunto": "pct_assunto", "classe": "pct_classe", "universo": "pct_univ"}[modo]
            dica = {
                "n": "Ocorrências da combinação",
                "assunto": "% dentro do assunto (denominador = ocorrências do assunto no recorte)",
                "classe": "% dentro da classe",
                "universo": "% do recorte",
            }[modo]
            heat = heatmap_cruzado(cruz, tema, valor=valor, dica=dica)
            xtab = tabela_analitica(
                _records(cruz.sort_values("n", ascending=False).head(30)[["dim_a", "dim_b", "n", "pct_assunto", "pct_classe", "pct_univ"]]),
                [
                    {"name": "Assunto", "id": "dim_a"},
                    {"name": "Classe", "id": "dim_b"},
                    {"name": "N", "id": "n"},
                    {"name": "% assunto", "id": "pct_assunto"},
                    {"name": "% classe", "id": "pct_classe"},
                    {"name": "% recorte", "id": "pct_univ"},
                ],
                "proc-xt",
                percentuais=["pct_assunto", "pct_classe", "pct_univ"],
            )
        return txt, barras_ranking(rank, tema, percentual=pct), tab, empilhado_inst(inst, tema) if not inst.empty else vazio, heatmap_cruzado(uf.rename(columns={"dim_a": "dim_a"}), tema) if not uf.empty else vazio, heatmap_cruzado(trib, tema) if not trib.empty else vazio, linhas_serie(serie, tema), heat, xtab

    @app.callback(
        Output("proc-t-ramo", "figure"),
        Output("proc-t-trib", "figure"),
        Output("proc-t-org", "figure"),
        Output("proc-t-inst", "figure"),
        Output("proc-t-ass", "figure"),
        Output("proc-t-cls", "figure"),
        Output("proc-t-serie", "figure"),
        Output("proc-t-coorte", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-proc-local", "data"),
        Input("store-proc-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _trib(pagina, filtros, local, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "tribunais":
            raise PreventUpdate
        tema = tema or "light"
        rec = fundir(filtros, local)
        vazio = figura_vazia(tema=tema)
        ramo = _rotulos(_CAPA.ranking_dimensao("ramo", rec, 8), "ramo")
        trib = _rotulos(_CAPA.ranking_dimensao("tribunal", rec, 15), "tribunal")
        org = _rotulos(_CAPA.ranking_dimensao("orgao", rec, 15), "orgao")
        inst = _CAPA.inst_por_dimensao("tribunal", rec, 10)
        if not inst.empty:
            inst["rotulo"] = inst["rotulo"] if "rotulo" in inst.columns else inst.get("tribunal")
        ass = _CAPA.cruzamento_dims("tribunal", "assunto", rec, 40)
        cls = _CAPA.cruzamento_dims("tribunal", "classe", rec, 40)
        serie = _CAPA.serie_dimensao("tribunal", rec, "ano", 8)
        dist = diversidade(_CAPA.ranking_completo("tribunal", rec))
        ref = _CAPA.referencia_temporal()
        data_ref = str(ref.get("data_ref_ajuiz") or date.today())[:10]
        coorte = _CAPA.coorte_recencia(rec, "ano", data_ref)
        if coorte.empty:
            coorte_ui = estado("Sem coortes de ajuizamento.")
        else:
            coorte = coorte.copy()
            coorte["periodo"] = pd.to_datetime(coorte["periodo"]).dt.strftime("%Y")
            coorte_ui = html.Div(
                [
                    html.P("Coortes de ajuizamento (ano). Recência = data de referência − último movimento. Sem curva de sobrevivência."),
                    tabela_analitica(
                        _records(coorte.rename(columns={"n": "ocorrencias"})),
                        [
                            {"name": "Coorte", "id": "periodo"},
                            {"name": "Ocorrências", "id": "ocorrencias"},
                            {"name": "Sem movimento", "id": "sem_mov"},
                            {"name": "Mediana recência (dias)", "id": "med_recencia"},
                        ],
                        "proc-co",
                        decimais=["med_recencia"],
                    ),
                    html.P(f"Concentração por tribunal (HHI {_fmt(dist['hhi'])}) descreve o recorte observado, não produtividade do tribunal."),
                ]
            )
        return (
            barras_ranking(ramo, tema),
            barras_ranking(trib, tema),
            barras_ranking(org, tema),
            empilhado_inst(inst, tema) if not inst.empty else vazio,
            heatmap_cruzado(ass, tema) if not ass.empty else vazio,
            heatmap_cruzado(cls, tema) if not cls.empty else vazio,
            linhas_serie(serie, tema),
            coorte_ui,
        )

    @app.callback(
        Output("store-proc-local", "data", allow_duplicate=True),
        Input("proc-t-ramo", "clickData"),
        Input("proc-t-trib", "clickData"),
        Input("proc-t-org", "clickData"),
        State("store-proc-local", "data"),
        prevent_initial_call=True,
    )
    def _drill(cr, ct, co, local):
        local = {**_LOCAL0, **(local or {})}
        trig = ctx.triggered_id
        ponto = None
        if trig == "proc-t-trib" and ct:
            ponto = ct["points"][0].get("y")
            local["tribunais"] = [ponto] if ponto else local.get("tribunais")
        elif trig == "proc-t-org" and co:
            ponto = co["points"][0].get("y")
            local["orgao"] = ponto or ""
        return local

    @app.callback(
        Output("proc-e-meta", "children"),
        Output("proc-e-tab", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-proc-local", "data"),
        Input("store-proc-ctrl", "data"),
    )
    def _exp(pagina, filtros, local, ctrl):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "explorador":
            raise PreventUpdate
        rec = fundir(filtros, local)
        c = _ctrl(ctrl)
        modo = c.get("exp_modo") or "ocorrencia"
        try:
            total = _CAPA.explorer_contar(rec, modo)
            df = _CAPA.explorer_pagina(recorte=rec, modo=modo, ordem=c.get("ordem") or "ajuiz", desc=True, pagina=int(c.get("pagina") or 1), tamanho=int(c.get("tam") or 25))
        except Exception as e:
            return banner(str(e), True), estado("Falha no explorador.")
        paginas = max(1, (total + int(c.get("tam") or 25) - 1) // int(c.get("tam") or 25))
        gran = "uma linha por associação instituição × CNJ" if modo == "ocorrencia" else "uma linha por CNJ distinto"
        meta = html.P(
            f"{_fmt(total)} resultados · {gran} · página {c.get('pagina') or 1} de {paginas}. "
            f"Exportação limitada a {_fmt(Q_EXPORT)} linhas. Sem coluna de partes."
        )
        if df.empty:
            return meta, estado("Nenhum processo neste recorte.")
        df = df.copy()
        if "data_ultimo_movimento_dt" in df.columns:
            hoje = pd.Timestamp(date.today())
            df["dias_mov"] = (hoje - pd.to_datetime(df["data_ultimo_movimento_dt"])).dt.days
        df["capa"] = df["mais_tramitacoes"].map(lambda x: "incompleta" if x else "completa")
        if modo == "cnj":
            df["divergente"] = (
                (df["n_ass"] > 1) | (df["n_cls"] > 1) | (df["n_trib"] > 1) | (df["n_org"] > 1) | (df["n_ramo"] > 1)
            )
            cols = [
                {"name": "CNJ", "id": "numero_processo"},
                {"name": "Instituições", "id": "instituicoes"},
                {"name": "N inst.", "id": "n_inst"},
                {"name": "Assunto", "id": "assunto_folha"},
                {"name": "Classe", "id": "classe_nome"},
                {"name": "Tribunal", "id": "tribunal"},
                {"name": "UF", "id": "uf"},
                {"name": "Ajuizamento", "id": "data_ajuizamento_dt"},
                {"name": "Último mov.", "id": "data_ultimo_movimento_dt"},
                {"name": "Dias s/ mov.", "id": "dias_mov"},
                {"name": "Capa", "id": "capa"},
                {"name": "Divergência", "id": "divergente"},
            ]
            ids = ["numero_processo", "instituicoes", "n_inst", "assunto_folha", "classe_nome", "tribunal", "uf", "data_ajuizamento_dt", "data_ultimo_movimento_dt", "dias_mov", "capa", "divergente"]
        else:
            cols = [
                {"name": "CNJ", "id": "numero_processo"},
                {"name": "Instituição", "id": "banco_curto"},
                {"name": "Assunto", "id": "assunto_folha"},
                {"name": "Classe", "id": "classe_nome"},
                {"name": "Tribunal", "id": "tribunal"},
                {"name": "Órgão", "id": "orgao_julgador"},
                {"name": "UF", "id": "uf"},
                {"name": "Ramo", "id": "ramo_rotulo"},
                {"name": "Ajuizamento", "id": "data_ajuizamento_dt"},
                {"name": "Último mov.", "id": "data_ultimo_movimento_dt"},
                {"name": "Dias s/ mov.", "id": "dias_mov"},
                {"name": "Capa", "id": "capa"},
            ]
            ids = [c["id"] for c in cols]
        for col in df.columns:
            if "data" in col:
                df[col] = df[col].astype(str).str.slice(0, 10)
        tab = dash_table_click(df, cols, ids)
        return meta, tab

    @app.callback(
        Output("proc-download", "data"),
        Input("proc-e-csv", "n_clicks"),
        State("store-pagina", "data"),
        State("store-filtros", "data"),
        State("store-proc-local", "data"),
        State("store-proc-ctrl", "data"),
        prevent_initial_call=True,
    )
    def _csv(_n, pagina, filtros, local, ctrl):
        if not _pag(pagina):
            raise PreventUpdate
        rec = fundir(filtros, local)
        c = _ctrl(ctrl)
        modo = c.get("exp_modo") or "ocorrencia"
        df = _CAPA.explorer_pagina(recorte=rec, modo=modo, ordem="ajuiz", desc=True, pagina=1, tamanho=EXPORT_LIMITE)
        drop = [x for x in ("partes", "nome") if x in df.columns]
        df = df.drop(columns=drop, errors="ignore")
        ref = _CAPA.referencia_temporal()
        meta = {
            "data_exportacao": date.today().isoformat(),
            "data_ref_ajuiz": str(ref.get("data_ref_ajuiz") or "")[:10],
            "granularidade": "ocorrencia instituicao x CNJ" if modo == "ocorrencia" else "CNJ distinto",
            "limite": EXPORT_LIMITE,
            "n_exportado": len(df),
            "filtros_globais": json.dumps({k: filtros.get(k) for k in ("instituicoes", "ufs", "assuntos", "consignado", "ramos", "ajuiz_ini", "ajuiz_fim", "periodo_ini", "periodo_fim") if filtros}, ensure_ascii=False),
            "filtros_locais": json.dumps(local or {}, ensure_ascii=False),
            "aviso_producao": "Exportação em ambiente local de desenvolvimento. Produção exigirá autenticação, autorização e auditoria.",
        }
        texto = csv_recorte(df, meta)
        return dict(content=texto, filename="juris-explorador.csv", type="text/csv")

    @app.callback(
        Output("store-proc-detalhe", "data"),
        Input("proc-exp-table", "active_cell"),
        State("proc-exp-table", "data"),
        prevent_initial_call=True,
    )
    def _cel(cell, data):
        if not cell or not data:
            raise PreventUpdate
        row = data[cell["row"]]
        return row.get("numero_processo")

    @app.callback(
        Output("proc-drawer", "children"),
        Input("store-proc-detalhe", "data"),
        Input("proc-fechar", "n_clicks"),
        prevent_initial_call=True,
    )
    def _drawer(cnj, _f):
        if ctx.triggered_id == "proc-fechar" or not cnj:
            return []
        df = _CAPA.explorer_detalhe(str(cnj))
        if df.empty:
            return html.Div(className="ji-drawer-panel", children=[html.Button("Fechar", id="proc-fechar", n_clicks=0), estado("CNJ não encontrado.")])
        d0 = df.iloc[0]
        n_ass = df["assunto"].nunique()
        n_cls = df["classe"].nunique()
        n_tr = df["tribunal"].nunique()
        avisos = []
        if n_ass > 1:
            avisos.append("Assunto diverge entre registros deste CNJ.")
        if n_cls > 1:
            avisos.append("Classe diverge entre registros deste CNJ.")
        if n_tr > 1:
            avisos.append("Tribunal diverge entre registros deste CNJ.")
        insts = ", ".join(sorted({CURTO_POR_SLUG.get(s, s) for s in df["slug"]}))
        aj = d0.get("data_ajuizamento_dt")
        mv = d0.get("data_ultimo_movimento_dt")
        dias = None
        intervalo = None
        try:
            if mv:
                dias = (date.today() - pd.Timestamp(mv).date()).days
            if aj and mv:
                intervalo = (pd.Timestamp(mv).date() - pd.Timestamp(aj).date()).days
        except Exception:
            pass
        linhas = [
            ("CNJ", d0.get("numero_processo")),
            ("Instituições associadas", insts),
            ("Assunto", d0.get("assunto_folha") or d0.get("assunto")),
            ("Código TPU", d0.get("assunto_folha_codigo") or "—"),
            ("Classe", d0.get("classe_nome") or d0.get("classe")),
            ("Tribunal", d0.get("tribunal")),
            ("Órgão julgador", d0.get("orgao_julgador")),
            ("Ramo", d0.get("ramo_rotulo") or d0.get("ramo")),
            ("UF", d0.get("uf") or "— (federal não infere UF)"),
            ("Ajuizamento", str(aj)[:10] if aj else "—"),
            ("Último movimento registrado", str(mv)[:10] if mv else "—"),
            ("Dias desde o último movimento", dias if dias is not None else "—"),
            ("Intervalo ajuizamento → último movimento", intervalo if intervalo is not None else "—"),
            ("Completude da capa", "incompleta" if d0.get("mais_tramitacoes") else "completa"),
            ("Coletado em", str(d0.get("coletado_em") or "—")[:19]),
            ("Atualizado em", str(d0.get("atualizado_em") or "—")[:19]),
        ]
        versoes = tabela_analitica(
            _records(df[["banco_curto", "assunto_folha", "classe_nome", "tribunal", "orgao_julgador", "uf", "data_ajuizamento_dt", "data_ultimo_movimento_dt"]]),
            [{"name": k, "id": k} for k in ("banco_curto", "assunto_folha", "classe_nome", "tribunal", "orgao_julgador", "uf", "data_ajuizamento_dt", "data_ultimo_movimento_dt")],
            "proc-ver",
        )
        return html.Div(
            className="ji-drawer-panel",
            children=[
                html.Div(className="ji-drawer-head", children=[html.H2("Detalhe do processo"), html.Button("Fechar", id="proc-fechar", n_clicks=0, type="button", className="ji-btn ji-btn-ghost")]),
                html.P("Não há sentença, polo, acordo nem timeline de movimentos nesta capa."),
                dcc.Clipboard(content=str(d0.get("numero_processo") or ""), title="Copiar CNJ", className="ji-btn"),
                html.Dl([html.Dt(k) if True else None for k, _ in linhas] and sum(([html.Dt(k), html.Dd(str(v) if v is not None else "—")] for k, v in linhas), [])),
                html.Div([html.P(a, className="ji-banner") for a in avisos]) if avisos else html.P("Sem divergência de atributos entre os registros deste CNJ."),
                html.H3("Versões na capa"),
                versoes,
            ],
        )


def dash_table_click(df: pd.DataFrame, colunas, ids):
    from dash import dash_table

    data = []
    for rec in _records(df):
        data.append({k: rec.get(k) for k in ids})
    return dash_table.DataTable(
        id="proc-exp-table",
        columns=colunas,
        data=data,
        page_action="none",
        sort_action="none",
        style_table={"overflowX": "auto"},
        style_cell={"fontSize": "12px", "padding": "8px", "fontFamily": "inherit", "whiteSpace": "nowrap"},
        style_header={"fontWeight": "600"},
        css=[{"selector": ".dash-spreadsheet", "rule": "font-variant-numeric: tabular-nums;"}],
        cell_selectable=True,
    )
