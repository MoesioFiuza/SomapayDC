from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.viz.figuras import figura_vazia, altura_heatmap
from jusbr_analises.viz.tema import CORES_POR_SLUG, aplicar, tokens

# Completude alta = verde; baixa = amarelo/laranja. Cinza = não aplicável. Sem vermelho de risco.
ESCALA_COMPL = ["#F59E0B", "#FBBF24", "#A7F3D0", "#059669"]


def barras_completude(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem campos avaliados.", tema=tema)
    dados = df.sort_values("completude", ascending=True)
    cores = []
    for p in dados["completude"]:
        if p is None or pd.isna(p):
            cores.append("#94A3B8")
        elif p >= 0.98:
            cores.append("#059669")
        elif p >= 0.90:
            cores.append("#34D399")
        elif p >= 0.70:
            cores.append("#FBBF24")
        else:
            cores.append("#F59E0B")
    fig = go.Figure(
        go.Bar(
            x=dados["completude"] * 100,
            y=dados["campo"],
            orientation="h",
            marker_color=cores,
            customdata=list(zip(dados["preenchido"], dados["aplicavel"], dados["ausente"])),
            hovertemplate="%{y}<br>Completude: %{x:.1f}%<br>Preenchido: %{customdata[0]}<br>Aplicável: %{customdata[1]}<br>Ausente: %{customdata[2]}<extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, 100], title="% aplicável preenchido")
    return aplicar(fig, tema=tema).update_layout(height=min(520, 80 + 28 * len(dados)), margin=dict(l=16, r=24, t=8, b=40), showlegend=False)


def heatmap_inst_campo(df: pd.DataFrame, tema: str = "light", modo: str = "pct"):
    if df is None or df.empty:
        return figura_vazia("Sem instituições neste recorte.", tema=tema)
    if modo == "ausente":
        mat = df.pivot(index="banco_curto", columns="campo", values="ausente")
        zmax = float(mat.to_numpy().max() or 1)
        escala = ["#FEF3C7", "#F59E0B", "#C2410C"]
        hover = "%{y} · %{x}<br>Ausentes: %{z}<extra></extra>"
        z = mat.to_numpy()
    elif modo == "invalido":
        mat = df.pivot(index="banco_curto", columns="campo", values="invalido")
        zmax = float(mat.to_numpy().max() or 1)
        escala = ["#F1F5F9", "#DC2626"]
        hover = "%{y} · %{x}<br>Inválidos: %{z}<extra></extra>"
        z = mat.to_numpy()
    else:
        mat = df.pivot(index="banco_curto", columns="campo", values="completude")
        zmax = 100
        escala = ESCALA_COMPL
        hover = "%{y} · %{x}<br>Completude: %{z:.1f}%<br>Ausentes: %{customdata}<extra></extra>"
        z = mat.to_numpy() * 100
    n = df.pivot(index="banco_curto", columns="campo", values="ausente")
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=list(mat.columns),
            y=list(mat.index),
            customdata=n.reindex(index=mat.index, columns=mat.columns).to_numpy(),
            colorscale=escala,
            zmin=0,
            zmax=zmax,
            hovertemplate=hover,
            xgap=2,
            ygap=2,
        )
    )
    return aplicar(fig, tema=tema).update_layout(
        height=altura_heatmap(len(mat.index), len(mat.columns)),
        margin=dict(l=8, r=8, t=8, b=80),
        xaxis=dict(tickangle=-25, automargin=True),
    )


def scatter_volume_ausencia(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem pontos.", tema=tema)
    cores = [CORES_POR_SLUG.get(s, "#2563EB") for s in df["slug"]]
    fig = go.Figure(
        go.Scatter(
            x=df["n"],
            y=df["pct_ausencia"] * 100,
            mode="markers+text",
            marker=dict(color=cores, size=12),
            text=df.get("banco_curto", df["slug"]),
            textposition="top center",
            hovertemplate="%{text}<br>Registros: %{x}<br>Ausência: %{y:.1f}%<extra></extra>",
        )
    )
    fig.update_xaxes(title="Registros avaliados", type="log")
    fig.update_yaxes(title="% de ausência", rangemode="tozero")
    return aplicar(fig, tema=tema).update_layout(height=360, margin=dict(l=48, r=16, t=16, b=48))


def barras_regras(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Nenhuma regra com registros afetados.", tema=tema)
    dados = df.sort_values("afetados", ascending=True).tail(16)
    t = tokens(tema)
    mapa = {
        "inconsistencia": "#DC2626",
        "incompleta": "#F59E0B",
        "investigacao": "#FB923C",
        "nao_aplicavel": "#94A3B8",
        "pendente": "#64748B",
    }
    cores = [mapa.get(c, t.get("text2", "#64748B")) for c in dados["classificacao"]]
    fig = go.Figure(
        go.Bar(
            x=dados["afetados"],
            y=dados["nome"],
            orientation="h",
            marker_color=cores,
            hovertemplate="%{y}<br>Afetados: %{x}<extra></extra>",
        )
    )
    return aplicar(fig, tema=tema).update_layout(height=min(560, 90 + 26 * len(dados)), showlegend=False, margin=dict(l=8, r=40, t=8, b=40))


def empilhado_na(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem campos.", tema=tema)
    fig = go.Figure()
    fig.add_bar(x=df["campo"], y=df["preenchido"], name="Preenchido", marker_color="#059669")
    fig.add_bar(x=df["campo"], y=df["ausente"], name="Ausente", marker_color="#F59E0B")
    fig.add_bar(x=df["campo"], y=df["nao_aplicavel"], name="Não aplicável", marker_color="#94A3B8")
    fig.update_layout(barmode="stack", legend=dict(orientation="h", y=-0.25), height=360)
    fig.update_xaxes(tickangle=-20)
    return aplicar(fig, tema=tema)


def barras_idade(df: pd.DataFrame, tema: str = "light"):
    if df is None or df.empty:
        return figura_vazia("Sem distribuição de coleta.", tema=tema)
    ordem = ["0_7", "8_30", "31_90", "91_180", "181mais", "sem_coleta"]
    rotulo = {
        "0_7": "Até 7 dias",
        "8_30": "8 a 30 dias",
        "31_90": "31 a 90 dias",
        "91_180": "91 a 180 dias",
        "181mais": "Mais de 180 dias",
        "sem_coleta": "Sem data de coleta",
    }
    dados = df.copy()
    dados["ordem"] = dados["faixa"].map({k: i for i, k in enumerate(ordem)})
    dados = dados.sort_values("ordem")
    cores = ["#059669" if f != "sem_coleta" else "#94A3B8" for f in dados["faixa"]]
    fig = go.Figure(
        go.Bar(
            x=[rotulo.get(f, f) for f in dados["faixa"]],
            y=dados["n"],
            marker_color=cores,
            hovertemplate="%{x}<br>Registros: %{y}<extra></extra>",
        )
    )
    fig.update_yaxes(title="Registros")
    return aplicar(fig, tema=tema).update_layout(height=320, showlegend=False, margin=dict(l=48, r=16, t=8, b=48))
