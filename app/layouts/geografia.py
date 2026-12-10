from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dcc, html
from dash.exceptions import PreventUpdate

from app.components.chart_card import GRAPH_CONFIG, ajuda_grafico, chart_card
from app.dicas_graficos import dica as dica_g, kpi as kpi_d
from app.components.page_header import page_header
from app.components.tabela import tabela_analitica
from app.filtros import VAZIO, novo, opcoes_instituicao, opcoes_uf
from app.nomenclatura import DICA_GEO, PROCESSOS_UNICOS, VOLUME_PROC
from jusbr_analises import CapaAnalise
from jusbr_analises.catalogo import CURTO_POR_SLUG, GEOJSON_NOME_UF
from jusbr_analises.concentracao import concentracao_cr, hhi
from jusbr_analises.metricas import CONTRATOS
from jusbr_analises.viz.figuras import altura_heatmap, barras_assunto, barras_uf, figura_vazia, heatmap_banco_uf, linhas_tempo, mapa_brasil_uf
from jusbr_analises.viz.tema import CORES_POR_SLUG, ESCALA_DIVERGENTE, aplicar

_CAPA = CapaAnalise()


def _fmt(n) -> str:
    try:
        return f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def _pct(v) -> str:
    if v is None:
        return "—"
    return f"{100 * float(v):.1f}%".replace(".", ",")


def _pag(p) -> bool:
    return (p or "visao-geral") == "geografia"


def _records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    return json.loads(df.to_json(orient="records"))


def _geo_df(recorte) -> pd.DataFrame:
    df = _CAPA.banco_uf(recorte=recorte)
    so = df[df["uf"].notna() & (df["uf"].astype(str) != "")]
    return so


