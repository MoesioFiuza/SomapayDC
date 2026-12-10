from __future__ import annotations

import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.viz.figuras import altura_heatmap, figura_vazia
from jusbr_analises.viz.tema import CORES_POR_SLUG, ESCALA_DIVERGENTE, aplicar, tokens


def _fmt(n) -> str:
    try:
        return f"{int(round(float(n))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def barras_multiplicidade(df: pd.DataFrame, tema: str = "light", log: bool = False):
    if df is None or df.empty:
        return figura_vazia("Sem multiplicidade neste universo.", tema=tema)
    dados = df.copy()
    total = float(dados["cnjs"].sum())
    dados["part"] = dados["cnjs"] / total if total else 0
    dados["rotulo"] = dados["n_inst"].map(lambda k: f"{int(k)} instituição" + ("s" if int(k) != 1 else ""))
    fig = go.Figure(
        go.Bar(
            x=dados["rotulo"],
            y=dados["cnjs"],
            marker_color="#2563EB",
            customdata=list(zip(dados["n_inst"], dados["part"])),
            hovertemplate="%{x}<br>Processos únicos: %{y:,}<br>Participação: %{customdata[1]:.1%}<extra></extra>",
        )
    )
    fig.update_yaxes(title="Processos únicos", type="log" if log else "linear")
    return aplicar(fig, tema=tema).update_layout(height=340, showlegend=False, margin=dict(l=48, r=16, t=8, b=48))


def heatmap_pares(pares: pd.DataFrame, volumes: pd.DataFrame, tema: str = "light", modo: str = "intersecao"):
    if volumes is None or volumes.empty:
        return figura_vazia("Sem instituições neste universo.", tema=tema)
    slugs = [s for s, n in zip(volumes["slug"], volumes["cnj_unicos"]) if int(n or 0) > 0]
    if len(slugs) < 2:
        return figura_vazia("São necessárias ao menos duas instituições com registros.", tema=tema)
    curtos = [CURTO_POR_SLUG.get(s, s) for s in slugs]
    n = len(slugs)
    z = np.full((n, n), np.nan)
    custom = np.empty((n, n), dtype=object)
    idx = {s: i for i, s in enumerate(slugs)}
    vol = {s: int(n) for s, n in zip(volumes["slug"], volumes["cnj_unicos"])}
    lookup = {}
    if pares is not None and not pares.empty:
        for r in pares.itertuples():
            lookup[(r.slug_a, r.slug_b)] = r
            lookup[(r.slug_b, r.slug_a)] = r
    campo = {
        "intersecao": "intersecao",
        "jaccard": "jaccard",
        "overlap": "overlap",
        "dir": "dir_ab",
        "uniao": "uniao",
    }.get(modo, "intersecao")
    for i, a in enumerate(slugs):
        for j, b in enumerate(slugs):
            if i == j:
                custom[i, j] = (curtos[i], curtos[j], vol[a], vol[b], vol[a], vol[a], None, None, None, None)
                continue
            row = lookup.get((a, b))
            if row is None:
                custom[i, j] = (curtos[i], curtos[j], vol[a], vol[b], 0, vol[a] + vol[b], 0, 0, 0, 0)
                z[i, j] = 0 if modo == "intersecao" else np.nan
                continue
            if modo == "dir":
                val = row.dir_ab if a == row.slug_a else row.dir_ba
            else:
                val = getattr(row, campo, None)
            z[i, j] = val if val is not None else np.nan
            custom[i, j] = (
                curtos[i],
                curtos[j],
                int(row.n_a if a == row.slug_a else row.n_b),
                int(row.n_b if a == row.slug_a else row.n_a),
                int(row.intersecao),
                int(row.uniao),
                row.dir_ab if a == row.slug_a else row.dir_ba,
                row.dir_ba if a == row.slug_a else row.dir_ab,
                row.jaccard,
                row.overlap,
            )
    t = tokens(tema)
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=curtos,
            y=curtos,
            customdata=custom,
            colorscale=t["heat"],
            hovertemplate=(
                "%{customdata[0]} × %{customdata[1]}<br>"
                "Processos A: %{customdata[2]}<br>Processos B: %{customdata[3]}<br>"
                "Em comum: %{customdata[4]}<br>União: %{customdata[5]}<br>"
                "A→B: %{customdata[6]:.1%}<br>B→A: %{customdata[7]:.1%}<br>"
                "Jaccard: %{customdata[8]:.3f}<br>Sobreposição: %{customdata[9]:.3f}<extra></extra>"
            ),
            xgap=2,
            ygap=2,
        )
    )
    return aplicar(fig, tema=tema).update_layout(
        height=altura_heatmap(n, n),
        margin=dict(l=8, r=8, t=8, b=80),
        xaxis=dict(tickangle=-25, automargin=True),
        yaxis=dict(automargin=True, autorange="reversed"),
    )


def barras_combos(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Nenhum processo em três ou mais instituições neste universo.", tema=tema)
    dados = df.sort_values("cnjs", ascending=True).tail(16)
    fig = go.Figure(
        go.Bar(
            x=dados["cnjs"],
            y=dados["rotulo"],
            orientation="h",
            marker_color="#7C3AED",
            customdata=list(zip(dados["combo"], dados["n_inst"], dados["part"])),
            hovertemplate="%{y}<br>Processos (interseção exclusiva): %{x}<br>Multiplicidade: %{customdata[1]}<extra></extra>",
        )
    )
    return aplicar(fig, tema=tema).update_layout(
        height=min(560, 90 + 28 * len(dados)),
        showlegend=False,
        margin=dict(l=8, r=40, t=8, b=40),
        xaxis_title="Processos únicos (combinação exclusiva)",
    )


def grafo_instituicoes(pares: pd.DataFrame, volumes: pd.DataFrame, tema: str = "light", modo: str = "intersecao", min_n: int = 1, min_sim: float = 0.0, destaque: str | None = None):
    t = tokens(tema)
    if volumes is None or volumes.empty:
        return figura_vazia("Sem instituições.", tema=tema)
    nos = volumes[volumes["cnj_unicos"] > 0].copy()
    if nos.empty:
        return figura_vazia("Nenhuma instituição com coleta neste universo. Banrisul permanece sem coleta conhecida.", tema=tema)
    slugs = list(nos["slug"])
    n = len(slugs)
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pos = {s: (math.cos(a), math.sin(a)) for s, a in zip(slugs, ang)}
    vmax = max(int(nos["cnj_unicos"].max()), 1)
    fig = go.Figure()
    edges = pares.copy() if pares is not None and not pares.empty else pd.DataFrame()
    if not edges.empty:
        if modo == "jaccard":
            edges = edges[edges["jaccard"].fillna(0) >= min_sim]
            peso = "jaccard"
        elif modo == "overlap":
            edges = edges[edges["overlap"].fillna(0) >= min_sim]
            peso = "overlap"
        else:
            edges = edges[edges["intersecao"] >= min_n]
            peso = "intersecao"
        wmax = max(float(edges[peso].max() or 1), 1e-9)
        for r in edges.itertuples():
            if r.slug_a not in pos or r.slug_b not in pos:
                continue
            x0, y0 = pos[r.slug_a]
            x1, y1 = pos[r.slug_b]
            w = 1 + 6 * float(getattr(r, peso) or 0) / wmax
            opaco = 0.85
            if destaque and destaque not in {r.slug_a, r.slug_b}:
                opaco = 0.12
            fig.add_trace(
                go.Scatter(
                    x=[x0, x1],
                    y=[y0, y1],
                    mode="lines",
                    line=dict(width=w, color="#94A3B8"),
                    opacity=opaco,
                    hoverinfo="text",
                    text=(
                        f"{r.banco_a} × {r.banco_b}<br>Em comum: {_fmt(r.intersecao)}"
                        f"<br>Jaccard: {r.jaccard:.3f}<br>Sobreposição: {r.overlap:.3f}"
                        f"<br>A→B: {r.dir_ab:.1%} · B→A: {r.dir_ba:.1%}"
                    ),
                    customdata=[[r.slug_a, r.slug_b]],
                    showlegend=False,
                )
            )
    fig.add_trace(
        go.Scatter(
            x=[pos[s][0] for s in slugs],
            y=[pos[s][1] for s in slugs],
            mode="markers+text",
            marker=dict(
                size=[12 + 28 * math.sqrt(int(n) / vmax) for n in nos["cnj_unicos"]],
                color=[CORES_POR_SLUG.get(s, "#2563EB") for s in slugs],
                line=dict(width=2, color=t["text"]),
            ),
            text=[CURTO_POR_SLUG.get(s, s) for s in slugs],
            textposition="top center",
            customdata=list(zip(slugs, nos["cnj_unicos"])),
            hovertemplate="%{text}<br>Processos únicos: %{customdata[1]}<extra></extra>",
            showlegend=False,
        )
    )
    fig.update_xaxes(visible=False, range=[-1.45, 1.45])
    fig.update_yaxes(visible=False, range=[-1.45, 1.45], scaleanchor="x")
    return aplicar(fig, tema=tema).update_layout(height=520, margin=dict(l=16, r=16, t=16, b=16))


def heatmap_sim(mat: pd.DataFrame, tema: str = "light"):
    if mat is None or mat.empty:
        return figura_vazia("Similaridade exige ao menos duas instituições com o perfil preenchido.", tema=tema)
    curtos = [CURTO_POR_SLUG.get(s, s) for s in mat.index]
    fig = go.Figure(
        go.Heatmap(
            z=mat.to_numpy(),
            x=curtos,
            y=curtos,
            zmin=0,
            zmax=1,
            colorscale=ESCALA_DIVERGENTE,
            hovertemplate="%{y} × %{x}<br>Cosseno: %{z:.3f}<extra></extra>",
            xgap=2,
            ygap=2,
        )
    )
    return aplicar(fig, tema=tema).update_layout(
        height=altura_heatmap(len(curtos), len(curtos)),
        margin=dict(l=8, r=8, t=8, b=80),
        xaxis=dict(tickangle=-25),
    )


def heatmap_residuo(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty or "residuo" not in df.columns:
        return figura_vazia("Sem resíduos neste cruzamento.", tema=tema)
    mat = df.pivot_table(index="dim_a", columns="dim_b", values="residuo", aggfunc="mean")
    fig = go.Figure(
        go.Heatmap(
            z=mat.to_numpy(),
            x=[str(c)[:36] for c in mat.columns],
            y=[str(i)[:48] for i in mat.index],
            zmid=0,
            colorscale=ESCALA_DIVERGENTE,
            hovertemplate="%{y} × %{x}<br>Resíduo de Pearson: %{z:.2f}<extra></extra>",
            xgap=2,
            ygap=2,
        )
    )
    return aplicar(fig, tema=tema).update_layout(
        height=altura_heatmap(len(mat.index), len(mat.columns)),
        margin=dict(l=8, r=8, t=8, b=80),
        xaxis=dict(tickangle=-30, automargin=True),
    )


def sankey_cat(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sankey exige assunto e UF preenchidos. Representa ocorrências, não fluxo financeiro.", tema=tema)
    dados = df.copy()
    dados["assunto"] = dados["assunto"].astype(str).str.slice(0, 40)
    dados["uf"] = dados["uf"].astype(str)
    dados["inst"] = dados["slug"].map(lambda s: CURTO_POR_SLUG.get(s, s))
    nos, idx = [], {}

    def _i(nome):
        if nome not in idx:
            idx[nome] = len(nos)
            nos.append(nome)
        return idx[nome]

    src, tgt, val = [], [], []
    for r in dados.itertuples():
        a, b, c = _i("I:" + r.inst), _i("A:" + r.assunto), _i("U:" + r.uf)
        src += [a, b]
        tgt += [b, c]
        val += [int(r.n), int(r.n)]
    t = tokens(tema)
    fig = go.Figure(
        go.Sankey(
            node=dict(label=nos, pad=12, thickness=14, color=t.get("grid", "#94A3B8")),
            link=dict(source=src, target=tgt, value=val),
        )
    )
    return aplicar(fig, tema=tema).update_layout(height=480, margin=dict(l=8, r=8, t=16, b=16))


def treemap_cruz(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem células.", tema=tema)
    fig = go.Figure(
        go.Treemap(
            labels=df["dim_a"].astype(str) + " · " + df["dim_b"].astype(str),
            parents=[""] * len(df),
            values=df["n"],
            hovertemplate="%{label}<br>Ocorrências: %{value}<extra></extra>",
        )
    )
    return aplicar(fig, tema=tema).update_layout(height=420, margin=dict(l=8, r=8, t=8, b=8))
