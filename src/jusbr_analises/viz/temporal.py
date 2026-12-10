"""Figuras da página Temporal."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from jusbr_analises.viz.figuras import altura_heatmap, figura_vazia
from jusbr_analises.viz.tema import CORES_POR_CURTO, CORES_POR_SLUG, ESCALA_DIVERGENTE, aplicar, tokens


def serie_temporal_fig(
    df: pd.DataFrame,
    *,
    tema: str,
    metrica: str,
    modo: str,
    rotulo: str,
    destaque: list[str] | None = None,
    incompletos: list | None = None,
    empilhar: bool = False,
):
    if df is None or df.empty:
        return figura_vazia("Sem série neste recorte e janela.", tema=tema)
    dados = df.copy()
    dados["periodo"] = pd.to_datetime(dados["periodo"])
    y = "cnj_unicos" if metrica == "unicos" else "ocorrencias"
    if y not in dados.columns:
        y = "n" if "n" in dados.columns else dados.columns[-1]
    cor = "banco_curto" if "banco_curto" in dados.columns and dados["banco_curto"].nunique() > 1 else None
    if empilhar and metrica == "unicos":
        empilhar = False
    if modo == "barra":
        fig = px.bar(
            dados,
            x="periodo",
            y=y,
            color=cor,
            barmode="stack" if empilhar else "group",
            color_discrete_map=CORES_POR_CURTO,
            labels={"periodo": "Período", y: rotulo, "banco_curto": "Instituição"},
        )
    elif modo == "area" and empilhar and cor:
        fig = px.area(
            dados,
            x="periodo",
            y=y,
            color=cor,
            color_discrete_map=CORES_POR_CURTO,
            labels={"periodo": "Período", y: rotulo, "banco_curto": "Instituição"},
        )
    else:
        fig = px.line(
            dados,
            x="periodo",
            y=y,
            color=cor,
            color_discrete_map=CORES_POR_CURTO,
            labels={"periodo": "Período", y: rotulo, "banco_curto": "Instituição"},
        )
        fig.update_traces(line=dict(width=2.4))
    dest = set(destaque or [])
    if dest and cor:
        for tr in fig.data:
            if tr.name not in dest:
                tr.opacity = 0.35
                if hasattr(tr, "line") and tr.line is not None:
                    tr.line.width = 1.4
            else:
                if hasattr(tr, "line") and tr.line is not None:
                    tr.line.width = 3.2
    fig.update_layout(hovermode="x unified", legend_title="Instituição", margin=dict(t=28, b=48, l=48, r=16), height=360)
    if incompletos:
        t = tokens(tema)
        for p in incompletos:
            fig.add_vrect(
                x0=pd.Timestamp(p),
                x1=pd.Timestamp(p) + pd.offsets.MonthEnd(0),
                fillcolor=t.get("grid", "#94a3b8"),
                opacity=0.12,
                line_width=0,
                annotation_text="parcial",
                annotation_position="top left",
            )
    return aplicar(fig, tema=tema)


def barras_variacao(df: pd.DataFrame, tema: str, rotulo_y: str = "Variação %"):
    if df is None or df.empty:
        return figura_vazia("Sem crescimento comparável.", tema=tema)
    d = df.dropna(subset=["pct"]).sort_values("pct")
    if d.empty:
        return figura_vazia("Denominador zero ou período anterior inexistente.", tema=tema)
    cores = [CORES_POR_SLUG.get(s, "#64748B") for s in d["slug"]]
    fig = go.Figure(
        go.Bar(
            x=d["pct"] * 100,
            y=d.get("banco_curto", d["slug"]),
            orientation="h",
            marker_color=cores,
            hovertemplate="%{y}<br>%{x:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(height=max(220, 28 * len(d) + 72), margin=dict(l=96, r=24, t=12, b=36))
    fig.update_xaxes(title_text=rotulo_y, zeroline=True)
    return aplicar(fig, tema=tema)


def scatter_quadrantes(df: pd.DataFrame, tema: str):
    if df is None or df.empty:
        return figura_vazia("Sem pontos comparáveis.", tema=tema)
    d = df.dropna(subset=["pct", "atual"]).copy()
    if d.empty:
        return figura_vazia("Sem crescimento com denominador válido.", tema=tema)
    d["pct100"] = d["pct"] * 100
    tam = "cons" if "cons" in d.columns else None
    fig = px.scatter(
        d,
        x="atual",
        y="pct100",
        color="banco_curto" if "banco_curto" in d.columns else "slug",
        size=tam,
        hover_name="banco_curto" if "banco_curto" in d.columns else "slug",
        color_discrete_map=CORES_POR_CURTO,
        labels={"atual": "Volume no período", "pct100": "Crescimento %", "banco_curto": "Instituição"},
        custom_data=["quadrante"] if "quadrante" in d.columns else None,
    )
    lim = float(d["limiar_volume"].iloc[0]) if "limiar_volume" in d.columns else float(d["atual"].median())
    fig.add_hline(y=0, line_dash="dot")
    fig.add_vline(x=lim, line_dash="dot")
    fig.update_layout(height=380, margin=dict(t=16, b=48, l=56, r=16))
    fig.update_traces(hovertemplate="%{hovertext}<br>Volume %{x:,.0f}<br>Crescimento %{y:.1f}%<extra></extra>")
    return aplicar(fig, tema=tema)


def heatmap_ano_mes(mat: pd.DataFrame, tema: str, rotulo: str):
    if mat is None or mat.empty:
        return figura_vazia("Série histórica insuficiente para sazonalidade (mínimo de 3 anos civis completos).", tema=tema)
    fig = go.Figure(
        go.Heatmap(
            z=mat.to_numpy(),
            x=[f"{int(c):02d}" for c in mat.columns],
            y=[str(int(i)) for i in mat.index],
            colorscale=tokens(tema)["heat"],
            hovertemplate="Ano %{y} · mês %{x}<br>%{z:,.0f}<extra></extra>",
            colorbar=dict(title=rotulo),
            xgap=2,
            ygap=2,
        )
    )
    fig.update_layout(height=altura_heatmap(len(mat.index), 12), margin=dict(l=56, r=16, t=16, b=40))
    return aplicar(fig, tema=tema)


def heatmap_dim_periodo(df: pd.DataFrame, index: str, tema: str, rotulo: str, valor: str = "ocorrencias"):
    if df is None or df.empty:
        return figura_vazia("Sem matriz neste recorte.", tema=tema)
    d = df.copy()
    d["periodo"] = pd.to_datetime(d["periodo"]).dt.strftime("%Y-%m")
    piv = d.pivot_table(index=index, columns="periodo", values=valor, aggfunc="sum")
    if piv.empty:
        return figura_vazia("Sem matriz neste recorte.", tema=tema)
    fig = go.Figure(
        go.Heatmap(
            z=piv.to_numpy(),
            x=list(piv.columns),
            y=list(piv.index),
            colorscale=tokens(tema)["heat"],
            hovertemplate="%{y}<br>%{x}<br>%{z:,.0f}<extra></extra>",
            colorbar=dict(title=rotulo),
            xgap=2,
            ygap=2,
        )
    )
    fig.update_layout(height=altura_heatmap(len(piv.index), len(piv.columns)), margin=dict(l=168, r=16, t=12, b=48))
    fig.update_yaxes(automargin=True)
    return aplicar(fig, tema=tema)


def acumulado_ytd(atual: pd.DataFrame, anterior: pd.DataFrame, coluna: str, tema: str, rotulo: str):
    if (atual is None or atual.empty) and (anterior is None or anterior.empty):
        return figura_vazia("Sem acumulado comparável.", tema=tema)
    fig = go.Figure()
    if atual is not None and not atual.empty:
        a = atual.copy()
        a["periodo"] = pd.to_datetime(a["periodo"])
        a = a.sort_values("periodo")
        a["acc"] = a[coluna].cumsum()
        fig.add_scatter(x=a["periodo"].dt.dayofyear, y=a["acc"], name="Ano corrente", mode="lines")
    if anterior is not None and not anterior.empty:
        b = anterior.copy()
        b["periodo"] = pd.to_datetime(b["periodo"])
        b = b.sort_values("periodo")
        b["acc"] = b[coluna].cumsum()
        fig.add_scatter(x=b["periodo"].dt.dayofyear, y=b["acc"], name="Ano anterior (mesmo corte)", mode="lines")
    fig.update_layout(hovermode="x unified", height=320, margin=dict(t=16, b=48, l=48, r=16))
    fig.update_xaxes(title_text="Dia do ano")
    fig.update_yaxes(title_text=rotulo)
    return aplicar(fig, tema=tema)


def barras_faixas(df: pd.DataFrame, tema: str):
    if df is None or df.empty:
        return figura_vazia("Sem recência válida.", tema=tema)
    ordem = ["Até 30 dias", "31 a 90", "91 a 180", "181 a 365", "366 a 730", "Mais de 730"]
    fig = go.Figure(
        go.Bar(
            x=df["faixa"],
            y=df["n"],
            marker_color="#2563EB",
            hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>",
        )
    )
    fig.update_xaxes(categoryorder="array", categoryarray=ordem, title_text="Faixa de recência")
    fig.update_yaxes(title_text="Ocorrências")
    fig.update_layout(height=300, margin=dict(t=12, b=64, l=48, r=12))
    return aplicar(fig, tema=tema)


def mapa_variacao(df: pd.DataFrame, tema: str):
    if df is None or df.empty or "uf" not in df.columns:
        return figura_vazia("Sem UF comparável.", tema=tema)
    from jusbr_analises.catalogo import GEOJSON_NOME_UF, UFS_BR
    from jusbr_analises.viz.figuras import geojson_ufs

    t = tokens(tema)
    m = pd.DataFrame({"uf": list(UFS_BR)}).merge(df[["uf", "pct"]], on="uf", how="left")
    m["pct100"] = m["pct"] * 100
    m["rotulo"] = m["uf"].map(GEOJSON_NOME_UF).fillna(m["uf"])
    fig = px.choropleth(
        m,
        geojson=geojson_ufs(),
        locations="uf",
        featureidkey="properties.sigla",
        color="pct100",
        color_continuous_scale=ESCALA_DIVERGENTE,
        hover_name="rotulo",
    )
    fig.update_coloraxes(cmid=0, colorbar_title="Variação %")
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)", lataxis_range=[-35, 6], lonaxis_range=[-75, -32])
    fig.update_layout(geo=dict(bgcolor="rgba(0,0,0,0)"), height=420, margin=dict(l=8, r=8, t=8, b=8))
    fig.update_traces(hovertemplate="%{hovertext}<br>%{z:.1f}%<extra></extra>", marker_line_color=t["grid"], marker_line_width=0.6)
    return aplicar(fig, tema=tema)
