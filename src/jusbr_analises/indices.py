"""IEP, QL e HHI. Índices de concentração de registros — não de mercado nem de risco."""

from __future__ import annotations

import pandas as pd

VOLUME_PEQUENO = 30


def hhi(ranking: pd.DataFrame, coluna: str = "n") -> dict:
    """Soma dos quadrados das participações percentuais (0–10.000) sobre vínculos."""
    if ranking is None or ranking.empty:
        return {"hhi": None, "total": 0, "n_com_registros": 0, "aviso": "Sem ocorrências no recorte."}
    dados = ranking.copy()
    dados[coluna] = dados[coluna].fillna(0).astype(int)
    total = int(dados[coluna].sum())
    com = int((dados[coluna] > 0).sum())
    if total <= 0:
        return {"hhi": None, "total": 0, "n_com_registros": 0, "aviso": "Denominador zero."}
    part = dados[coluna] / total
    valor = float((part ** 2).sum() * 10_000)
    return {"hhi": valor, "total": total, "n_com_registros": com, "aviso": None}


def iep_tabela(inst_assunto: pd.DataFrame, n_inst: str = "n") -> pd.DataFrame:
    """IEP = (N_ba / N_b) / (N_a / N). Universo nas linhas recebidas."""
    if inst_assunto is None or inst_assunto.empty:
        return pd.DataFrame(columns=["slug", "assunto_folha", "n", "n_b", "n_a", "n_total", "iep", "volume_pequeno"])
    df = inst_assunto.copy()
    df[n_inst] = df[n_inst].fillna(0).astype(int)
    n_total = int(df[n_inst].sum())
    n_b = df.groupby("slug")[n_inst].transform("sum")
    n_a = df.groupby("assunto_folha")[n_inst].transform("sum")
    df["n_b"] = n_b
    df["n_a"] = n_a
    df["n_total"] = n_total
    df["iep"] = None
    ok = (n_b > 0) & (n_a > 0) & (n_total > 0)
    df.loc[ok, "iep"] = (df.loc[ok, n_inst] / df.loc[ok, "n_b"]) / (df.loc[ok, "n_a"] / n_total)
    df["volume_pequeno"] = (df[n_inst] < VOLUME_PEQUENO) | (df["n_a"] < VOLUME_PEQUENO)
    return df


def ql_tabela(banco_uf: pd.DataFrame, n_col: str = "n") -> pd.DataFrame:
    """QL = (N_bu / N_b_geo) / (N_u / N_geo). Só linhas com UF válida."""
    if banco_uf is None or banco_uf.empty:
        return pd.DataFrame(columns=["slug", "uf", "n", "n_b_geo", "n_u", "n_geo", "ql", "volume_pequeno"])
    df = banco_uf.copy()
    df = df[df["uf"].notna() & (df["uf"].astype(str).str.strip() != "")]
    if df.empty:
        return df
    df[n_col] = df[n_col].fillna(0).astype(int)
    n_geo = int(df[n_col].sum())
    n_b = df.groupby("slug")[n_col].transform("sum")
    n_u = df.groupby("uf")[n_col].transform("sum")
    df["n_b_geo"] = n_b
    df["n_u"] = n_u
    df["n_geo"] = n_geo
    df["ql"] = None
    ok = (n_b > 0) & (n_u > 0) & (n_geo > 0)
    df.loc[ok, "ql"] = (df.loc[ok, n_col] / df.loc[ok, "n_b_geo"]) / (df.loc[ok, "n_u"] / n_geo)
    df["volume_pequeno"] = (df[n_col] < VOLUME_PEQUENO) | (df["n_u"] < VOLUME_PEQUENO)
    return df


def status_instituicao(n: int, n_coleta: int) -> str:
    if int(n_coleta or 0) <= 0:
        return "sem_coleta"
    if int(n or 0) <= 0:
        return "fora_recorte"
    return "com_registros"


ROTULO_STATUS = {
    "com_registros": "com registros no recorte",
    "fora_recorte": "fora do recorte",
    "sem_coleta": "sem coleta conhecida",
}
