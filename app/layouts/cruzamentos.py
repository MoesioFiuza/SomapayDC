from __future__ import annotations

import json
from datetime import date

import pandas as pd
from dash import ALL, Dash, Input, Output, State, ctx, dcc, html
from dash.exceptions import PreventUpdate

from app.components.chart_card import GRAPH_CONFIG, chart_card, painel_card
from app.dicas_graficos import dica as dica_g
from app.components.kpi_card import kpi_card
from app.components.page_header import page_header
from app.components.states import banner, estado
from app.components.tabela import tabela_analitica
from app.filtros import VAZIO
from app.nomenclatura import (
    DICA_JACCARD,
    DICA_OCORRENCIAS,
    DICA_TAXA_COMP,
    DICA_UNICOS,
    OCORRENCIAS_PROC,
    PROCESSOS_COMUM,
    PROCESSOS_EXCL,
    PROCESSOS_MULTI,
    PROCESSOS_UNICOS,
)
from jusbr_analises import CapaAnalise
from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.cruzamentos import (
    DIM_PERMITIDAS,
    METRICAS_PERMITIDAS,
    VIZ_PERMITIDAS,
    agrupamento_hierarquico,
    combo_rotulo,
    jensen_shannon,
    kpis,
    lift_residuos,
    universo,
)
from jusbr_analises.indices import iep_tabela
from jusbr_analises.processos import EXPORT_LIMITE, csv_recorte, diversidade, matriz_similaridade, similaridade_cosseno
from jusbr_analises.viz.figuras import figura_vazia
from jusbr_analises.viz.processos import barras_ranking, heatmap_cruzado, heatmap_iep
from jusbr_analises.viz.cruzamentos import (
    barras_combos,
    barras_multiplicidade,
    grafo_instituicoes,
    heatmap_pares,
    heatmap_residuo,
    heatmap_sim,
    sankey_cat,
    treemap_cruz,
)

_CAPA = CapaAnalise()
_ABAS = [
    ("sobreposicao", "Sobreposição processual"),
    ("rede", "Rede de instituições"),
    ("multi", "Cruzamentos multidimensionais"),
    ("similaridade", "Similaridade institucional"),
    ("explorador", "Explorador de cruzamentos"),
]
_CTRL0 = {
    "aba": "sobreposicao",
    "universo": "recorte",
    "heat": "intersecao",
    "log": False,
    "grafo": "intersecao",
    "min_n": 1,
    "min_sim": 0,
    "preset": "slug_assunto",
    "metrica": "n",
    "viz": "heatmap",
    "top_n": 12,
    "dim_a": "slug",
    "dim_b": "assunto",
    "sim_dim": "assunto",
    "pagina": 1,
    "tam": 25,
    "inv": None,
}
_PRESETS = [
    ("slug_assunto", "Instituição × assunto", "slug", "assunto"),
    ("slug_classe", "Instituição × classe", "slug", "classe"),
    ("slug_tribunal", "Instituição × tribunal", "slug", "tribunal"),
    ("slug_ramo", "Instituição × ramo", "slug", "ramo"),
    ("slug_uf", "Instituição × UF", "slug", "uf"),
    ("assunto_uf", "Assunto × UF", "assunto", "uf"),
    ("assunto_classe", "Assunto × classe", "assunto", "classe"),
    ("assunto_tribunal", "Assunto × tribunal", "assunto", "tribunal"),
    ("classe_uf", "Classe × UF", "classe", "uf"),
    ("slug_ano", "Instituição × ano", "slug", "ano"),
    ("assunto_ano", "Assunto × ano", "assunto", "ano"),
    ("uf_ano", "UF × ano", "uf", "ano"),
]
_PRESET_MAP = {k: (a, b) for k, _, a, b in _PRESETS}
_SLUG_POR_CURTO = {v: k for k, v in CURTO_POR_SLUG.items()}
_DIM_LABEL = {
    "slug": "Instituição",
    "uf": "UF",
    "assunto": "Assunto",
    "classe": "Classe",
    "tribunal": "Tribunal",
    "orgao": "Órgão julgador",
    "ramo": "Ramo da Justiça",
    "ano": "Ano de ajuizamento",
    "mes": "Mês de ajuizamento",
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
    return (p or "") == "cruzamentos"


def _ctrl(raw) -> dict:
    return {**_CTRL0, **(raw or {})}


def _row(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {}
    return {k: (None if pd.isna(v) else v) for k, v in df.iloc[0].to_dict().items()}


def _uni(filtros, ctrl) -> tuple[dict, str]:
    c = _ctrl(ctrl)
    rec = universo(dict(filtros or VAZIO), c.get("universo") or "recorte")
    rec.pop("geracao", None)
    modo = "Universo institucional de referência (sem filtro de instituição)" if c.get("universo") == "referencia" else "Recorte atual (instituições e demais filtros selecionados)"
    return rec, modo


def layout_cruzamentos() -> html.Div:
    return html.Div(
        [
            dcc.Store(id="store-cruz-ctrl", data=_CTRL0),
            dcc.Download(id="cruz-download"),
            page_header(
                titulo="Cruzamentos",
                lede=(
                    "Investigação de sobreposição de CNJs, similaridade de perfis e cruzamentos categóricos. "
                    "A associação é a pesquisa institucional por CNPJ — não comprova polo, condenação nem relação comercial."
                ),
            ),
            html.Div(
                className="ji-filtros-locais",
                children=[
                    html.P("Controles desta página (não alteram os demais módulos)", className="ji-local-kicker"),
                    html.Div(
                        className="ji-chip-row",
                        children=[
                            html.Span("Universo", className="ji-meta"),
                            _chip("Recorte atual", "cruz-u-rec", True),
                            _chip("Referência institucional", "cruz-u-ref"),
                            html.Span("Matriz", className="ji-meta"),
                            _chip("Em comum", "cruz-h-n", True),
                            _chip("Jaccard", "cruz-h-j"),
                            _chip("Sobreposição", "cruz-h-o"),
                            _chip("A → B", "cruz-h-d"),
                        ],
                    ),
                ],
            ),
            html.Div(className="ji-tabs", children=[_chip(r, {"tipo": "cruz-aba", "aba": k}, k == "sobreposicao") for k, r in _ABAS]),
            html.Div(id="cruz-aviso"),
            html.Div(id="cruz-sobreposicao", children=_lay_sob()),
            html.Div(id="cruz-rede", style={"display": "none"}, children=_lay_rede()),
            html.Div(id="cruz-multi", style={"display": "none"}, children=_lay_multi()),
            html.Div(id="cruz-similaridade", style={"display": "none"}, children=_lay_sim()),
            html.Div(id="cruz-explorador", style={"display": "none"}, children=_lay_exp()),
        ]
    )


def _lay_sob():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(id="cruz-kpis", className="ji-span-12"),
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[_chip("Linear", "cruz-lin", True), _chip("Log", "cruz-log")],
            ),
            chart_card(titulo="Multiplicidade institucional", graph_id="cruz-s-mult", className="ji-span-6", descricao="Quantos processos únicos aparecem em 1, 2, 3… instituições. Clique na barra para investigar. Combinações com zero processos não são inventadas.", dica=dica_g("cruz-s-mult")),
            painel_card(titulo="Reconciliação", dica_id="cruz-s-recon", corpo_id="cruz-s-recon", className="ji-span-6", descricao="Conferência: exclusivos + compartilhados = únicos neste universo."),
            chart_card(titulo="Matriz de processos em comum", graph_id="cruz-s-heat", className="ji-span-12", descricao="Diagonal omitida da escala. Clique na célula para abrir os CNJs em comum. Jaccard e sobreposição são simétricos; A→B não é.", dica=dica_g("cruz-s-heat")),
            painel_card(titulo="Pares institucionais", dica_id="cruz-s-pares", corpo_id="cruz-s-pares", className="ji-span-12", descricao="Mesmos pares da matriz, com Jaccard, sobreposição e as duas direções A→B / B→A."),
            chart_card(titulo="Combinações exclusivas (3 ou mais instituições)", graph_id="cruz-s-combo", className="ji-span-12", descricao="Interseção exclusiva: o CNJ aparece exatamente nessas instituições, neste universo. Não é diagrama de Venn.", dica=dica_g("cruz-s-combo")),
        ],
    )


