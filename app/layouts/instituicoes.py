from __future__ import annotations

import json

import pandas as pd
from dash import Dash, Input, Output, State, dcc, html, no_update
from dash.exceptions import PreventUpdate

from app.components.chart_card import GRAPH_CONFIG, chart_card
from app.components.kpi_card import kpi_card
from app.dicas_graficos import dica as dica_g
from app.components.page_header import page_header
from app.components.ranking import bloco_cr
from app.components.tabela import tabela_analitica
from app.filtros import VAZIO, opcoes_instituicao
from app.nomenclatura import PROCESSOS, PROCESSOS_EXCL, PROCESSOS_MULTI, PROCESSOS_UNICOS
from jusbr_analises import CapaAnalise
from jusbr_analises.catalogo import CURTO_POR_SLUG, GEOJSON_NOME_UF, NOME_POR_SLUG
from jusbr_analises.concentracao import concentracao_cr, hhi
from jusbr_analises.indices import ROTULO_STATUS
from jusbr_analises.metricas import CONTRATOS
from jusbr_analises.viz.figuras import altura_heatmap, barras_assunto, barras_uf, figura_vazia, heatmap_banco_uf, linhas_tempo
from jusbr_analises.viz.tema import CORES_POR_SLUG, ESCALA_DIVERGENTE, aplicar, tokens
import plotly.express as px
import plotly.graph_objects as go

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


def _records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    return json.loads(df.to_json(orient="records"))


def _pag(p) -> bool:
    return (p or "visao-geral") == "instituicoes"


