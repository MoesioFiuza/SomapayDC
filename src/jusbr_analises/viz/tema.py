"""Tokens Plotly para os temas claro (padrão) e escuro. Cores de instituição estáveis."""

from __future__ import annotations

from jusbr_analises.catalogo import CURTO_POR_SLUG, INSTITUICOES

FONTE = "Inter, IBM Plex Sans, Noto Sans, Segoe UI, system-ui, sans-serif"

CORES_POR_SLUG: dict[str, str] = {
    "daycoval": "#EA580C",
    "c6_consignado": "#0891B2",
    "safra": "#059669",
    "pan": "#CA8A04",
    "facta": "#7C3AED",
    "bmg": "#1D4ED8",
    "brb": "#DC2626",
    "banrisul": "#475569",
}

CORES_POR_CURTO: dict[str, str] = {
    CURTO_POR_SLUG[item["slug"]]: CORES_POR_SLUG[item["slug"]]
    for item in INSTITUICOES
    if item["slug"] in CORES_POR_SLUG
}

CORES_BANCO = [CORES_POR_SLUG[i["slug"]] for i in INSTITUICOES if i["slug"] in CORES_POR_SLUG]
COR_SEM_REGISTRO = "#94A3B8"

# Escala perceptualmente crescente; o primeiro degrau NÃO coincide com o fundo.
ESCALA_GEO_CLARO = ["#DBEAFE", "#93C5FD", "#3B82F6", "#1D4ED8"]
ESCALA_GEO_ESCURO = ["#1E3A8A", "#3B82F6", "#22D3EE", "#A5F3FC"]
ESCALA_HEAT_CLARO = ["#F1F5F9", "#DBEAFE", "#93C5FD", "#3B82F6", "#1E3A8A"]
ESCALA_HEAT_ESCURO = ["#1E293B", "#1E3A8A", "#2563EB", "#22D3EE", "#ECFEFF"]
# Divergente centrado (IEP/QL): teal ↔ neutro ↔ azul. Sem vermelho de “risco”.
ESCALA_DIVERGENTE = ["#0F766E", "#5EEAD4", "#F1F5F9", "#93C5FD", "#1D4ED8"]

TEMAS: dict[str, dict] = {
    "light": {
        "template": "plotly_white",
        "paper": "rgba(0,0,0,0)",
        "plot": "rgba(0,0,0,0)",
        "text": "#0F172A",
        "text2": "#64748B",
        "grid": "#E2E8F0",
        "hover_bg": "#FFFFFF",
        "hover_border": "#E2E8F0",
        "geo": ESCALA_GEO_CLARO,
        "heat": ESCALA_HEAT_CLARO,
        "zero": "#F8FAFC",
        "bar_text": "#0F172A",
        "assunto": "#2563EB",
        "consignado": "#0891B2",
    },
    "dark": {
        "template": "plotly_dark",
        "paper": "rgba(0,0,0,0)",
        "plot": "rgba(0,0,0,0)",
        "text": "#E2E8F0",
        "text2": "#94A3B8",
        "grid": "#334155",
        "hover_bg": "#1E293B",
        "hover_border": "#334155",
        "geo": ESCALA_GEO_ESCURO,
        "heat": ESCALA_HEAT_ESCURO,
        "zero": "#0F172A",
        "bar_text": "#F8FAFC",
        "assunto": "#60A5FA",
        "consignado": "#22D3EE",
    },
}

# Compatível com notebooks que ainda importam nomes antigos.
FUNDO = "#F4F6FA"
SUPERFICIE = "#FFFFFF"
BORDA = "#E2E8F0"
TEXTO = "#0F172A"
TEXTO_SEC = "#64748B"
TEXTO_MUDO = "#64748B"
PRIMARIA = "#2563EB"
SECUNDARIA = "#0891B2"
ESCALA_CALOR = [[i / (len(ESCALA_HEAT_CLARO) - 1), c] for i, c in enumerate(ESCALA_HEAT_CLARO)]


def tokens(tema: str) -> dict:
    return TEMAS["dark" if tema == "dark" else "light"]


def layout_plotly(tema: str = "light") -> dict:
    t = tokens(tema)
    eixo = dict(
        gridcolor=t["grid"],
        zeroline=False,
        linecolor=t["grid"],
        tickfont=dict(color=t["text2"], size=12),
        title=dict(font=dict(color=t["text2"], size=12)),
    )
    return dict(
        template=t["template"],
        paper_bgcolor=t["paper"],
        plot_bgcolor=t["plot"],
        font=dict(family=FONTE, color=t["text"], size=13),
        margin=dict(l=56, r=24, t=16, b=48),
        coloraxis_colorbar=dict(outlinewidth=0, bgcolor="rgba(0,0,0,0)", tickfont=dict(color=t["text2"])),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=t["text2"], size=12),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
        ),
        xaxis=eixo,
        yaxis=eixo,
        hoverlabel=dict(
            bgcolor=t["hover_bg"],
            bordercolor=t["hover_border"],
            font=dict(family=FONTE, size=14, color=t["text"]),
        ),
        separators=",.",
        transition_duration=280,
    )


def aplicar(fig, titulo: str | None = None, tema: str = "light"):
    t = tokens(tema)
    fig.update_layout(**layout_plotly(tema))
    eixo = dict(
        gridcolor=t["grid"],
        zeroline=False,
        linecolor=t["grid"],
        tickfont=dict(color=t["text2"], size=12),
        title=dict(font=dict(color=t["text2"], size=12)),
        automargin=True,
    )
    fig.update_xaxes(**eixo)
    fig.update_yaxes(**eixo)
    if titulo:
        fig.update_layout(
            title=dict(text=titulo, x=0.0, xanchor="left", font=dict(size=15, color=t["text"])),
            margin=dict(l=56, r=24, t=52, b=48),
        )
    else:
        fig.update_layout(title=None)
    return fig