def _lay_rede():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    html.Span("Espessura", className="ji-meta"),
                    _chip("Em comum", "cruz-g-n", True),
                    _chip("Jaccard", "cruz-g-j"),
                    _chip("Sobreposição", "cruz-g-o"),
                    html.Span("Mín. em comum", className="ji-meta"),
                    dcc.Input(id="cruz-g-min", type="number", min=1, value=1, className="ji-input"),
                    html.Span("Mín. similaridade", className="ji-meta"),
                    dcc.Input(id="cruz-g-sim", type="number", min=0, max=1, step=0.05, value=0, className="ji-input"),
                ],
            ),
            chart_card(titulo="Rede institucional", graph_id="cruz-r-grafo", className="ji-span-8", zoom=True, descricao="Nó = processos únicos. Linha = processos em comum. Sem conexões artificiais. Banrisul sem coleta não gera aresta.", dica=dica_g("cruz-r-grafo")),
            painel_card(titulo="Instituição destacada", dica_id="cruz-r-painel", corpo_id="cruz-r-painel", className="ji-span-4", descricao="Clique em um nó da rede."),
            html.Button("Investigar processos do recorte", id={"tipo": "ir-proc", "src": "cruz-rede"}, n_clicks=0, type="button", className="ji-btn ji-btn-ghost ji-span-4"),
        ],
    )


def _lay_multi():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12",
                children=[
                    html.P("Cruzamentos predefinidos. Terceira dimensão = filtros globais (UF, período, assunto, consignado).", className="ji-meta"),
                    dcc.Dropdown(
                        id="cruz-m-preset",
                        className="ji-dd",
                        value="slug_assunto",
                        clearable=False,
                        options=[{"label": r, "value": k} for k, r, _, _ in _PRESETS],
                    ),
                    html.Div(
                        className="ji-chip-row",
                        children=[
                            _chip("Ocorrências", "cruz-m-n", True),
                            _chip("% linha", "cruz-m-l"),
                            _chip("% coluna", "cruz-m-c"),
                            _chip("% total", "cruz-m-t"),
                            _chip("Lift / IEP", "cruz-m-i"),
                            _chip("Resíduo", "cruz-m-r"),
                        ],
                    ),
                ],
            ),
            painel_card(titulo="Como ler este cruzamento", dica_id="cruz-m-met", corpo_id="cruz-m-met", className="ji-span-12"),
            chart_card(titulo="Cruzamento", graph_id="cruz-m-heat", className="ji-span-12", dica=dica_g("cruz-m-heat")),
            chart_card(titulo="Lift / resíduos (descritivo)", graph_id="cruz-m-lift", className="ji-span-12", descricao="Lift = observado/esperado. Resíduo de Pearson = (O−E)/√E. Observações não são independentes quando o mesmo CNJ aparece em várias instituições. Não é significância nem risco.", dica=dica_g("cruz-m-lift")),
            chart_card(titulo="Instituição → assunto → UF (ocorrências)", graph_id="cruz-m-sankey", className="ji-span-12", descricao="Distribuição categórica das ocorrências no Top N. Não é fluxo financeiro nem transferência de processos.", dica=dica_g("cruz-m-sankey")),
            html.Div(id="cruz-m-ticket", className="ji-span-12"),
        ],
    )