def layout_instituicoes() -> html.Div:
    return html.Div(
        [
            page_header(
                titulo="Instituições",
                lede="Inteligência bancária sobre a capa monitorada — não é o mercado brasileiro.",
            ),
            html.Div(
                className="ji-grid",
                children=[
                    html.Div("Panorama institucional", className="ji-span-12 ji-group-title"),
                    html.Div(
                        className="ji-span-12",
                        children=dcc.Loading(html.Div(id="inst-tabela"), type="dot"),
                    ),
                    html.Div(id="inst-cr", className="ji-span-12"),
                    html.P(
                        "Exclusivos e processos em múltiplas instituições usam o recorte atual. Associação via pesquisa de CNPJ, não polo comprovado.",
                        className="ji-span-12 ji-meta",
                    ),
                    html.Div("Perfil da instituição", className="ji-span-12 ji-group-title"),
                    html.Div(
                        className="ji-span-12 ji-filter",
                        children=[
                            dcc.Dropdown(id="inst-perfil-slug", options=opcoes_instituicao(), placeholder="Selecionar instituição", className="ji-dd"),
                            html.Button("Abrir em Geografia", id="btn-ir-geo", n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
                            html.Button("Investigar processos", id={"tipo": "ir-proc", "src": "inst"}, n_clicks=0, className="ji-btn ji-btn-ghost", type="button"),
                        ],
                    ),
                    html.Div(id="inst-perfil-kpis", className="ji-span-12 ji-kpis-primary"),
                    chart_card(titulo="UFs da instituição", graph_id="inst-perfil-uf", className="ji-span-6", descricao="Só UF estadual na capa.", dica=dica_g("inst-perfil-uf")),
                    chart_card(titulo="Assuntos da instituição", graph_id="inst-perfil-ass", className="ji-span-6", dica=dica_g("inst-perfil-ass")),
                    chart_card(titulo="Classes processuais", graph_id="inst-perfil-cls", className="ji-span-6", dica=dica_g("inst-perfil-cls")),
                    chart_card(titulo="Ramo da Justiça", graph_id="inst-perfil-ramo", className="ji-span-6", dica=dica_g("inst-perfil-ramo")),
                    chart_card(titulo="Ajuizamentos", graph_id="inst-perfil-tempo", className="ji-span-12", zoom=True, dica=dica_g("inst-perfil-tempo")),
                    html.Div("Comparador (2 a 4 instituições)", className="ji-span-12 ji-group-title"),
                    html.Div(
                        className="ji-span-12 ji-filter",
                        children=dcc.Dropdown(id="inst-cmp", options=opcoes_instituicao(), multi=True, placeholder="Duas a quatro instituições", className="ji-dd"),
                    ),
                    html.Div(id="inst-cmp-aviso", className="ji-span-12"),
                    chart_card(titulo="Volume e consignado", graph_id="inst-cmp-vol", className="ji-span-6", dica=dica_g("inst-cmp-vol")),
                    chart_card(titulo="Evolução comparada", graph_id="inst-cmp-tempo", className="ji-span-6", dica=dica_g("inst-cmp-tempo")),
                    chart_card(titulo="Assuntos comparados", graph_id="inst-cmp-ass", className="ji-span-12", dica=dica_g("inst-cmp-ass")),
                    html.Div(
                        "Especialização processual (IEP)",
                        className="ji-span-12 ji-group-title",
                        title=CONTRATOS["iep"].descricao,
                    ),
                    html.P(
                        "Universo de referência do IEP: omite filtros de instituição, assunto e consignado; preserva ramo, período e UF. IEP=1 é proporcionalidade, não risco.",
                        className="ji-span-12 ji-meta",
                    ),
                    chart_card(titulo="Heatmap instituição × assunto (IEP)", graph_id="inst-iep-heat", className="ji-span-8", dica=dica_g("inst-iep-heat")),
                    chart_card(titulo="Volume × IEP", graph_id="inst-iep-disp", className="ji-span-4", dica=dica_g("inst-iep-disp")),
                    html.Div(id="inst-iep-tab", className="ji-span-12"),
                ],
            ),
        ]
    )


def registrar(app: Dash) -> None:
    @app.callback(
        Output("inst-tabela", "children"),
        Output("inst-cr", "children"),
        Input("store-filtros", "data"),
        Input("store-pagina", "data"),
    )
    def _panorama(filtros, pagina):
        if not _pag(pagina):
            raise PreventUpdate
        recorte = {**VAZIO, **(filtros or {})}
        df = _CAPA.panorama_institucional(recorte=recorte)
        cr3 = concentracao_cr(df, 3)
        cr5 = concentracao_cr(df, 5)
        hh = hhi(df)
        linhas = []
        for _, r in df.iterrows():
            linhas.append(
                {
                    "Instituição": r.get("banco_curto"),
                    "Ocorrências": int(r["n"]),
                    "Participação %": round(100 * float(r["part"] or 0), 1),
                    PROCESSOS_UNICOS: int(r["cnj_unicos"]),
                    PROCESSOS_EXCL: int(r["exclusivos"]),
                    PROCESSOS_MULTI: int(r["compartilhados"]),
                    "Consignado": int(r["n_cons"]),
                    "% consignado": None if r["part_cons"] is None else round(100 * float(r["part_cons"]), 1),
                    "UFs": int(r["n_ufs"]),
                    "Situação": ROTULO_STATUS.get(r.get("status_inst"), r.get("status_inst")),
                    "slug": r["slug"],
                }
            )
        cols = [{"name": c, "id": c} for c in linhas[0].keys() if c != "slug"] if linhas else []
        tab = tabela_analitica(
            linhas,
            cols,
            "tbl-inst-panorama",
            percentuais=["Participação %", "% consignado"],
        )
        return tab, bloco_cr(cr3, cr5, hh)

    @app.callback(
        Output("inst-perfil-kpis", "children"),
        Output("inst-perfil-uf", "figure"),
        Output("inst-perfil-ass", "figure"),
        Output("inst-perfil-cls", "figure"),
        Output("inst-perfil-ramo", "figure"),
        Output("inst-perfil-tempo", "figure"),
        Input("inst-perfil-slug", "value"),
        Input("store-filtros", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
    )
    def _perfil(slug, filtros, tema, pagina):
        if not _pag(pagina):
            raise PreventUpdate
        tema = tema or "light"
        vazio = figura_vazia("Selecione uma instituição.", tema=tema)
        if not slug:
            return html.Div("Selecione uma instituição no menu acima.", className="ji-meta"), vazio, vazio, vazio, vazio, vazio
        recorte = {**VAZIO, **(filtros or {})}
        recorte_p = {**recorte, "instituicoes": [slug]}
        pan = _CAPA.panorama_institucional(recorte=recorte)
        row = pan[pan["slug"] == slug]
        if row.empty:
            return html.Div("Instituição sem linha no recorte."), vazio, vazio, vazio, vazio, vazio
        r = row.iloc[0]
        ordenado = pan.sort_values("n", ascending=False)
        pos = int((ordenado["slug"] == slug).values.nonzero()[0][0]) + 1 if slug in list(ordenado["slug"]) else "—"
        kpis = [
            kpi_card(kpi_id="inst-k-nome", titulo="Instituição", valor=CURTO_POR_SLUG.get(slug, slug), complemento=NOME_POR_SLUG.get(slug, ""), icone="building"),
            kpi_card(kpi_id="inst-k-pos", titulo="Posição / processos", valor=f"{pos}º · {_fmt(r['n'])}", complemento=f"{_pct(r['part'])} do recorte", icone="file"),
            kpi_card(kpi_id="inst-k-cnj", titulo="Únicos · exclusivos · várias instituições", valor=_fmt(r["cnj_unicos"]), complemento=f"{_fmt(r['exclusivos'])} excl. · {_fmt(r['compartilhados'])} em várias inst.", icone="cross"),
            kpi_card(kpi_id="inst-k-cons", titulo="Consignado na instituição", valor=_fmt(r["n_cons"]), complemento=_pct(r["part_cons"]), icone="layout", accent="amber"),
        ]
        geo = _CAPA.mapa_uf(recorte=recorte_p)
        ass = _CAPA.assuntos(limite=12, recorte=recorte_p)
        cls = _CAPA.classes(limite=12, recorte=recorte_p)
        ramo = _CAPA.ramos_banco(recorte=recorte_p)
        tempo = _CAPA.ajuizamento(recorte=recorte_p)
        fig_cls = figura_vazia("Sem classe.", tema=tema)
        if not cls.empty:
            d = cls.groupby("classe_nome" if "classe_nome" in cls.columns else "classe", as_index=False)["n"].sum().sort_values("n").tail(10)
            ycol = "classe_nome" if "classe_nome" in d.columns else "classe"
            fig_cls = go.Figure(go.Bar(x=d["n"], y=d[ycol], orientation="h", marker_color=CORES_POR_SLUG.get(slug, "#2563EB")))
            fig_cls = aplicar(fig_cls, tema=tema)
        fig_ramo = figura_vazia("Sem ramo.", tema=tema)
        if not ramo.empty:
            d = ramo.groupby("ramo_rotulo" if "ramo_rotulo" in ramo.columns else "ramo", as_index=False)["n"].sum()
            ycol = "ramo_rotulo" if "ramo_rotulo" in d.columns else "ramo"
            fig_ramo = px.bar(d, x="n", y=ycol, orientation="h", labels={"n": PROCESSOS, ycol: "Ramo"})
            fig_ramo = aplicar(fig_ramo, tema=tema)
        fig_tempo = linhas_tempo(tempo, tema=tema, rotulo_y=PROCESSOS) if not tempo.empty else figura_vazia("Sem série.", tema=tema)
        return (
            kpis,
            barras_uf(geo, tema=tema) if not geo.empty else figura_vazia("Sem UF.", tema=tema),
            barras_assunto(ass, tema=tema, limite=10) if not ass.empty else figura_vazia("Sem assunto.", tema=tema),
            fig_cls,
            fig_ramo,
            fig_tempo,
        )

    @app.callback(
        Output("inst-cmp-aviso", "children"),
        Output("inst-cmp-vol", "figure"),
        Output("inst-cmp-tempo", "figure"),
        Output("inst-cmp-ass", "figure"),
        Input("inst-cmp", "value"),
        Input("store-filtros", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
    )
    def _comparar(slugs, filtros, tema, pagina):
        if not _pag(pagina):
            raise PreventUpdate
        tema = tema or "light"
        slugs = [s for s in (slugs or []) if s][:4]
        vazio = figura_vazia("Selecione de 2 a 4 instituições.", tema=tema)
        if len(slugs) < 2:
            return html.Div("Escolha pelo menos duas instituições.", className="ji-banner"), vazio, vazio, vazio
        recorte = {**VAZIO, **(filtros or {}), "instituicoes": slugs}
        pan = _CAPA.panorama_institucional(recorte={**VAZIO, **(filtros or {})})
        pan = pan[pan["slug"].isin(slugs)]
        fig_vol = go.Figure()
        for _, r in pan.iterrows():
            fig_vol.add_bar(name=r["banco_curto"], x=["Ocorrências", PROCESSOS_UNICOS, "Consignado"], y=[r["n"], r["cnj_unicos"], r["n_cons"]], marker_color=CORES_POR_SLUG.get(r["slug"], "#64748B"))
        fig_vol.update_layout(barmode="group", legend_title="Instituição")
        fig_vol = aplicar(fig_vol, tema=tema)
        tempo = _CAPA.ajuizamento(recorte=recorte)
        fig_t = linhas_tempo(tempo, tema=tema) if not tempo.empty else vazio
        bruto = _CAPA.assuntos(limite=20, recorte=recorte)
        fig_a = barras_assunto(bruto, tema=tema, limite=12) if not bruto.empty else vazio
        aviso = html.Div(
            f"Comparando {len(slugs)} instituições no recorte. Razões omitidas quando o denominador é zero.",
            className="ji-meta",
        )
        return aviso, fig_vol, fig_t, fig_a

    @app.callback(
        Output("inst-iep-heat", "figure"),
        Output("inst-iep-disp", "figure"),
        Output("inst-iep-tab", "children"),
        Input("store-filtros", "data"),
        Input("store-tema", "data"),
        Input("store-pagina", "data"),
    )
    def _iep(filtros, tema, pagina):
        if not _pag(pagina):
            raise PreventUpdate
        tema = tema or "light"
        df = _CAPA.iep(recorte={**VAZIO, **(filtros or {})}, limite_assunto=16)
        if df.empty or "iep" not in df.columns:
            z = figura_vazia("Sem IEP neste universo.", tema=tema)
            return z, z, html.Div("Sem dados.", className="ji-meta")
        piv = df.pivot_table(index="banco_curto", columns="assunto_folha", values="iep", aggfunc="mean")
        fig_h = go.Figure(
            go.Heatmap(
                z=piv.to_numpy(),
                x=list(piv.columns),
                y=list(piv.index),
                colorscale=ESCALA_DIVERGENTE,
                zmid=1,
                colorbar=dict(title="IEP"),
                hovertemplate="IEP %{z:.2f}<extra>%{y} · %{x}</extra>",
            )
        )
        fig_h = aplicar(fig_h, tema=tema)
        fig_h.update_layout(height=altura_heatmap(len(piv.index), len(piv.columns)))
        disp = df.dropna(subset=["iep"])
        fig_d = px.scatter(
            disp,
            x="n",
            y="iep",
            color="banco_curto",
            hover_name="assunto_folha",
            labels={"n": "Ocorrências", "iep": "IEP", "banco_curto": "Instituição"},
            color_discrete_map={CURTO_POR_SLUG[s]: CORES_POR_SLUG[s] for s in CORES_POR_SLUG},
        )
        fig_d.add_hline(y=1, line_dash="dot")
        fig_d = aplicar(fig_d, tema=tema)
        linhas = []
        for _, r in disp.sort_values("iep", ascending=False).head(40).iterrows():
            linhas.append(
                {
                    "Instituição": r.get("banco_curto"),
                    "Assunto": r.get("assunto_folha"),
                    "Ocorrências": int(r["n"]),
                    "IEP": None if r["iep"] is None else round(float(r["iep"]), 2),
                    "Volume pequeno": "sim" if r.get("volume_pequeno") else "não",
                }
            )
        tab = tabela_analitica(
            linhas,
            [{"name": c, "id": c} for c in (linhas[0].keys() if linhas else [])],
            "tbl-iep",
            pagina=10,
            decimais=["IEP"],
        )
        return fig_h, fig_d, tab
