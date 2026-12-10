"""CR3 e CR5 sobre vínculos do recorte. Não é participação de mercado."""

from __future__ import annotations

import pandas as pd

from jusbr_analises.indices import hhi as indice_hhi


def hhi(ranking: pd.DataFrame) -> dict:
    return indice_hhi(ranking)


def concentracao_cr(ranking: pd.DataFrame, k: int) -> dict:
    """Soma dos k maiores volumes / total de vínculos do recorte."""
    if ranking is None or ranking.empty:
        return {"k": k, "pct": None, "volume": 0, "total": 0, "slugs": [], "nomes": [], "aviso": "Sem ocorrências no recorte."}
    dados = ranking.copy()
    dados["n"] = dados["n"].fillna(0).astype(int)
    total = int(dados["n"].sum())
    if total <= 0:
        return {"k": k, "pct": None, "volume": 0, "total": 0, "slugs": [], "nomes": [], "aviso": "Denominador zero: não há ocorrências no recorte."}
    positivos = dados[dados["n"] > 0].sort_values("n", ascending=False)
    efetivo = min(k, len(positivos))
    top = positivos.head(efetivo)
    volume = int(top["n"].sum())
    nomes = list(top["banco_curto"]) if "banco_curto" in top.columns else list(top.get("slug", []))
    slugs = list(top["slug"]) if "slug" in top.columns else []
    aviso = None
    if len(positivos) < k:
        aviso = f"O recorte tem {len(positivos)} instituição(ões) com registros; o índice usa as {efetivo} disponíveis."
    return {
        "k": k,
        "k_efetivo": efetivo,
        "pct": volume / total,
        "volume": volume,
        "total": total,
        "slugs": slugs,
        "nomes": nomes,
        "aviso": aviso,
    }