def _lay_sim():
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    html.Span("Perfil", className="ji-meta"),
                    _chip("Assuntos", "cruz-si-a", True),
                    _chip("Classes", "cruz-si-c"),
                    _chip("UF", "cruz-si-u"),
                    _chip("Ano", "cruz-si-y"),
                ],
            ),
            html.Div(id="cruz-si-txt", className="ji-span-12"),
            chart_card(titulo="Similaridade de cosseno do perfil", graph_id="cruz-si-heat", className="ji-span-12", descricao="Vetores de participação. Distinto da sobreposição de CNJs: pouco em comum não impede perfil parecido.", dica=dica_g("cruz-si-heat")),
            painel_card(titulo="Diversificação do universo", dica_id="cruz-si-div", corpo_id="cruz-si-div", className="ji-span-6"),
            painel_card(titulo="Agrupamento exploratório", dica_id="cruz-si-grp", corpo_id="cruz-si-grp", className="ji-span-6", descricao="Cosseno ≥ 0,55. Não é grupo econômico."),
            painel_card(titulo="Pares de similaridade", dica_id="cruz-si-tab", corpo_id="cruz-si-tab", className="ji-span-12", descricao="Cosseno e Jensen-Shannon. Distinto de Jaccard de CNJs."),
        ],
    )


def _lay_exp():
    ops = [{"label": _DIM_LABEL[d], "value": d} for d in DIM_PERMITIDAS]
    return html.Div(
        className="ji-grid",
        children=[
            html.Div(
                className="ji-span-12 ji-filtros-locais",
                children=[
                    html.P("Construtor com allowlist. Não há editor SQL.", className="ji-local-kicker"),
                    html.Div(
                        className="ji-local-grid",
                        children=[
                            dcc.Dropdown(id="cruz-e-a", className="ji-dd", options=ops, value="slug", clearable=False),
                            dcc.Dropdown(id="cruz-e-b", className="ji-dd", options=ops, value="assunto", clearable=False),
                            dcc.Dropdown(
                                id="cruz-e-m",
                                className="ji-dd",
                                value="n",
                                clearable=False,
                                options=[
                                    {"label": "Ocorrências", "value": "n"},
                                    {"label": "% do total visível", "value": "part_total"},
                                ],
                            ),
                            dcc.Dropdown(
                                id="cruz-e-v",
                                className="ji-dd",
                                value="heatmap",
                                clearable=False,
                                options=[
                                    {"label": "Heatmap", "value": "heatmap"},
                                    {"label": "Barras", "value": "barras"},
                                    {"label": "Treemap", "value": "treemap"},
                                    {"label": "Tabela", "value": "tabela"},
                                ],
                            ),
                            dcc.Dropdown(
                                id="cruz-e-n",
                                className="ji-dd",
                                value=12,
                                clearable=False,
                                options=[{"label": f"Top {n} células", "value": n} for n in (8, 12, 20, 40)],
                            ),
                        ],
                    ),
                ],
            ),
            painel_card(titulo="Parâmetros do construtor", dica_id="cruz-e-met", corpo_id="cruz-e-met", className="ji-span-12"),
            chart_card(titulo="Resultado do construtor", graph_id="cruz-e-fig", className="ji-span-12", dica=dica_g("cruz-e-fig")),
            painel_card(titulo="Células agregadas", dica_id="cruz-e-tab", corpo_id="cruz-e-tab", className="ji-span-12"),
            html.Div(
                className="ji-span-12 ji-chip-row",
                children=[
                    html.Span("Investigação (par / combinação)", className="ji-meta"),
                    dcc.Input(id="cruz-e-pag", type="number", min=1, value=1, className="ji-input"),
                    html.Button("Exportar agregados (CSV)", id="cruz-e-csv", n_clicks=0, type="button", className="ji-btn"),
                    html.Button("Ver no Explorador de processos", id={"tipo": "ir-proc", "src": "cruz-exp"}, n_clicks=0, type="button", className="ji-btn ji-btn-ghost"),
                ],
            ),
            html.Div(id="cruz-e-inv", className="ji-span-12"),
        ],
    )


