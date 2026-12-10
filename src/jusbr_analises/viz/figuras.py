from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from pathlib import Path
import json as _json

from jusbr_analises.catalogo import GEOJSON_NOME_UF, UFS_BR
from jusbr_analises.viz.tema import (
    COR_SEM_REGISTRO,
    CORES_BANCO,
    CORES_POR_CURTO,
    CORES_POR_SLUG,
    ESCALA_DIVERGENTE,
    aplicar,
    tokens,
)

_GEOJSON_PATH = (
    Path(__file__).resolve().parents[3] / "app" / "assets" / "geo" / "brasil-uf.geojson"
)
_GEOJSON_CACHE = None


def geojson_ufs() -> dict:
    global _GEOJSON_CACHE
    if _GEOJSON_CACHE is None:
        with _GEOJSON_PATH.open(encoding="utf-8") as fh:
            _GEOJSON_CACHE = _json.load(fh)
    return _GEOJSON_CACHE


def _fmt_int(n) -> str:
    try:
        return f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def figura_vazia(mensagem: str = "Sem dados neste recorte.", tema: str = "light"):
    t = tokens(tema)
    fig = go.Figure()
    fig.add_annotation(text=mensagem, showarrow=False, font=dict(color=t["text2"], size=14))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return aplicar(fig, tema=tema)


def barras_banco(df: pd.DataFrame, titulo: str | None = "Processos por banco", tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem instituições neste recorte.", tema=tema)
    dados = df.copy()
    dados["n"] = dados["n"].fillna(0).astype(int)
    dados = dados.sort_values("n", ascending=True)
    cores = []
    textos = []
    for _, row in dados.iterrows():
        slug = row["slug"] if "slug" in dados.columns else None
        n = int(row["n"])
        if n <= 0:
            cores.append(COR_SEM_REGISTRO)
            textos.append("sem registros")
        else:
            cores.append(CORES_POR_SLUG.get(slug, CORES_POR_CURTO.get(str(row.get("banco_curto")), "#2563EB")))
            textos.append(_fmt_int(n))
    t = tokens(tema)
    fig = go.Figure(
        go.Bar(
            x=dados["n"],
            y=dados["banco_curto"],
            orientation="h",
            marker_color=cores,
            text=textos,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>%{x:,} ocorrências<extra></extra>",
            customdata=dados["slug"] if "slug" in dados.columns else dados["banco_curto"],
        )
    )
    fig.update_traces(textfont=dict(color=t["bar_text"], size=12))
    fig = aplicar(fig, titulo, tema=tema)
    fig.update_layout(showlegend=False, margin=dict(l=88, r=72, t=16, b=40))
    fig.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=list(dados["banco_curto"]),
        tickmode="array",
        tickvals=list(dados["banco_curto"]),
        ticktext=list(dados["banco_curto"]),
        automargin=True,
    )
    return fig


def altura_heatmap(n_linhas: int, n_colunas: int = 12) -> int:
    n = max(int(n_linhas or 0), 1)
    px_linha = 48 if n <= 2 else 40 if n <= 4 else 32 if n <= 8 else 24
    extra = 88 if n_colunas <= 12 else 108
    return int(min(max(168, n * px_linha + extra), 680))


def heatmap_banco_uf(
    matriz: pd.DataFrame,
    titulo: str | None = None,
    tema: str = "light",
    escala: str = "linear",
    destaque: dict | None = None,
    altura: int | None = None,
):
    if matriz is None or matriz.empty:
        return figura_vazia("Sem UF preenchida neste recorte.", tema=tema)
    t = tokens(tema)
    valores = matriz.astype(float)
    z_cor = np.log1p(valores.to_numpy()) if escala == "log" else valores.to_numpy()
    fig = go.Figure(
        go.Heatmap(
            z=z_cor,
            x=list(matriz.columns),
            y=list(matriz.index),
            customdata=valores.to_numpy(),
            colorscale=t["heat"],
            xgap=3,
            ygap=3,
            hovertemplate="Instituição: %{y}<br>UF: %{x}<br>Ocorrências: %{customdata:,.0f}<extra></extra>",
            colorbar=dict(title="Ocorrências" if escala != "log" else "Cor log(1+n)"),
        )
    )
    fig = aplicar(fig, titulo, tema=tema)
    fig.update_layout(
        height=altura if altura else altura_heatmap(len(matriz.index), len(matriz.columns)),
        margin=dict(l=88, r=16, t=24, b=56),
    )
    fig.update_yaxes(tickmode="array", tickvals=list(matriz.index), automargin=True)
    fig.update_xaxes(tickmode="array", tickvals=list(matriz.columns), automargin=True)
    dest = destaque or {}
    xs = dest.get("ufs") or []
    ys = dest.get("instituicoes_curto") or []
    shapes = []
    for uf in xs:
        if uf in matriz.columns:
            for inst in ys or [None]:
                if inst and inst in matriz.index:
                    shapes.append(
                        dict(
                            type="rect",
                            xref="x",
                            yref="y",
                            x0=uf,
                            x1=uf,
                            y0=inst,
                            y1=inst,
                            line=dict(color="#EA580C", width=3),
                            fillcolor="rgba(234,88,12,0.08)",
                        )
                    )
                elif not inst:
                    shapes.append(
                        dict(type="rect", xref="x", yref="paper", x0=uf, x1=uf, y0=0, y1=1, line=dict(color="#EA580C", width=2))
                    )
    fig.update_layout(shapes=shapes)
    return fig


def mapa_brasil_uf(
    df: pd.DataFrame,
    titulo: str | None = None,
    tema: str = "light",
    selecionadas: list[str] | None = None,
    coluna: str = "n",
    legenda: str = "Ocorrências",
    divergente: bool = False,
    altura: int = 520,
):
    t = tokens(tema)
    geo = geojson_ufs()
    base = pd.DataFrame({"uf": list(UFS_BR)})
    cols = ["uf", coluna] if df is not None and not df.empty and coluna in df.columns else ["uf", "n"]
    if df is None or df.empty:
        mapa = base
        mapa[coluna] = np.nan
        mapa["n"] = np.nan
    else:
        usar = df[["uf", coluna]].copy() if coluna in df.columns else df[["uf", "n"]].rename(columns={"n": coluna})
        if "n" in df.columns and coluna != "n":
            usar = usar.merge(df[["uf", "n"]], on="uf", how="left")
        mapa = base.merge(usar, on="uf", how="left")
        if "n" not in mapa.columns:
            mapa["n"] = mapa[coluna]
    total = float(mapa["n"].fillna(0).sum()) if "n" in mapa.columns else 0
    mapa["part"] = np.where(total > 0, mapa["n"].fillna(0) / total, 0)
    mapa["rotulo"] = mapa["uf"].map(GEOJSON_NOME_UF).fillna(mapa["uf"])
    mapa["hover_n"] = mapa["n"].apply(lambda v: _fmt_int(v) if pd.notna(v) else "sem informação")
    mapa["hover_v"] = mapa[coluna].apply(lambda v: "—" if pd.isna(v) else (f"{float(v):.2f}".replace(".", ",") if divergente or abs(float(v)) < 10 else _fmt_int(v)))
    cores = ESCALA_DIVERGENTE if divergente else t["geo"]
    fig = px.choropleth(
        mapa,
        geojson=geo,
        locations="uf",
        featureidkey="properties.sigla",
        color=coluna,
        color_continuous_scale=cores,
        hover_name="rotulo",
        custom_data=["uf", "hover_n", "hover_v"],
    )
    fig.update_traces(
        hovertemplate="%{hovertext}<br>" + legenda + ": %{customdata[2]}<br>Ocorrências: %{customdata[1]}<extra></extra>",
        marker_line_width=0.6,
        marker_line_color=t["grid"],
    )
    if divergente:
        fig.update_coloraxes(cmid=1)
    sel = set(selecionadas or [])
    if sel:
        fig.update_traces(
            marker_line_width=[2.4 if u in sel else 0.6 for u in mapa["uf"]],
            marker_line_color=["#EA580C" if u in sel else t["grid"] for u in mapa["uf"]],
        )
    fig.update_geos(
        fitbounds="locations",
        visible=False,
        bgcolor="rgba(0,0,0,0)",
        projection_type="natural earth",
        lataxis_range=[-35, 6],
        lonaxis_range=[-75, -32],
    )
    fig.update_layout(
        geo=dict(bgcolor="rgba(0,0,0,0)"),
        coloraxis_colorbar=dict(title=legenda, len=0.72, y=0.5),
        height=altura,
        margin=dict(l=8, r=8, t=8, b=8),
    )
    fig.update_coloraxes(colorbar_tickformat="," if not divergente else ".2f")
    return aplicar(fig, titulo, tema=tema)


def linhas_tempo(
    df: pd.DataFrame,
    titulo: str | None = None,
    tema: str = "light",
    ano_min: int | None = None,
    ano_max: int | None = None,
    rotulo_y: str = "Ocorrências",
):
    if df is None or df.empty:
        return figura_vazia("Sem série temporal neste recorte.", tema=tema)
    dados = df.copy()
    dados["ano_ok"] = dados["ano_ok"].astype(int)
    if ano_min is not None:
        dados = dados[dados["ano_ok"] >= int(ano_min)]
    if ano_max is not None:
        dados = dados[dados["ano_ok"] <= int(ano_max)]
    if dados.empty:
        return figura_vazia("Sem ajuizamentos no intervalo selecionado.", tema=tema)
    t = tokens(tema)
    fig = px.line(
        dados,
        x="ano_ok",
        y="n",
        color="banco_curto",
        color_discrete_map=CORES_POR_CURTO,
        color_discrete_sequence=CORES_BANCO,
        labels={"ano_ok": "Ano", "n": rotulo_y, "banco_curto": "Instituição"},
    )
    fig.update_traces(
        line=dict(width=2.6),
        hovertemplate="%{x}: %{y:,}<extra>%{fullData.name}</extra>",
    )
    fig.update_layout(hovermode="x unified")
    fig = aplicar(fig, titulo, tema=tema)
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=56, r=16, t=56, b=72),
        xaxis=dict(dtick=1),
    )
    atual = date.today().year
    if int(dados["ano_ok"].max()) >= atual:
        fig.add_annotation(
            text=f"{atual} ainda em curso — cobertura histórica incompleta",
            xref="paper",
            yref="paper",
            x=1,
            y=-0.12,
            showarrow=False,
            font=dict(size=11, color=t["text2"]),
            xanchor="right",
        )
    return fig


def barras_uf(df: pd.DataFrame, titulo: str | None = "Processos por estado", tema: str = "light"):
    """Barras horizontais de UF. Só entra quem tem UF estadual na capa."""
    if df is None or df.empty:
        return figura_vazia("Sem estado neste recorte.", tema=tema)
    dados = df.copy()
    dados["uf"] = dados["uf"].astype(str).str.strip()
    dados = dados[dados["uf"].ne("") & dados["uf"].str.lower().ne("nan")]
    dados = dados.groupby("uf", as_index=False)["n"].sum()
    dados["n"] = dados["n"].astype(int)
    dados = dados.sort_values("n", ascending=True)
    if dados.empty:
        return figura_vazia("Sem estado neste recorte.", tema=tema)
    t = tokens(tema)
    categorias = list(dados["uf"])
    fig = go.Figure(
        go.Bar(
            x=dados["n"],
            y=categorias,
            orientation="h",
            marker=dict(
                color=dados["n"],
                colorscale=t["geo"],
                cmin=0,
                cmax=max(int(dados["n"].max()), 1),
                showscale=False,
            ),
            text=[_fmt_int(v) for v in dados["n"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="UF %{y}<br>%{x:,} ocorrências com UF identificada<extra></extra>",
        )
    )
    altura = max(420, 24 * len(categorias) + 80)
    fig.update_traces(textfont=dict(color=t["bar_text"], size=11))
    fig = aplicar(fig, titulo, tema=tema)
    fig.update_layout(height=altura, margin=dict(l=52, r=80, t=12, b=40), showlegend=False)
    fig.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=categorias,
        tickmode="array",
        tickvals=categorias,
        ticktext=categorias,
        automargin=True,
    )
    fig.update_xaxes(rangemode="tozero")
    return fig


def barras_assunto(
    df: pd.DataFrame,
    titulo: str | None = None,
    tema: str = "light",
    limite: int = 12,
    total_universo: float | None = None,
):
    if df is None or df.empty or "assunto_folha" not in df.columns:
        return figura_vazia("Sem assunto neste recorte.", tema=tema)
    t = tokens(tema)
    base = (
        df.dropna(subset=["assunto_folha"])
        .groupby("assunto_folha", as_index=False)["n"]
        .sum()
        .sort_values("n", ascending=True)
    )
    if total_universo is None:
        if "total_n" in df.columns and pd.notna(df["total_n"]).any():
            total_universo = float(df["total_n"].iloc[0])
        else:
            total_universo = float(base["n"].sum())
    d = base.tail(int(limite or 12))
    total = float(total_universo or 0)
    d["part"] = d["n"] / total if total else 0
    d["cor"] = np.where(
        d["assunto_folha"].str.lower().str.contains("consignad", na=False),
        t["consignado"],
        t["assunto"],
    )
    fig = go.Figure(
        go.Bar(
            x=d["n"],
            y=d["assunto_folha"],
            orientation="h",
            marker_color=d["cor"],
            text=[f"{_fmt_int(v)}  ({100 * p:.1f}%)".replace(".", ",") for v, p in zip(d["n"], d["part"])],
            textposition="outside",
            cliponaxis=False,
            customdata=np.stack([d["part"] * 100], axis=1),
            hovertemplate="%{y}<br>Ocorrências: %{x:,}<br>Do universo de assuntos do recorte: %{customdata[0]:.1f}%<extra></extra>",
        )
    )
    fig = aplicar(fig, titulo, tema=tema)
    fig.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=list(d["assunto_folha"]),
        tickmode="array",
        tickvals=list(d["assunto_folha"]),
        ticktext=list(d["assunto_folha"]),
        automargin=True,
    )
    altura = max(280, 28 * len(d) + 64)
    fig.update_layout(showlegend=False, height=altura, margin=dict(l=180, r=72, t=8, b=32))
    fig.update_xaxes(title_text="Ocorrências", tickformat=",")
    return fig


def heatmap_pares(df: pd.DataFrame, titulo: str | None = "Mesmo processo em mais de um banco", tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem cruzamento entre instituições.", tema=tema)
    t = tokens(tema)
    mat = df.pivot_table(
        index="banco_a_curto",
        columns="banco_b_curto",
        values="n",
        aggfunc="sum",
        fill_value=0,
    )
    fig = go.Figure(
        go.Heatmap(
            z=mat.values,
            x=list(mat.columns),
            y=list(mat.index),
            colorscale=t["heat"],
            xgap=3,
            ygap=3,
        )
    )
    return aplicar(fig, titulo, tema=tema)
