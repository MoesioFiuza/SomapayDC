"""Regras do módulo Processos: diversidade, similaridade, exportação. Sem risco jurídico."""

from __future__ import annotations

import math
from datetime import date, datetime
from io import StringIO

import pandas as pd

VOLUME_PEQUENO = 30
EXPORT_LIMITE = 5000


def diversidade(ranking: pd.DataFrame, coluna: str = "n") -> dict:
    """HHI, entropia de Shannon e número efetivo sobre a distribuição completa."""
    if ranking is None or ranking.empty:
        return {
            "hhi": None,
            "entropia": None,
            "n_efetivo": None,
            "top3": None,
            "top5": None,
            "n_cats": 0,
            "total": 0,
        }
    n = ranking[coluna].fillna(0).astype(float)
    n = n[n > 0]
    total = float(n.sum())
    if total <= 0:
        return {
            "hhi": None,
            "entropia": None,
            "n_efetivo": None,
            "top3": None,
            "top5": None,
            "n_cats": 0,
            "total": 0,
        }
    p = n / total
    hhi = float((p ** 2).sum() * 10_000)
    ent = float(-(p * p.map(lambda x: math.log(x))).sum())
    ordn = n.sort_values(ascending=False)
    return {
        "hhi": hhi,
        "entropia": ent,
        "n_efetivo": math.exp(ent),
        "top3": float(ordn.head(3).sum() / total),
        "top5": float(ordn.head(5).sum() / total),
        "n_cats": int(len(n)),
        "total": int(total),
    }


def similaridade_cosseno(shares: pd.DataFrame) -> pd.DataFrame:
    """Cosseno entre vetores de participação institucional. Não é compartilhamento de CNJ."""
    if shares is None or shares.empty:
        return pd.DataFrame(columns=["a", "b", "cosseno", "n_a", "n_b"])
    df = shares.copy()
    df["n"] = df["n"].fillna(0).astype(int)
    tot = df.groupby("slug")["n"].transform("sum")
    df = df[tot > 0]
    if df.empty:
        return pd.DataFrame(columns=["a", "b", "cosseno", "n_a", "n_b"])
    df["part"] = df["n"] / tot
    mat = df.pivot_table(index="slug", columns="rotulo", values="part", aggfunc="sum", fill_value=0.0)
    mat = mat.loc[mat.sum(axis=1) > 0]
    slugs = list(mat.index)
    vols = df.groupby("slug")["n"].sum()
    linhas = []
    for i, a in enumerate(slugs):
        va = mat.loc[a].to_numpy(dtype=float)
        na = float((va ** 2).sum()) ** 0.5
        if na <= 0:
            continue
        for b in slugs[i + 1 :]:
            vb = mat.loc[b].to_numpy(dtype=float)
            nb = float((vb ** 2).sum()) ** 0.5
            if nb <= 0:
                continue
            cos = float((va * vb).sum() / (na * nb))
            linhas.append({"a": a, "b": b, "cosseno": cos, "n_a": int(vols.get(a, 0)), "n_b": int(vols.get(b, 0))})
    out = pd.DataFrame(linhas)
    if out.empty:
        return out
    return out.sort_values("cosseno", ascending=False)


def matriz_similaridade(pares: pd.DataFrame, slugs: list[str]) -> pd.DataFrame:
    if not slugs:
        return pd.DataFrame()
    mat = pd.DataFrame(1.0, index=slugs, columns=slugs)
    if pares is None or pares.empty:
        return mat
    for _, row in pares.iterrows():
        mat.loc[row["a"], row["b"]] = float(row["cosseno"])
        mat.loc[row["b"], row["a"]] = float(row["cosseno"])
    return mat


def contribuir_par(shares: pd.DataFrame, slug_a: str, slug_b: str, limite: int = 8) -> pd.DataFrame:
    df = shares.copy()
    df["n"] = df["n"].fillna(0).astype(int)
    a = df[df["slug"] == slug_a]
    b = df[df["slug"] == slug_b]
    ta, tb = int(a["n"].sum()), int(b["n"].sum())
    if ta <= 0 or tb <= 0:
        return pd.DataFrame()
    a = a.assign(part=a["n"] / ta)
    b = b.assign(part=b["n"] / tb)
    m = a.merge(b, on="rotulo", how="outer", suffixes=("_a", "_b")).fillna(0)
    m["produto"] = m["part_a"] * m["part_b"]
    m["diff"] = m["part_a"] - m["part_b"]
    return m.sort_values("produto", ascending=False).head(limite)


def sanitizar_csv(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    if isinstance(valor, (datetime, date, pd.Timestamp)):
        try:
            return pd.Timestamp(valor).strftime("%Y-%m-%d")
        except Exception:
            return str(valor)
    texto = str(valor)
    if texto[:1] in {"=", "+", "-", "@"}:
        return "'" + texto
    return texto.replace("\n", " ").replace("\r", " ")


def csv_recorte(df: pd.DataFrame, meta: dict) -> str:
    buf = StringIO()
    buf.write("# Juris Intelligence — exportação controlada do Explorador\n")
    for k, v in meta.items():
        buf.write(f"# {k}: {sanitizar_csv(v)}\n")
    buf.write("# Aviso: não inclui dados pessoais de partes. Limite de linhas aplicado.\n")
    if df is None or df.empty:
        buf.write("# sem registros\n")
        return buf.getvalue()
    cols = [c for c in df.columns if c not in {"partes", "nome"}]
    buf.write(";".join(cols) + "\n")
    for _, row in df.iterrows():
        buf.write(";".join(sanitizar_csv(row[c]) for c in cols) + "\n")
    return buf.getvalue()


def cobertura_media(row: dict) -> float | None:
    campos = ["com_classe", "com_assunto", "com_tribunal", "com_orgao", "com_ramo", "com_ajuiz", "com_mov"]
    total = int(row.get("ocorrencias") or 0)
    if total <= 0:
        return None
    presentes = [int(row.get(c) or 0) / total for c in campos]
    return sum(presentes) / len(presentes)