def registrar(app: Dash) -> None:
    @app.callback(
        Output("store-cruz-ctrl", "data"),
        Input({"tipo": "cruz-aba", "aba": "sobreposicao"}, "n_clicks"),
        Input({"tipo": "cruz-aba", "aba": "rede"}, "n_clicks"),
        Input({"tipo": "cruz-aba", "aba": "multi"}, "n_clicks"),
        Input({"tipo": "cruz-aba", "aba": "similaridade"}, "n_clicks"),
        Input({"tipo": "cruz-aba", "aba": "explorador"}, "n_clicks"),
        Input("cruz-u-rec", "n_clicks"),
        Input("cruz-u-ref", "n_clicks"),
        Input("cruz-h-n", "n_clicks"),
        Input("cruz-h-j", "n_clicks"),
        Input("cruz-h-o", "n_clicks"),
        Input("cruz-h-d", "n_clicks"),
        Input("cruz-lin", "n_clicks"),
        Input("cruz-log", "n_clicks"),
        Input("cruz-g-n", "n_clicks"),
        Input("cruz-g-j", "n_clicks"),
        Input("cruz-g-o", "n_clicks"),
        Input("cruz-g-min", "value"),
        Input("cruz-m-preset", "value"),
        Input("cruz-m-n", "n_clicks"),
        Input("cruz-m-l", "n_clicks"),
        Input("cruz-m-c", "n_clicks"),
        Input("cruz-m-t", "n_clicks"),
        Input("cruz-m-i", "n_clicks"),
        Input("cruz-m-r", "n_clicks"),
        Input("cruz-si-a", "n_clicks"),
        Input("cruz-si-c", "n_clicks"),
        Input("cruz-si-u", "n_clicks"),
        Input("cruz-si-y", "n_clicks"),
        Input("cruz-e-a", "value"),
        Input("cruz-e-b", "value"),
        Input("cruz-e-m", "value"),
        Input("cruz-e-v", "value"),
        Input("cruz-e-n", "value"),
        Input("cruz-e-pag", "value"),
        Input("cruz-s-heat", "clickData"),
        Input("cruz-s-mult", "clickData"),
        Input("cruz-s-combo", "clickData"),
        Input("cruz-r-grafo", "clickData"),
        Input("cruz-g-sim", "value"),
        State("store-cruz-ctrl", "data"),
        prevent_initial_call=True,
    )
    def _ctrl_cb(*args):
        estado = _ctrl(args[-1])
        trig = ctx.triggered_id
        if isinstance(trig, dict) and trig.get("tipo") == "cruz-aba":
            estado["aba"] = trig.get("aba") or "sobreposicao"
            return estado
        mapa = {
            "cruz-u-rec": ("universo", "recorte"),
            "cruz-u-ref": ("universo", "referencia"),
            "cruz-h-n": ("heat", "intersecao"),
            "cruz-h-j": ("heat", "jaccard"),
            "cruz-h-o": ("heat", "overlap"),
            "cruz-h-d": ("heat", "dir"),
            "cruz-lin": ("log", False),
            "cruz-log": ("log", True),
            "cruz-g-n": ("grafo", "intersecao"),
            "cruz-g-j": ("grafo", "jaccard"),
            "cruz-g-o": ("grafo", "overlap"),
            "cruz-m-n": ("metrica", "n"),
            "cruz-m-l": ("metrica", "part_linha"),
            "cruz-m-c": ("metrica", "part_coluna"),
            "cruz-m-t": ("metrica", "part_total"),
            "cruz-m-i": ("metrica", "lift"),
            "cruz-m-r": ("metrica", "residuo"),
            "cruz-si-a": ("sim_dim", "assunto"),
            "cruz-si-c": ("sim_dim", "classe"),
            "cruz-si-u": ("sim_dim", "uf"),
            "cruz-si-y": ("sim_dim", "ano"),
        }
        if trig in mapa:
            k, v = mapa[trig]
            estado[k] = v
        # positional: g-min=16, preset=17, e-a=29 ... count Inputs
        # After chips: cruz-g-min, cruz-m-preset, cruz-m-n..r (6), si (4), e-a, e-b, e-m, e-v, e-n, e-pag, heat, mult, combo, grafo, state
        g_min, preset = args[16], args[17]
        e_a, e_b, e_m, e_v, e_n, e_pag = args[28], args[29], args[30], args[31], args[32], args[33]
        heat, mult, combo, grafo = args[34], args[35], args[36], args[37]
        g_sim = args[38]
        if g_min is not None:
            estado["min_n"] = max(1, int(g_min))
        if g_sim is not None:
            try:
                estado["min_sim"] = max(0.0, min(1.0, float(g_sim)))
            except (TypeError, ValueError):
                estado["min_sim"] = 0.0
        if preset in _PRESET_MAP:
            estado["preset"] = preset
            estado["dim_a"], estado["dim_b"] = _PRESET_MAP[preset]
        if e_a in DIM_PERMITIDAS:
            estado["dim_a"] = e_a
        if e_b in DIM_PERMITIDAS:
            estado["dim_b"] = e_b
        if e_m in METRICAS_PERMITIDAS:
            estado["metrica"] = e_m
        if e_v in VIZ_PERMITIDAS:
            estado["viz"] = e_v
        if e_n:
            estado["top_n"] = min(int(e_n), 40)
        estado["pagina"] = int(e_pag or 1)
        if trig == "cruz-s-heat" and heat:
            pt = (heat.get("points") or [{}])[0]
            sa, sb = _SLUG_POR_CURTO.get(pt.get("y")), _SLUG_POR_CURTO.get(pt.get("x"))
            if sa and sb and sa != sb:
                estado["inv"] = {"tipo": "par", "a": sa, "b": sb}
                estado["aba"] = "explorador"
                estado["pagina"] = 1
        if trig == "cruz-s-mult" and mult:
            pt = (mult.get("points") or [{}])[0]
            cd = pt.get("customdata") or [None]
            k = cd[0] if isinstance(cd, (list, tuple)) else cd
            if k:
                estado["inv"] = {"tipo": "mult", "n_inst": int(k)}
                estado["aba"] = "explorador"
        if trig == "cruz-s-combo" and combo:
            pt = (combo.get("points") or [{}])[0]
            cd = pt.get("customdata") or [None]
            chave = cd[0] if isinstance(cd, (list, tuple)) else None
            if chave:
                estado["inv"] = {"tipo": "combo", "combo": chave}
                estado["aba"] = "explorador"
                estado["pagina"] = 1
        if trig == "cruz-r-grafo" and grafo:
            pt = (grafo.get("points") or [{}])[0]
            cd = pt.get("customdata")
            if isinstance(cd, (list, tuple)) and len(cd) >= 2 and isinstance(cd[0], str) and isinstance(cd[1], str):
                estado["inv"] = {"tipo": "par", "a": cd[0], "b": cd[1]}
                estado["destaque"] = cd[0]
            elif isinstance(cd, (list, tuple)) and cd:
                estado["destaque"] = cd[0]
        return estado

    @app.callback(
        Output("cruz-sobreposicao", "style"),
        Output("cruz-rede", "style"),
        Output("cruz-multi", "style"),
        Output("cruz-similaridade", "style"),
        Output("cruz-explorador", "style"),
        Input("store-cruz-ctrl", "data"),
    )
    def _vis(ctrl):
        aba = _ctrl(ctrl)["aba"]
        vis, hid = {"display": "block"}, {"display": "none"}
        return (
            vis if aba == "sobreposicao" else hid,
            vis if aba == "rede" else hid,
            vis if aba == "multi" else hid,
            vis if aba == "similaridade" else hid,
            vis if aba == "explorador" else hid,
        )

    @app.callback(
        Output("cruz-u-rec", "className"),
        Output("cruz-u-ref", "className"),
        Output("cruz-h-n", "className"),
        Output("cruz-h-j", "className"),
        Output("cruz-h-o", "className"),
        Output("cruz-h-d", "className"),
        Output("cruz-lin", "className"),
        Output("cruz-log", "className"),
        Output("cruz-g-n", "className"),
        Output("cruz-g-j", "className"),
        Output("cruz-g-o", "className"),
        Output("cruz-m-n", "className"),
        Output("cruz-m-l", "className"),
        Output("cruz-m-c", "className"),
        Output("cruz-m-t", "className"),
        Output("cruz-m-i", "className"),
        Output("cruz-m-r", "className"),
        Output("cruz-si-a", "className"),
        Output("cruz-si-c", "className"),
        Output("cruz-si-u", "className"),
        Output("cruz-si-y", "className"),
        Output({"tipo": "cruz-aba", "aba": ALL}, "className"),
        Input("store-cruz-ctrl", "data"),
        State({"tipo": "cruz-aba", "aba": ALL}, "id"),
    )
    def _chips(ctrl, ids):
        c = _ctrl(ctrl)
        on, off = "ji-chip is-on", "ji-chip"

        def m(cond):
            return on if cond else off

        abas = [m(item.get("aba") == c["aba"]) for item in ids or []]
        return (
            m(c.get("universo") != "referencia"),
            m(c.get("universo") == "referencia"),
            m(c.get("heat") == "intersecao"),
            m(c.get("heat") == "jaccard"),
            m(c.get("heat") == "overlap"),
            m(c.get("heat") == "dir"),
            m(not c.get("log")),
            m(bool(c.get("log"))),
            m(c.get("grafo") == "intersecao"),
            m(c.get("grafo") == "jaccard"),
            m(c.get("grafo") == "overlap"),
            m(c.get("metrica") == "n"),
            m(c.get("metrica") == "part_linha"),
            m(c.get("metrica") == "part_coluna"),
            m(c.get("metrica") == "part_total"),
            m(c.get("metrica") == "lift"),
            m(c.get("metrica") == "residuo"),
            m(c.get("sim_dim") == "assunto"),
            m(c.get("sim_dim") == "classe"),
            m(c.get("sim_dim") == "uf"),
            m(c.get("sim_dim") == "ano"),
            abas,
        )

    @app.callback(
        Output("cruz-aviso", "children"),
        Output("cruz-kpis", "children"),
        Output("cruz-s-mult", "figure"),
        Output("cruz-s-recon", "children"),
        Output("cruz-s-heat", "figure"),
        Output("cruz-s-pares", "children"),
        Output("cruz-s-combo", "figure"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-cruz-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _sob(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "sobreposicao":
            raise PreventUpdate
        tema = tema or "light"
        rec, modo = _uni(filtros, ctrl)
        vazio = figura_vazia(tema=tema)
        try:
            tot = kpis(_row(_CAPA.cruz_panorama(rec)))
            mult = _CAPA.cruz_multiplicidade(rec)
            pares = _CAPA.cruz_pares(rec)
            vols = _CAPA.cruz_volumes(rec)
            combos = _CAPA.cruz_combos(rec)
        except Exception as e:
            err = banner(f"Consulta indisponível: {e}", True)
            return err, [], vazio, None, vazio, None, vazio
        if tot["cnj_unicos"] == 0:
            msg = banner(f"{modo}. Nenhuma ocorrência neste universo.")
            return msg, [], vazio, estado("Sem processos."), vazio, None, vazio
        k = html.Div(
            className="ji-kpis-proc",
            children=[
                kpi_card(kpi_id="ck1", titulo=PROCESSOS_UNICOS, valor=_fmt(tot["cnj_unicos"]), dica=DICA_UNICOS, icone="cross"),
                kpi_card(kpi_id="ck2", titulo=PROCESSOS_EXCL, valor=_fmt(tot["exclusivos"]), dica="Exatamente uma instituição neste universo."),
                kpi_card(kpi_id="ck3", titulo=PROCESSOS_MULTI, valor=_fmt(tot["compartilhados"]), dica="Duas ou mais instituições neste universo."),
                kpi_card(kpi_id="ck4", titulo="Taxa de compartilhamento", valor=_pct(tot["taxa"]), kind="pct", alvo=100 * tot["taxa"] if tot["taxa"] else None, dica=DICA_TAXA_COMP),
                kpi_card(kpi_id="ck5", titulo=OCORRENCIAS_PROC, valor=_fmt(tot["ocorrencias"]), dica=DICA_OCORRENCIAS),
                kpi_card(kpi_id="ck6", titulo="Média de instituições / processo", valor=f"{tot['media_inst']:.3f}".replace(".", ",") if tot["media_inst"] else "—"),
                kpi_card(kpi_id="ck7", titulo="Máximo de instituições no mesmo CNJ", valor=_fmt(tot["max_inst"])),
                kpi_card(kpi_id="ck8", titulo="Instituições com registros", valor=_fmt(tot["n_instituicoes"])),
                kpi_card(kpi_id="ck9", titulo="Ocorrências adicionais", valor=_fmt(tot["adicionais"]), dica="Ocorrências − únicos. Não é a quantidade de processos compartilhados."),
            ],
        )
        recon = html.Div(
            [
                html.P(f"{modo}."),
                html.P(f"Exclusivos {_fmt(tot['exclusivos'])} + compartilhados {_fmt(tot['compartilhados'])} = únicos {_fmt(tot['cnj_unicos'])}."),
                html.P("Datas divergentes do mesmo CNJ não são consolidadas: cada ocorrência permanece na instituição de origem."),
                html.P(" ".join(tot["erros"]) if tot["erros"] else "Invariantes de unicidade conferem neste universo."),
            ]
        )
        if not combos.empty:
            tot_c = int(combos["cnjs"].sum())
            combos = combos.copy()
            combos["rotulo"] = combos["combo"].map(combo_rotulo)
            combos["part"] = combos["cnjs"] / tot_c if tot_c else 0
        pares_tab = []
        if not pares.empty:
            pares_tab = _records(
                pares.assign(
                    jaccard=pares["jaccard"].map(lambda x: None if x is None else round(float(x), 4)),
                    overlap=pares["overlap"].map(lambda x: None if x is None else round(float(x), 4)),
                    dir_ab=pares["dir_ab"].map(lambda x: None if x is None else round(float(x), 4)),
                    dir_ba=pares["dir_ba"].map(lambda x: None if x is None else round(float(x), 4)),
                )[["banco_a", "banco_b", "n_a", "n_b", "intersecao", "uniao", "jaccard", "overlap", "dir_ab", "dir_ba"]]
            )
        tab = tabela_analitica(
            pares_tab,
            [
                {"name": "A", "id": "banco_a"},
                {"name": "B", "id": "banco_b"},
                {"name": "Proc. A", "id": "n_a"},
                {"name": "Proc. B", "id": "n_b"},
                {"name": PROCESSOS_COMUM, "id": "intersecao"},
                {"name": "União", "id": "uniao"},
                {"name": "Jaccard", "id": "jaccard"},
                {"name": "Sobreposição", "id": "overlap"},
                {"name": "A→B", "id": "dir_ab"},
                {"name": "B→A", "id": "dir_ba"},
            ],
            "cruz-pares",
            decimais=["jaccard", "overlap", "dir_ab", "dir_ba"],
        )
        aviso = banner(f"{modo}. Jaccard {DICA_JACCARD}")
        c = _ctrl(ctrl)
        return (
            aviso,
            k,
            barras_multiplicidade(mult, tema, log=bool(c.get("log"))),
            recon,
            heatmap_pares(pares, vols, tema, c.get("heat") or "intersecao"),
            tab,
            barras_combos(combos, tema) if not combos.empty else figura_vazia("Nenhum CNJ em três ou mais instituições.", tema=tema),
        )

    @app.callback(
        Output("cruz-r-grafo", "figure"),
        Output("cruz-r-painel", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-cruz-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _rede(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "rede":
            raise PreventUpdate
        tema = tema or "light"
        rec, modo = _uni(filtros, ctrl)
        c = _ctrl(ctrl)
        pares = _CAPA.cruz_pares(rec)
        vols = _CAPA.cruz_volumes(rec)
        dest = c.get("destaque")
        fig = grafo_instituicoes(
            pares,
            vols,
            tema,
            c.get("grafo") or "intersecao",
            int(c.get("min_n") or 1),
            float(c.get("min_sim") or 0),
            destaque=dest,
        )
        if dest:
            vol = vols[vols["slug"] == dest]
            n = int(vol.iloc[0]["cnj_unicos"]) if not vol.empty else 0
            viz = pares[(pares["slug_a"] == dest) | (pares["slug_b"] == dest)] if not pares.empty else pares
            lis = []
            for r in viz.itertuples() if not viz.empty else []:
                outro = r.banco_b if r.slug_a == dest else r.banco_a
                lis.append(html.Li(f"{outro}: {_fmt(r.intersecao)} em comum · J={r.jaccard:.3f}"))
            painel = html.Div(
                [
                    html.H3(CURTO_POR_SLUG.get(dest, dest), className="ji-group-title"),
                    html.P(f"{modo}. Processos únicos: {_fmt(n)}."),
                    html.P("Pesquisa por CNPJ, não polo comprovado."),
                    html.Ul(lis) if lis else html.P("Sem conexões acima do mínimo."),
                ]
            )
        else:
            painel = estado("Clique em um nó para destacar conexões. Clique em uma linha do hover para ver o par. Instituição sem coleta não entra na rede.")
        return fig, painel

    @app.callback(
        Output("cruz-m-met", "children"),
        Output("cruz-m-heat", "figure"),
        Output("cruz-m-lift", "figure"),
        Output("cruz-m-sankey", "figure"),
        Output("cruz-m-ticket", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-cruz-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _multi(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "multi":
            raise PreventUpdate
        tema = tema or "light"
        rec, modo = _uni(filtros, ctrl)
        c = _ctrl(ctrl)
        da, db = c.get("dim_a") or "slug", c.get("dim_b") or "assunto"
        if da not in DIM_PERMITIDAS or db not in DIM_PERMITIDAS or da == db:
            return banner("Combinação de dimensões inválida."), figura_vazia(tema=tema), figura_vazia(tema=tema), figura_vazia(tema=tema), None
        df = _CAPA.cruzamento_dims(da, db, rec, limite=int(c.get("top_n") or 12))
        met = c.get("metrica") or "n"
        txt = html.P(
            f"{modo}. Granularidade: ocorrências (instituição × CNJ). "
            f"Top N corta células visíveis; o total_n do recorte permanece o denominador de % do total. "
            f"Métrica: {met}. Lift = IEP nesta tabela de contingência de ocorrências. Amostra pequena: N < 30."
        )
        vazio = figura_vazia(tema=tema)
        ticket = banner("Ticket médio indisponível: a capa local não tem valor da causa, condenação, acordo nem pagamento.")
        if df.empty:
            return txt, vazio, vazio, vazio, ticket
        df = df.copy()
        tot = float(df["total_n"].iloc[0]) if "total_n" in df.columns else float(df["n"].sum())
        df["part_total"] = df["n"] / tot if tot else None
        df["part_linha"] = df["n"] / df.groupby("dim_a")["n"].transform("sum")
        df["part_coluna"] = df["n"] / df.groupby("dim_b")["n"].transform("sum")
        if da == "slug":
            df["dim_a"] = df["dim_a"].map(lambda s: CURTO_POR_SLUG.get(s, s))
        if db == "slug":
            df["dim_b"] = df["dim_b"].map(lambda s: CURTO_POR_SLUG.get(s, s))
        if da == "slug" and db in {"assunto", "classe", "uf", "tribunal", "ramo"}:
            tmp = df.rename(columns={"dim_a": "slug", "dim_b": "assunto_folha"})
            # IEP precisa do slug bruto; reconstruir a partir do curto invertido
            tmp["slug"] = tmp["slug"].map(lambda s: _SLUG_POR_CURTO.get(s, s))
            iep = iep_tabela(tmp)
            iep["banco_curto"] = iep["slug"].map(lambda s: CURTO_POR_SLUG.get(s, s))
            iep["dim_a"] = iep["banco_curto"]
            iep["dim_b"] = iep["assunto_folha"].astype(str).str.slice(0, 48)
            iep = lift_residuos(iep)
            fig_l = heatmap_residuo(iep, tema) if met == "residuo" else heatmap_iep(iep, tema)
        else:
            iep = lift_residuos(df)
            fig_l = heatmap_residuo(iep, tema)
        valor, dica = "n", "Ocorrências"
        if met == "part_total":
            valor, dica = "part_total", "% do recorte (denominador = universo, não o Top N)"
        elif met == "part_linha":
            valor, dica = "part_linha", "% da linha (células visíveis; categorias não são mutuamente exclusivas entre instituições)"
        elif met == "part_coluna":
            valor, dica = "part_coluna", "% da coluna (células visíveis)"
        elif met == "lift":
            fig = heatmap_iep(iep, tema) if "iep" in iep.columns else heatmap_cruzado(iep.assign(n=iep.get("lift", iep["n"])), tema, valor="n", dica="Lift")
            try:
                sank = sankey_cat(_CAPA.cruz_sankey(rec), tema)
            except Exception:
                sank = vazio
            return txt, fig, fig_l, sank, ticket
        elif met == "residuo":
            fig = fig_l
            try:
                sank = sankey_cat(_CAPA.cruz_sankey(rec), tema)
            except Exception:
                sank = vazio
            return txt, fig, fig_l, sank, ticket
        fig = heatmap_cruzado(df, tema, valor=valor if valor in df.columns else "n", dica=dica)
        try:
            sank = sankey_cat(_CAPA.cruz_sankey(rec), tema)
        except Exception:
            sank = vazio
        return txt, fig, fig_l, sank, ticket

    @app.callback(
        Output("cruz-si-txt", "children"),
        Output("cruz-si-heat", "figure"),
        Output("cruz-si-div", "children"),
        Output("cruz-si-grp", "children"),
        Output("cruz-si-tab", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-cruz-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _sim(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "similaridade":
            raise PreventUpdate
        tema = tema or "light"
        rec, modo = _uni(filtros, ctrl)
        dim = _ctrl(ctrl).get("sim_dim") or "assunto"
        if dim not in {"assunto", "classe", "uf", "ano"}:
            dim = "assunto"
        shares = _CAPA.shares_inst(dim, rec)
        vazio = figura_vazia(tema=tema)
        if shares.empty:
            return banner(f"{modo}. Sem perfil de {dim}."), vazio, None, None, estado("Sem dados.")
        pares = similaridade_cosseno(shares)
        slugs = sorted(shares["slug"].unique())
        mat = matriz_similaridade(pares, slugs)
        js = jensen_shannon(shares)
        rank = shares.groupby("rotulo")["n"].sum().reset_index()
        dist = diversidade(rank.rename(columns={"rotulo": "x"}))
        txt = html.P(
            f"{modo}. Cosseno do perfil de {dim} (participações). "
            f"Instituição sem registros neste perfil fica de fora (Banrisul sem coleta não vira vetor de zeros). "
            f"Não confundir com Jaccard de CNJs."
        )
        div_txt = html.Div(
            [
                html.P(f"HHI de {dim}: {_fmt(dist['hhi'])} (ocorrências). Entropia {dist['entropia']:.2f} nats. N efetivo {dist['n_efetivo']:.1f}."),
                html.P("Não compara instituições com universos de categorias incompatíveis. Não é diversificação financeira."),
            ]
        )
        grupos = agrupamento_hierarquico(pares, slugs, 0.55)
        grp = html.Div(
            [
                html.P("Cosseno ≥ 0,55."),
                html.Ul([html.Li(" · ".join(CURTO_POR_SLUG.get(s, s) for s in g)) for g in grupos]),
                html.P("Grupos sem nome de risco ou de grupo econômico."),
            ]
        )
        tab_src = []
        if not pares.empty:
            tab_src = [
                {
                    "a": CURTO_POR_SLUG.get(r.a, r.a),
                    "b": CURTO_POR_SLUG.get(r.b, r.b),
                    "cosseno": round(float(r.cosseno), 4),
                    "n_a": int(r.n_a),
                    "n_b": int(r.n_b),
                }
                for r in pares.itertuples()
            ]
        if not js.empty:
            js_map = {(r.a, r.b): r.js for r in js.itertuples()}
            for row in tab_src:
                sa, sb = _SLUG_POR_CURTO.get(row["a"]), _SLUG_POR_CURTO.get(row["b"])
                row["js"] = round(float(js_map.get((sa, sb), js_map.get((sb, sa), 0))), 4)
        tab = tabela_analitica(
            tab_src,
            [
                {"name": "A", "id": "a"},
                {"name": "B", "id": "b"},
                {"name": "Cosseno", "id": "cosseno"},
                {"name": "JS", "id": "js"},
                {"name": "N A", "id": "n_a"},
                {"name": "N B", "id": "n_b"},
            ],
            "cruz-simt",
            decimais=["cosseno", "js"],
        )
        return txt, heatmap_sim(mat, tema), div_txt, grp, tab

    @app.callback(
        Output("cruz-e-met", "children"),
        Output("cruz-e-fig", "figure"),
        Output("cruz-e-tab", "children"),
        Output("cruz-e-inv", "children"),
        Input("store-pagina", "data"),
        Input("store-filtros", "data"),
        Input("store-cruz-ctrl", "data"),
        Input("store-tema", "data"),
    )
    def _exp(pagina, filtros, ctrl, tema):
        if not _pag(pagina) or _ctrl(ctrl)["aba"] != "explorador":
            raise PreventUpdate
        tema = tema or "light"
        rec, modo = _uni(filtros, ctrl)
        c = _ctrl(ctrl)
        da, db = c.get("dim_a"), c.get("dim_b")
        vazio = figura_vazia(tema=tema)
        if da not in DIM_PERMITIDAS or db not in DIM_PERMITIDAS:
            return banner("Dimensão fora da allowlist."), vazio, None, None
        if da == db:
            return banner("Escolha duas dimensões distintas."), vazio, None, None
        df = _CAPA.cruzamento_dims(da, db, rec, limite=int(c.get("top_n") or 12))
        tot = float(df["total_n"].iloc[0]) if not df.empty and "total_n" in df.columns else 0
        txt = html.P(
            f"{modo}. Células limitadas a {c.get('top_n')}. Denominador de participação = total de ocorrências do universo ({_fmt(tot)}), não o Top N. "
            "V de Cramér e p-valores não são apresentados: ocorrências de CNJs compartilhados violam independência."
        )
        viz = c.get("viz") or "heatmap"
        if df.empty:
            fig, tab = vazio, estado("Sem células.")
        else:
            df = df.copy()
            df["part_total"] = df["n"] / tot if tot else None
            if da == "slug":
                df["dim_a"] = df["dim_a"].map(lambda s: CURTO_POR_SLUG.get(s, s))
            if db == "slug":
                df["dim_b"] = df["dim_b"].map(lambda s: CURTO_POR_SLUG.get(s, s))
            if viz == "treemap":
                fig = treemap_cruz(df, tema)
            elif viz == "barras":
                tmp = df.rename(columns={"dim_a": "rotulo"}).copy()
                tmp["rotulo"] = tmp["rotulo"].astype(str).str.slice(0, 40) + " · " + tmp["dim_b"].astype(str).str.slice(0, 24)
                tmp["total_n"] = tot
                fig = barras_ranking(tmp, tema)
            else:
                fig = heatmap_cruzado(df, tema, valor="n")
            tab = tabela_analitica(
                _records(df.head(40)),
                [{"name": da, "id": "dim_a"}, {"name": db, "id": "dim_b"}, {"name": "Ocorrências", "id": "n"}, {"name": "% universo", "id": "part_total"}],
                "cruz-et",
                percentuais=["part_total"],
            )
        inv = c.get("inv") or {}
        bloco = estado("Clique em um par da matriz, numa combinação ou numa faixa de multiplicidade para listar os CNJs. Paginação no servidor.")
        try:
            if inv.get("tipo") == "par":
                n = _CAPA.cruz_par_contar(inv["a"], inv["b"], rec)
                page = _CAPA.cruz_par_pagina(inv["a"], inv["b"], rec, pagina=int(c.get("pagina") or 1), tamanho=25)
                bloco = html.Div(
                    [
                        html.P(f"{PROCESSOS_COMUM} {CURTO_POR_SLUG.get(inv['a'])} ∩ {CURTO_POR_SLUG.get(inv['b'])}: {_fmt(n)} CNJs distintos."),
                        tabela_analitica(_records(page.head(50)), [{"name": k, "id": k} for k in ("banco_curto", "numero_processo", "assunto_folha", "tribunal", "uf")], "cruz-inv"),
                    ]
                )
            elif inv.get("tipo") == "combo":
                n = _CAPA.cruz_combo_contar(inv["combo"], rec)
                page = _CAPA.cruz_combo_pagina(inv["combo"], rec, pagina=int(c.get("pagina") or 1), tamanho=25)
                bloco = html.Div(
                    [
                        html.P(f"Interseção exclusiva {combo_rotulo(inv['combo'])}: {_fmt(n)} processos."),
                        tabela_analitica(_records(page.head(50)), [{"name": k, "id": k} for k in page.columns if k in ("banco_curto", "numero_processo", "assunto", "tribunal", "uf")], "cruz-invc"),
                    ]
                )
        except Exception as e:
            bloco = banner(f"Investigação indisponível: {e}", True)
        return txt, fig, tab, bloco

    @app.callback(
        Output("cruz-download", "data"),
        Input("cruz-e-csv", "n_clicks"),
        State("store-pagina", "data"),
        State("store-filtros", "data"),
        State("store-cruz-ctrl", "data"),
        prevent_initial_call=True,
    )
    def _csv(_n, pagina, filtros, ctrl):
        if not _pag(pagina):
            raise PreventUpdate
        rec, modo = _uni(filtros, ctrl)
        pares = _CAPA.cruz_pares(rec)
        meta = {
            "modulo": "cruzamentos",
            "universo": modo,
            "data_exportacao": date.today().isoformat(),
            "n_exportado": len(pares),
            "aviso": "Interseção de CNJs na pesquisa institucional. Não é polo nem risco jurídico.",
        }
        return dict(content=csv_recorte(pares, meta), filename="juris-cruzamentos-pares.csv", type="text/csv")
