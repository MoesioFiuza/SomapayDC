"""Métricas de sobreposição, lift e similaridade. Sem risco jurídico nem polo."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from jusbr_analises.catalogo import CURTO_POR_SLUG
from jusbr_analises.invariantes import erros_reconcilicao, ocorrencias_adicionais, proporcao
from jusbr_analises.indices import VOLUME_PEQUENO
from jusbr_analises.processos import similaridade_cosseno
from jusbr_analises.queries import recorte_referencia

DIM_PERMITIDAS = (
    "slug",
    "uf",
    "assunto",
    "classe",
    "tribunal",
    "orgao",
    "ramo",
    "ano",
    "mes",
)
METRICAS_PERMITIDAS = ("n", "unicos", "part_linha", "part_coluna", "part_total", "lift", "residuo")
VIZ_PERMITIDAS = ("heatmap", "barras", "empilhado", "pct100", "tabela", "treemap", "sankey")
VOLUME_MIN_PADRAO = 30


def universo(recorte: dict | None, modo: str) -> dict:
    rec = dict(recorte or {})
    rec.pop("geracao", None)
    if modo == "referencia":
        return recorte_referencia(rec, sem=("instituicoes",))
    return rec


def enriquecer_pares(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(
            columns=[
                "slug_a",
                "slug_b",
                "banco_a",
                "banco_b",
                "n_a",
                "n_b",
                "intersecao",
                "uniao",
                "jaccard",
                "overlap",
                "dir_ab",
                "dir_ba",
            ]
        )
    out = df.copy()
    out["n_a"] = out["n_a"].astype(int)
    out["n_b"] = out["n_b"].astype(int)
    out["intersecao"] = out["intersecao"].astype(int)
    out["uniao"] = out["n_a"] + out["n_b"] - out["intersecao"]
    out["jaccard"] = [
        (i / u if u else None) for i, u in zip(out["intersecao"], out["uniao"])
    ]
    out["overlap"] = [
        (i / min(a, b) if min(a, b) else None)
        for i, a, b in zip(out["intersecao"], out["n_a"], out["n_b"])
    ]
    out["dir_ab"] = [(i / a if a else None) for i, a in zip(out["intersecao"], out["n_a"])]
    out["dir_ba"] = [(i / b if b else None) for i, b in zip(out["intersecao"], out["n_b"])]
    out["banco_a"] = out["slug_a"].map(lambda s: CURTO_POR_SLUG.get(s, s))
    out["banco_b"] = out["slug_b"].map(lambda s: CURTO_POR_SLUG.get(s, s))
    return out


def kpis(tot: dict) -> dict:
    oc = int(tot.get("ocorrencias") or 0)
    un = int(tot.get("cnj_unicos") or 0)
    ex = int(tot.get("exclusivos") or 0)
    sh = int(tot.get("compartilhados") or 0)
    return {
        "ocorrencias": oc,
        "cnj_unicos": un,
        "exclusivos": ex,
        "compartilhados": sh,
        "taxa": proporcao(sh, un),
        "media_inst": (oc / un) if un else None,
        "adicionais": ocorrencias_adicionais(oc, un),
        "max_inst": int(tot.get("max_inst") or 0),
        "n_instituicoes": int(tot.get("n_instituicoes") or 0),
        "erros": erros_reconcilicao(
            ocorrencias=oc,
            cnj_unicos=un,
            compartilhados=sh,
            exclusivos=ex,
        ),
    }


def lift_residuos(df: pd.DataFrame, n_col: str = "n") -> pd.DataFrame:
    """Lift e resíduo de Pearson sobre tabela de contingência agregada. Descritivo."""
    if df is None or df.empty:
        return df
    out = df.copy()
    out[n_col] = out[n_col].fillna(0).astype(float)
    total = float(out[n_col].sum())
    if "n_b" in out.columns and "n_a" in out.columns:
        row = out["n_b"].astype(float)
        col = out["n_a"].astype(float)
        tot = out["n_total"].astype(float) if "n_total" in out.columns else total
    elif "dim_a" in out.columns and "dim_b" in out.columns:
        row = out.groupby("dim_a")[n_col].transform("sum")
        col = out.groupby("dim_b")[n_col].transform("sum")
        tot = total
        out["n_b"] = row
        out["n_a"] = col
        out["n_total"] = tot
    else:
        row = out.groupby(out.columns[0])[n_col].transform("sum")
        col = out.groupby(out.columns[1])[n_col].transform("sum")
        tot = total
        out["n_b"] = row
        out["n_a"] = col
        out["n_total"] = tot
    esper = np.where((row > 0) & (col > 0) & (tot > 0), row * col / tot, np.nan)
    out["esperado"] = esper
    out["lift"] = np.where(esper > 0, out[n_col] / esper, np.nan)
    out["residuo"] = np.where(esper > 0, (out[n_col] - esper) / np.sqrt(esper), np.nan)
    out["volume_pequeno"] = (out[n_col] < VOLUME_PEQUENO) | (col < VOLUME_PEQUENO)
    return out


def jensen_shannon(pares_cosseno_shares: pd.DataFrame) -> pd.DataFrame:
    """JS entre vetores de participação. Complemento do cosseno, não distância de CNJs."""
    if pares_cosseno_shares is None or pares_cosseno_shares.empty:
        return pd.DataFrame(columns=["a", "b", "js", "n_a", "n_b"])
    df = pares_cosseno_shares.copy()
    df["n"] = df["n"].fillna(0).astype(int)
    tot = df.groupby("slug")["n"].transform("sum")
    df = df[tot > 0]
    if df.empty:
        return pd.DataFrame(columns=["a", "b", "js", "n_a", "n_b"])
    df["part"] = df["n"] / tot
    mat = df.pivot_table(index="slug", columns="rotulo", values="part", aggfunc="sum", fill_value=0.0)
    vols = df.groupby("slug")["n"].sum()
    slugs = list(mat.index)
    linhas = []
    eps = 1e-12

    def _kl(p, q):
        m = (p > 0)
        return float(np.sum(p[m] * np.log((p[m] + eps) / (q[m] + eps))))

    for i, a in enumerate(slugs):
        pa = mat.loc[a].to_numpy(dtype=float)
        for b in slugs[i + 1 :]:
            pb = mat.loc[b].to_numpy(dtype=float)
            m = 0.5 * (pa + pb)
            js = 0.5 * _kl(pa, m) + 0.5 * _kl(pb, m)
            linhas.append(
                {
                    "a": a,
                    "b": b,
                    "js": math.sqrt(max(js, 0.0)),
                    "n_a": int(vols.get(a, 0)),
                    "n_b": int(vols.get(b, 0)),
                }
            )
    return pd.DataFrame(linhas).sort_values("js") if linhas else pd.DataFrame(columns=["a", "b", "js"])


def agrupamento_hierarquico(pares: pd.DataFrame, slugs: list[str], limiar: float = 0.55) -> list[list[str]]:
    """Grupos exploratórios por cosseno ≥ limiar. Sem nome de grupo econômico."""
    if not slugs:
        return []
    parent = {s: s for s in slugs}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    if pares is not None and not pares.empty:
        for _, row in pares.iterrows():
            if float(row.get("cosseno") or 0) < limiar:
                continue
            a, b = find(row["a"]), find(row["b"])
            if a != b:
                parent[b] = a
    grupos: dict[str, list[str]] = {}
    for s in slugs:
        grupos.setdefault(find(s), []).append(s)
    return [sorted(v) for v in grupos.values()]


def combo_rotulo(combo: str) -> str:
    partes = [CURTO_POR_SLUG.get(s, s) for s in str(combo or "").split("|") if s]
    return " ∩ ".join(partes)