def layout_geografia() -> html.Div:
    return html.Div(
        [
            page_header(
                titulo="Geografia",
                lede="Inteligência territorial da capa com UF estadual. Sem taxas por habitante.",
            ),
            html.Div(
                className="ji-grid",
                children=[
                    html.Div("Mapa analítico", className="ji-span-12 ji-group-title"),
                    chart_card(
                        titulo="Brasil por UF",
                        graph_id="geo4-mapa",
                        className="ji-span-8",
                        descricao="Clique para filtrar. Escala muda com o modo.",
                        dica=dica_g("geo4-mapa"),
                        controles=[
                            dcc.Dropdown(
                                id="geo4-modo",
                                className="ji-dd",
                                options=[
                                    {"label": VOLUME_PROC, "value": "n"},
                                    {"label": "Participação geográfica", "value": "part"},
                                    {"label": "Volume de consignado", "value": "cons"},
                                    {"label": "Proporção de consignado", "value": "pcons"},
                                    {"label": "QL de uma instituição", "value": "ql"},
                                ],
                                value="n",
                                clearable=False,
                            ),
                            dcc.Dropdown(id="geo4-ql-inst", options=opcoes_instituicao(), placeholder="Instituição (modo QL)", clearable=True, className="ji-dd"),
                            html.Button("Mapa", id="geo4-btn-mapa", n_clicks=0, className="ji-chip is-active", type="button"),
                            html.Button("Ranking", id="geo4-btn-rank", n_clicks=0, className="ji-chip", type="button"),
                            html.Button("Linear", id="geo4-lin", n_clicks=0, className="ji-chip is-active", type="button"),
                            html.Button("Log", id="geo4-log", n_clicks=0, className="ji-chip", type="button"),
                        ],
                        corpo=html.Div(
                            [
                                html.Div(id="wrap-geo4-mapa", children=dcc.Graph(id="geo4-mapa", config={**GRAPH_CONFIG, "scrollZoom": True}, style={"height": "540px"})),
                                html.Div(id="wrap-geo4-rank", style={"display": "none"}, children=dcc.Graph(id="geo4-rank", config=GRAPH_CONFIG, style={"height": "540px"})),
                            ]
                        ),
                    ),
                    html.Div(
                        className="ji-span-4 ji-stack",
                        children=[
                            html.Div(id="geo4-perfil", className="ji-kpi"),
                            html.Button("Ver instituição predominante", id="btn-ir-inst", n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
                            html.Button("Investigar processos", id={"tipo": "ir-proc", "src": "geo"}, n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
                            html.P(id="geo4-legenda", className="ji-meta"),
                        ],
                    ),
                    html.Div("Perfil estadual", className="ji-span-12 ji-group-title"),
                    chart_card(titulo="Instituições no estado", graph_id="geo4-inst", className="ji-span-6", dica=dica_g("geo4-inst")),
                    chart_card(titulo="Assuntos no estado", graph_id="geo4-ass", className="ji-span-6", dica=dica_g("geo4-ass")),
                    chart_card(titulo="Ajuizamentos no estado", graph_id="geo4-tempo", className="ji-span-12", zoom=True, dica=dica_g("geo4-tempo")),
                    html.Div("Comparação de UFs (2 a 4)", className="ji-span-12 ji-group-title"),
                    dcc.Dropdown(id="geo4-cmp", options=opcoes_uf(), multi=True, placeholder="Estados", className="ji-span-12 ji-dd"),
                    chart_card(titulo="Volumes comparados", graph_id="geo4-cmp-vol", className="ji-span-6", dica=dica_g("geo4-cmp-vol")),
                    chart_card(titulo="Consignado comparado", graph_id="geo4-cmp-cons", className="ji-span-6", dica=dica_g("geo4-cmp-cons")),
                    html.Div("Matriz instituição × UF", className="ji-span-12 ji-group-title"),
                    html.Div(
                        className="ji-span-12 ji-filter",
                        children=dcc.Dropdown(
                            id="geo4-heat-modo",
                            className="ji-dd",
                            options=[
                                {"label": "Volume absoluto", "value": "n"},
                                {"label": "% na instituição", "value": "pinst"},
                                {"label": "% na UF", "value": "puf"},
                                {"label": "Quociente locacional", "value": "ql"},
                            ],
                            value="n",
                            clearable=False,
                        ),
                    ),
                    chart_card(titulo="Heatmap avançado", graph_id="geo4-heat", className="ji-span-12", descricao="Hover traz contagem absoluta e o índice do modo.", dica=dica_g("geo4-heat")),
                    html.Div(id="geo4-tab", className="ji-span-12"),
                    html.P(CONTRATOS["ql"].descricao + " " + CONTRATOS["ql"].filtros, className="ji-span-12 ji-meta"),
                ],
            ),
        ]
    )


def registrar(app: Dash) -> None:
    @app.callback(
        Output("store-filtros", "data", allow_duplicate=True),
        Input("geo4-mapa", "clickData"),
        Input("geo4-rank", "clickData"),
        State("store-filtros", "data"),
        prevent_initial_call=True,
    )
    def _click_uf(click_m, click_r, estado):
        from dash import ctx

        estado = {**VAZIO, **(estado or {})}
        clique = click_m if ctx.triggered_id == "geo4-mapa" else click_r
        if not clique:
            raise PreventUpdate
        pt = (clique.get("points") or [{}])[0]
        uf = pt.get("location") or pt.get("y")
        if not uf and isinstance(pt.get("customdata"), list):
            uf = pt["customdata"][0]
        if not uf:
            raise PreventUpdate
        uf = str(uf)
        atuais = list(estado.get("ufs") or [])
        if uf in atuais:
            atuais = [u for u in atuais if u != uf]
        else:
            atuais.append(uf)
        return novo({**estado, "ufs": atuais})

    @app.callback(
        Output("geo4-mapa", "figure"),
        Output("geo4-rank", "figure"),
        Output("geo4-legenda", "children"),
        Input("store-filtros", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
        Input("geo4-modo", "value"),
        Input("geo4-ql-inst", "value"),
        Input("geo4-log", "n_clicks"),
        Input("geo4-lin", "n_clicks"),
        State("geo4-lin", "n_clicks"),
    )
    def _mapa(filtros, tema, pagina, modo, slug_ql, nlog, nlin, _):
        if not _pag(pagina):
            raise PreventUpdate
        tema = tema or "light"
        recorte = {**VAZIO, **(filtros or {})}
        so = _geo_df(recorte)
        sel = list(recorte.get("ufs") or [])
        if so.empty:
            z = figura_vazia("Sem UF neste recorte.", tema=tema)
            return z, z, "Sem recorte geográfico."
        agg = so.groupby("uf", as_index=False).agg(n=("n", "sum"))
        cons_df = _cons_por_uf(recorte)
        mapa = agg.merge(cons_df[["uf", "cons"]], on="uf", how="left") if cons_df is not None and not cons_df.empty else agg
        if "cons" not in mapa.columns:
            mapa["cons"] = 0
        mapa["cons"] = mapa["cons"].fillna(0)
        total = float(mapa["n"].sum()) or 1
        mapa["part"] = mapa["n"] / total
        mapa["pcons"] = mapa["cons"] / mapa["n"].replace(0, pd.NA)
        coluna, legenda, div = "n", VOLUME_PROC, False
        if modo == "part":
            coluna, legenda = "part", "Participação"
        elif modo == "cons":
            coluna, legenda = "cons", "Consignado"
        elif modo == "pcons":
            coluna, legenda = "pcons", "Proporção consignado"
        elif modo == "ql":
            ql = _CAPA.ql(recorte=recorte)
            if slug_ql:
                q1 = ql[ql["slug"] == slug_ql].groupby("uf", as_index=False).agg(ql=("ql", "mean"), n=("n", "sum"))
                mapa = mapa.merge(q1, on="uf", how="left")
            else:
                mapa["ql"] = None
            coluna, legenda, div = "ql", "QL", True
        fig_m = mapa_brasil_uf(mapa, tema=tema, selecionadas=sel, coluna=coluna, legenda=legenda, divergente=div, altura=540)
        fig_r = barras_uf(mapa.rename(columns={coluna: "n"})[["uf", "n"]].dropna(), tema=tema)
        txt = f"Modo: {legenda}. Unidade no hover. Federal sem UF fora do mapa."
        return fig_m, fig_r, txt

    @app.callback(
        Output("wrap-geo4-mapa", "style"),
        Output("wrap-geo4-rank", "style"),
        Output("geo4-btn-mapa", "className"),
        Output("geo4-btn-rank", "className"),
        Input("geo4-btn-mapa", "n_clicks"),
        Input("geo4-btn-rank", "n_clicks"),
    )
    def _toggle(a, b):
        from dash import ctx
        if ctx.triggered_id == "geo4-btn-rank":
            return {"display": "none"}, {"display": "block"}, "ji-chip", "ji-chip is-active"
        return {"display": "block"}, {"display": "none"}, "ji-chip is-active", "ji-chip"

    @app.callback(
        Output("geo4-perfil", "children"),
        Output("geo4-inst", "figure"),
        Output("geo4-ass", "figure"),
        Output("geo4-tempo", "figure"),
        Input("store-filtros", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
    )
    def _perfil_uf(filtros, tema, pagina):
        if not _pag(pagina):
            raise PreventUpdate
        tema = tema or "light"
        recorte = {**VAZIO, **(filtros or {})}
        ufs = list(recorte.get("ufs") or [])
        vazio = figura_vazia("Sem registros geográficos neste recorte.", tema=tema)
        rec_graf = recorte if len(ufs) != 1 else {**recorte, "ufs": [ufs[0]]}
        so = _geo_df(rec_graf)
        inst = so.groupby(["slug", "banco_curto"], as_index=False)["n"].sum().sort_values("n", ascending=False)
        q = _CAPA.qualidade(recorte=rec_graf)
        linha = q.iloc[0] if not q.empty else None
        if len(ufs) == 1:
            uf = ufs[0]
            cr = concentracao_cr(inst, 3)
            nome = GEOJSON_NOME_UF.get(uf, uf)
            perfil = [
                html.Div(
                    className="ji-chart-title-row",
                    children=[
                        html.Div("Perfil estadual", className="ji-kpi-label"),
                        ajuda_grafico(kpi_d("geo4-perfil")),
                    ],
                ),
                html.Div(nome, className="ji-kpi-value"),
                html.Div(
                    f"{_fmt(linha['ocorrencias'])} ocorrências · {_fmt(linha['cnj_unicos'])} {PROCESSOS_UNICOS.lower()}"
                    if linha is not None
                    else "",
                    className="ji-kpi-hint",
                    title=DICA_GEO,
                ),
                html.Div(f"CR3 no estado: {_pct(cr.get('pct'))}", className="ji-meta"),
                html.Div("Não é litigiosidade por habitante.", className="ji-meta"),
            ]
        else:
            perfil = _painel_recorte(recorte, so, linha, ufs)
        fig_i = go.Figure(go.Bar(x=inst["n"], y=inst["banco_curto"], orientation="h", marker_color=[CORES_POR_SLUG.get(s, "#64748B") for s in inst["slug"]])) if not inst.empty else vazio
        if not inst.empty:
            fig_i = aplicar(fig_i, tema=tema)
        ass = _CAPA.assuntos(limite=12, recorte=rec_graf)
        tempo = _CAPA.ajuizamento(recorte=rec_graf)
        return perfil, fig_i, barras_assunto(ass, tema=tema) if not ass.empty else vazio, linhas_tempo(tempo, tema=tema) if not tempo.empty else vazio

    @app.callback(
        Output("geo4-cmp-vol", "figure"),
        Output("geo4-cmp-cons", "figure"),
        Input("geo4-cmp", "value"),
        Input("store-filtros", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
    )
    def _cmp(ufs, filtros, tema, pagina):
        if not _pag(pagina):
            raise PreventUpdate
        tema = tema or "light"
        ufs = [u for u in (ufs or [])][:4]
        vazio = figura_vazia("Selecione 2 a 4 UFs.", tema=tema)
        if len(ufs) < 2:
            return vazio, vazio
        recorte = {**VAZIO, **(filtros or {})}
        so = _geo_df({**recorte, "ufs": ufs})
        vol = so.groupby("uf", as_index=False)["n"].sum()
        fig1 = px.bar(vol, x="uf", y="n", labels={"n": VOLUME_PROC, "uf": "UF"})
        fig1 = aplicar(fig1, tema=tema)
        cons = _cons_por_uf({**recorte, "ufs": ufs})
        fig2 = px.bar(cons, x="uf", y="cons", labels={"cons": "Consignado", "uf": "UF"}) if not cons.empty else vazio
        if not cons.empty:
            fig2 = aplicar(fig2, tema=tema)
        return fig1, fig2

    @app.callback(
        Output("geo4-heat", "figure"),
        Output("geo4-tab", "children"),
        Input("store-filtros", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
        Input("geo4-heat-modo", "value"),
    )
    def _heat(filtros, tema, pagina, modo):
        if not _pag(pagina):
            raise PreventUpdate
        tema = tema or "light"
        recorte = {**VAZIO, **(filtros or {})}
        if modo == "ql":
            df = _CAPA.ql(recorte=recorte)
            if df.empty:
                return figura_vazia("Sem QL.", tema=tema), html.Div()
            piv = df.pivot_table(index="banco_curto", columns="uf", values="ql", aggfunc="mean")
            fig = go.Figure(go.Heatmap(z=piv.to_numpy(), x=list(piv.columns), y=list(piv.index), colorscale=ESCALA_DIVERGENTE, zmid=1, colorbar=dict(title="QL"), customdata=df.pivot_table(index="banco_curto", columns="uf", values="n", aggfunc="sum").reindex(index=piv.index, columns=piv.columns).to_numpy(), hovertemplate="QL %{z:.2f}<br>Ocorrências %{customdata}<extra>%{y} · %{x}</extra>"))
            fig = aplicar(fig, tema=tema)
            fig.update_layout(height=altura_heatmap(len(piv.index), len(piv.columns)))
            return fig, html.Div()
        so = _geo_df(recorte)
        if so.empty:
            return figura_vazia("Sem UF.", tema=tema), html.Div()
        piv_n = so.pivot_table(index="banco_curto", columns="uf", values="n", aggfunc="sum", fill_value=0)
        if modo == "pinst":
            z = piv_n.div(piv_n.sum(axis=1).replace(0, pd.NA), axis=0)
            titulo = "% na instituição"
        elif modo == "puf":
            z = piv_n.div(piv_n.sum(axis=0).replace(0, pd.NA), axis=1)
            titulo = "% na UF"
        else:
            z = piv_n
            titulo = "Ocorrências"
        fig = heatmap_banco_uf(z if modo == "n" else z.fillna(0), tema=tema)
        fig.update_traces(
            customdata=piv_n.to_numpy(),
            hovertemplate="Valor %{z}<br>Ocorrências %{customdata}<extra>%{y} · %{x}</extra>",
            colorbar=dict(title=titulo),
        )
        fig.update_layout(height=altura_heatmap(len(piv_n.index), len(piv_n.columns)))
        linhas = _records(so.groupby(["banco_curto", "uf"], as_index=False)["n"].sum())
        tab = tabela_analitica(
            linhas,
            [{"name": "Instituição", "id": "banco_curto"}, {"name": "UF", "id": "uf"}, {"name": "Ocorrências", "id": "n"}],
            "tbl-geo-heat",
            numericas=["n"],
        )
        return aplicar(fig, tema=tema) if modo != "n" else fig, tab


def _painel_recorte(recorte: dict, so: pd.DataFrame, linha, ufs: list[str]) -> list:
    n_uf = int(so["uf"].nunique()) if not so.empty else 0
    tot = int(so["n"].sum()) if not so.empty else 0
    top = so.groupby("uf", as_index=False)["n"].sum().sort_values("n", ascending=False).head(3) if not so.empty else pd.DataFrame()
    top_txt = ", ".join(f"{r.uf} ({_fmt(r.n)})" for r in top.itertuples()) if not top.empty else "—"
    inst_n = int(so["slug"].nunique()) if not so.empty and "slug" in so.columns else 0
    sel = f"{len(ufs)} UFs no filtro." if ufs else "Nenhuma UF filtrada — recorte geográfico completo."
    unicos = _fmt(linha["cnj_unicos"]) if linha is not None else "—"
    return [
        html.Div(
            className="ji-chart-title-row",
            children=[
                html.Div("Recorte geográfico", className="ji-kpi-label"),
                ajuda_grafico(kpi_d("geo4-perfil")),
            ],
        ),
        html.Div(_fmt(tot), className="ji-kpi-value ji-num"),
        html.Div(f"{VOLUME_PROC} com UF estadual", className="ji-kpi-hint", title=DICA_GEO),
        html.Div(f"{unicos} {PROCESSOS_UNICOS.lower()} · {inst_n} instituições · {n_uf} UFs", className="ji-meta"),
        html.Div(f"Maiores volumes: {top_txt}", className="ji-meta"),
        html.Div(sel + " Clique no mapa para abrir o perfil estadual.", className="ji-meta"),
    ]


def _cons_por_uf(recorte: dict) -> pd.DataFrame:
    from jusbr_analises.db import ler_sql
    from jusbr_analises.queries import I, P, PADRAO_CONSIGNADO, clausula_recorte

    clause, params = clausula_recorte(recorte)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT p.uf,
               COUNT(*) FILTER (WHERE p.assunto ILIKE :cons) AS cons,
               COUNT(*) AS n
        FROM {P} p
        JOIN {I} i ON i.id = p.instituicao_id
        WHERE p.uf IS NOT NULL AND BTRIM(p.uf) <> ''{extra}
        GROUP BY p.uf
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )
