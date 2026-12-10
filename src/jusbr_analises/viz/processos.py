from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.viz.figuras import aplicar, figura_vazia, altura_heatmap
from jusbr_analises.viz.tema import CORES_POR_SLUG, ESCALA_DIVERGENTE, tokens


def _fmt(n) -> str:
    try:
        return f"{int(round(float(n))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def barras_ranking(df: pd.DataFrame, tema: str = "light", percentual: bool = False, rotulo: str = "Ocorrências"):
    if df is None or df.empty:
        return figura_vazia("Sem categorias neste recorte.", tema=tema)
    dados = df.copy().head(25)
    dados["rotulo"] = dados["rotulo"].astype(str).str.slice(0, 72)
    total = float(dados["total_n"].iloc[0]) if "total_n" in dados.columns else float(dados["n"].sum())
    dados["part"] = dados["n"] / total if total else 0
    x = dados["part"] * 100 if percentual else dados["n"]
    textos = [f"{p * 100:.1f}%".replace(".", ",") if percentual else _fmt(n) for n, p in zip(dados["n"], dados["part"])]
    t = tokens(tema)
    fig = go.Figure(
        go.Bar(
            x=x[::-1],
            y=dados["rotulo"][::-1],
            orientation="h",
            marker_color="#2563EB",
            text=textos[::-1],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>" + rotulo + ": %{customdata[0]:,}<br>Participação no recorte: %{customdata[1]:.1%}<extra></extra>",
            customdata=list(zip(dados["n"][::-1], dados["part"][::-1])),
        )
    )
    fig.update_yaxes(automargin=True)
    fig.update_xaxes(title=("% do recorte" if percentual else rotulo), automargin=True)
    alt = min(max(220, 22 * len(dados) + 80), 620)
    return aplicar(fig, tema=tema).update_layout(height=alt, margin=dict(l=16, r=72, t=8, b=40), showlegend=False)


def heatmap_cruzado(df: pd.DataFrame, tema: str = "light", valor: str = "n", dica: str = "Volume"):
    if df is None or df.empty:
        return figura_vazia("Sem cruzamento neste recorte.", tema=tema)
    mat = df.pivot_table(index="dim_a", columns="dim_b", values=valor, aggfunc="sum")
    if mat.empty:
        return figura_vazia("Sem cruzamento neste recorte.", tema=tema)
    idx = [str(i)[:48] for i in mat.index]
    cols = [str(c)[:36] for c in mat.columns]
    t = tokens(tema)
    fig = go.Figure(
        go.Heatmap(
            z=mat.to_numpy(),
            x=cols,
            y=idx,
            colorscale=t["heat"],
            hovertemplate="%{y} × %{x}<br>" + dica + ": %{z}<extra></extra>",
            xgap=2,
            ygap=2,
        )
    )
    return aplicar(fig, tema=tema).update_layout(
        height=altura_heatmap(len(idx), len(cols)),
        margin=dict(l=8, r=8, t=8, b=80),
        xaxis=dict(tickangle=-35, automargin=True),
        yaxis=dict(automargin=True),
    )


def heatmap_iep(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty or "iep" not in df.columns:
        return figura_vazia("Sem IEP neste recorte.", tema=tema)
    dados = df.copy()
    dados["iep"] = pd.to_numeric(dados["iep"], errors="coerce")
    dados["banco_curto"] = dados.get("banco_curto", dados["slug"].map(lambda s: CURTO_POR_SLUG.get(s, s)))
    mat = dados.pivot_table(index="banco_curto", columns="assunto_folha", values="iep", aggfunc="mean")
    nmat = dados.pivot_table(index="banco_curto", columns="assunto_folha", values="n", aggfunc="sum")
    if mat.empty:
        return figura_vazia("Sem IEP neste recorte.", tema=tema)
    z = mat.to_numpy()
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=[str(c)[:36] for c in mat.columns],
            y=list(mat.index),
            customdata=nmat.reindex(index=mat.index, columns=mat.columns).to_numpy(),
            colorscale=ESCALA_DIVERGENTE,
            zmid=1,
            zmin=0,
            hovertemplate="%{y}<br>%{x}<br>IEP bruto: %{z:.2f}<br>Ocorrências: %{customdata}<extra></extra>",
            xgap=2,
            ygap=2,
        )
    )
    return aplicar(fig, tema=tema).update_layout(
        height=altura_heatmap(len(mat.index), len(mat.columns)),
        margin=dict(l=8, r=8, t=8, b=80),
        xaxis=dict(tickangle=-35, automargin=True),
    )


def scatter_iep(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem IEP neste recorte.", tema=tema)
    dados = df.copy()
    dados["iep"] = pd.to_numeric(dados["iep"], errors="coerce")
    dados = dados.dropna(subset=["iep"])
    if dados.empty:
        return figura_vazia("Sem IEP neste recorte.", tema=tema)
    cores = [CORES_POR_SLUG.get(s, "#2563EB") for s in dados["slug"]]
    fig = go.Figure(
        go.Scatter(
            x=dados["n"],
            y=dados["iep"],
            mode="markers",
            marker=dict(color=cores, size=10, opacity=0.75),
            text=dados.get("assunto_folha", dados.get("rotulo")),
            customdata=list(zip(dados.get("banco_curto", dados["slug"]), dados["n"])),
            hovertemplate="%{customdata[0]}<br>%{text}<br>Volume: %{x}<br>IEP: %{y:.2f}<extra></extra>",
        )
    )
    fig.add_hline(y=1, line_dash="dot")
    fig.update_xaxes(title="Ocorrências (N i,a)", type="log")
    fig.update_yaxes(title="IEP bruto", rangemode="tozero")
    return aplicar(fig, tema=tema).update_layout(height=360, margin=dict(l=48, r=16, t=8, b=48))


def empilhado_inst(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Selecione instituições ou use o panorama agregado.", tema=tema)
    dados = df.copy()
    dados["banco_curto"] = dados["slug"].map(lambda s: CURTO_POR_SLUG.get(s, s))
    tot = dados.groupby("slug")["n"].transform("sum")
    dados["part"] = dados["n"] / tot
    fig = go.Figure()
    for rotulo, g in dados.groupby("rotulo"):
        fig.add_bar(
            x=g["banco_curto"],
            y=g["part"] * 100,
            name=str(rotulo)[:40],
            hovertemplate="%{x}<br>%{fullData.name}<br>%{y:.1f}%<extra></extra>",
        )
    fig.update_layout(barmode="stack", legend=dict(orientation="h", y=-0.25), height=380, yaxis_title="% das ocorrências da instituição")
    return aplicar(fig, tema=tema)


def heatmap_sim(mat: pd.DataFrame, tema: str = "light"):
    if mat is None or mat.empty:
        return figura_vazia("É preciso ao menos duas instituições com assuntos.", tema=tema)
    rotulos = [CURTO_POR_SLUG.get(s, s) for s in mat.index]
    fig = go.Figure(
        go.Heatmap(
            z=mat.to_numpy(),
            x=rotulos,
            y=rotulos,
            colorscale="Blues",
            zmin=0,
            zmax=1,
            hovertemplate="%{y} × %{x}<br>Cosseno: %{z:.3f}<extra></extra>",
            xgap=2,
            ygap=2,
        )
    )
    return aplicar(fig, tema=tema).update_layout(height=min(520, 80 + 36 * len(rotulos)), margin=dict(l=8, r=8, t=8, b=8))


def linhas_serie(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem série no recorte.", tema=tema)
    fig = go.Figure()
    for rotulo, g in df.groupby("rotulo"):
        g = g.sort_values("periodo")
        fig.add_scatter(x=g["periodo"], y=g["n"], mode="lines", name=str(rotulo)[:42])
    fig.update_layout(legend=dict(orientation="h", y=-0.2), height=340, margin=dict(l=40, r=12, t=8, b=80))
    return aplicar(fig, tema=tema)


def sunburst_cadeia(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty or "assunto_cadeia" not in df.columns:
        return figura_vazia("Sem cadeia TPU suficiente para hierarquia.", tema=tema)
    ids, labels, parents, values = [], [], [], []
    visto = set()
    for _, row in df.iterrows():
        cadeia = [p.strip() for p in str(row.get("assunto_cadeia") or "").split("|") if p.strip()]
        if len(cadeia) < 2:
            continue
        caminho = list(reversed(cadeia))
        acc = ""
        for i, parte in enumerate(caminho):
            pid = acc
            acc = (acc + ">" + parte) if acc else parte
            if acc in visto:
                continue
            visto.add(acc)
            ids.append(acc)
            labels.append(parte[:48])
            parents.append(pid)
            values.append(int(row["n"]) if i == len(caminho) - 1 else 0)
        if caminho:
            values[ids.index(acc)] = int(row["n"])
    if len(ids) < 4:
        return figura_vazia("Hierarquia TPU insuficiente neste recorte (não inventada).", tema=tema)
    fig = go.Figure(go.Sunburst(ids=ids, labels=labels, parents=parents, values=values, branchvalues="remainder"))
    return aplicar(fig, tema=tema).update_layout(height=420, margin=dict(l=8, r=8, t=8, b=8))
