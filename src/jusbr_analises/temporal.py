"""Regras temporais: crescimento, YTD, sazonalidade, anomalias. Sem previsão."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

import numpy as np
import pandas as pd

VOLUME_PEQUENO = 30
MAD_LIMIAR = 3.5
MIN_OBS_ANOMALIA = 12
MIN_ANOS_SAZONAL = 3
CAGR_ANOS_MIN = 2


def as_date(valor) -> date | None:
    if valor is None or (isinstance(valor, float) and np.isnan(valor)):
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        return pd.Timestamp(valor).date()
    except (TypeError, ValueError):
        return None


def periodo_incompleto(periodo: date, granularidade: str, data_ref: date) -> bool:
    if granularidade == "mes":
        ultimo = date(periodo.year, periodo.month, monthrange(periodo.year, periodo.month)[1])
        return data_ref < ultimo
    if granularidade == "trimestre":
        mes_fim = ((periodo.month - 1) // 3 + 1) * 3
        ultimo = date(periodo.year, mes_fim, monthrange(periodo.year, mes_fim)[1])
        return data_ref < ultimo
    ultimo = date(periodo.year, 12, 31)
    return data_ref < ultimo


def janela_datas(data_ref: date, preset: str, ini_custom=None, fim_custom=None) -> tuple[date, date]:
    fim = data_ref
    if preset == "custom":
        ini = as_date(ini_custom) or date(data_ref.year - 5, 1, 1)
        fim = as_date(fim_custom) or data_ref
        if ini > fim:
            ini, fim = fim, ini
        return ini, fim
    mapa = {"12m": 12, "24m": 24, "3a": 36, "5a": 60, "10a": 120}
    if preset in mapa:
        meses = mapa[preset]
        ini = (pd.Timestamp(data_ref).replace(day=1) - pd.DateOffset(months=meses - 1)).date()
        return ini, fim
    return date(1990, 1, 1), fim


def periodo_equivalente_anterior(ini: date, fim: date) -> tuple[date, date]:
    dur = (fim - ini).days + 1
    fim_ant = ini - relativedelta(days=1)
    ini_ant = fim_ant - relativedelta(days=dur - 1)
    return ini_ant, fim_ant


def col_metrica(metrica: str) -> str:
    return "cnj_unicos" if metrica == "unicos" else "ocorrencias"


def variacao(atual, anterior) -> dict:
    if anterior is None or atual is None:
        return {"abs": None, "pct": None, "status": "sem_base"}
    try:
        a, b = float(atual), float(anterior)
    except (TypeError, ValueError):
        return {"abs": None, "pct": None, "status": "sem_base"}
    if b == 0:
        if a == 0:
            return {"abs": 0, "pct": None, "status": "zero_zero"}
        return {"abs": a - b, "pct": None, "status": "denominador_zero"}
    return {"abs": a - b, "pct": (a - b) / b, "status": "ok"}


def serie_crescimento(df: pd.DataFrame, coluna: str, granularidade: str) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    out["periodo"] = pd.to_datetime(out["periodo"]).dt.date
    out = out.sort_values("periodo")
    out["mom"] = out[coluna].pct_change() if granularidade == "mes" else None
    out["qoq"] = out[coluna].pct_change() if granularidade == "trimestre" else None
    lag = {"mes": 12, "trimestre": 4, "ano": 1}[granularidade]
    out["anterior"] = out[coluna].shift(1)
    out["equiv_ano"] = out[coluna].shift(lag)
    out["delta_abs"] = out[coluna] - out["anterior"]
    out["mom_pct"] = np.where(out["anterior"] > 0, out["delta_abs"] / out["anterior"], np.nan)
    out["yoy_abs"] = out[coluna] - out["equiv_ano"]
    out["yoy_pct"] = np.where(out["equiv_ano"] > 0, out["yoy_abs"] / out["equiv_ano"], np.nan)
    if granularidade == "trimestre":
        out["qoq_pct"] = out["mom_pct"]
    return out


def media_movel(df: pd.DataFrame, coluna: str, janelas: tuple[int, ...] = (3, 6, 12)) -> pd.DataFrame:
    if df is None or df.empty:
        return df
    out = df.sort_values("periodo").copy()
    for k in janelas:
        out[f"ma{k}"] = out[coluna].rolling(window=k, min_periods=k).mean()
    return out


def ytd(df: pd.DataFrame, coluna: str, data_ref: date) -> dict:
    if df is None or df.empty:
        return {"status": "sem_base", "atual": 0, "anterior": 0}
    s = df.copy()
    s["periodo"] = pd.to_datetime(s["periodo"])
    ano = data_ref.year
    corte = date(ano, data_ref.month, data_ref.day)
    try:
        corte_ant = date(ano - 1, data_ref.month, data_ref.day)
    except ValueError:
        corte_ant = date(ano - 1, data_ref.month, 28)
    atual = s[(s["periodo"].dt.year == ano) & (s["periodo"].dt.date <= corte)]
    anterior = s[(s["periodo"].dt.year == ano - 1) & (s["periodo"].dt.date <= corte_ant)]
    va = float(atual[coluna].sum()) if not atual.empty else 0
    vb = float(anterior[coluna].sum()) if not anterior.empty else 0
    var = variacao(va, vb)
    return {
        "status": var["status"],
        "atual": va,
        "anterior": vb,
        "abs": var["abs"],
        "pct": var["pct"],
        "corte": corte.isoformat(),
        "corte_ant": corte_ant.isoformat(),
        "aviso": "Compara o ano corrente até a data de referência da capa com o mesmo intervalo do ano anterior. Não compara ano parcial com ano cheio.",
    }


def cagr(df: pd.DataFrame, coluna: str, data_ref: date) -> dict:
    if df is None or df.empty:
        return {"cagr": None, "status": "sem_base"}
    s = df.copy()
    s["periodo"] = pd.to_datetime(s["periodo"])
    s["ano"] = s["periodo"].dt.year
    anual = s.groupby("ano", as_index=False)[coluna].sum()
    anual = anual[anual[coluna] >= VOLUME_PEQUENO]
    completos = [int(a) for a in anual["ano"] if a < data_ref.year]
    if len(completos) < CAGR_ANOS_MIN:
        return {"cagr": None, "status": "anos_insuficientes", "aviso": "CAGR exige ao menos dois anos civis completos e positivos."}
    ini_ano, fim_ano = min(completos), max(completos)
    v0 = float(anual.loc[anual["ano"] == ini_ano, coluna].iloc[0])
    v1 = float(anual.loc[anual["ano"] == fim_ano, coluna].iloc[0])
    n = fim_ano - ini_ano
    if n <= 0 or v0 <= 0 or v1 <= 0:
        return {"cagr": None, "status": "nao_comparavel", "ini": ini_ano, "fim": fim_ano}
    return {"cagr": (v1 / v0) ** (1 / n) - 1, "status": "ok", "ini": ini_ano, "fim": fim_ano, "n": n, "v0": v0, "v1": v1}


def heatmap_sazonal(df: pd.DataFrame, coluna: str, data_ref: date) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    s = df.copy()
    s["periodo"] = pd.to_datetime(s["periodo"])
    s["ano"] = s["periodo"].dt.year
    s["mes"] = s["periodo"].dt.month
    anos_ok = [a for a in s["ano"].unique() if a < data_ref.year]
    if len(anos_ok) < MIN_ANOS_SAZONAL:
        return pd.DataFrame()
    return s[s["ano"].isin(anos_ok)].pivot_table(index="ano", columns="mes", values=coluna, aggfunc="sum")


def media_mensal_calendario(df: pd.DataFrame, coluna: str, data_ref: date) -> pd.DataFrame:
    heat = heatmap_sazonal(df, coluna, data_ref)
    if heat is None or heat.empty:
        return pd.DataFrame()
    med = heat.mean(axis=0).rename("media")
    tot = heat.sum(axis=1)
    part = heat.div(tot.replace(0, np.nan), axis=0).mean(axis=0).rename("part_anual")
    return pd.concat([med, part], axis=1).reset_index().rename(columns={"index": "mes"})


def anomalías_mad(df: pd.DataFrame, coluna: str, data_ref: date, granularidade: str) -> pd.DataFrame:
    if df is None or df.empty or granularidade != "mes":
        return pd.DataFrame()
    s = df.copy()
    s["periodo"] = pd.to_datetime(s["periodo"]).dt.date
    s = s.sort_values("periodo")
    s["incompleto"] = [periodo_incompleto(p, "mes", data_ref) for p in s["periodo"]]
    base = s[~s["incompleto"]].copy()
    if len(base) < MIN_OBS_ANOMALIA:
        return pd.DataFrame()
    base["mes"] = [p.month for p in base["periodo"]]
    linhas = []
    for _, row in base.iterrows():
        mesmo = base[(base["mes"] == row["mes"]) & (base["periodo"] != row["periodo"])][coluna]
        ref = mesmo if len(mesmo) >= 4 else base[base["periodo"] != row["periodo"]][coluna]
        if len(ref) < 4:
            continue
        med = float(ref.median())
        mad = float((ref - med).abs().median())
        x = float(row[coluna])
        if mad == 0:
            z = None if x == med else np.inf
            atipico = x != med
        else:
            z = 0.6745 * (x - med) / mad
            atipico = abs(z) >= MAD_LIMIAR
        if not atipico:
            continue
        linhas.append(
            {
                "periodo": row["periodo"].isoformat() if hasattr(row["periodo"], "isoformat") else str(row["periodo"]),
                "observado": x,
                "referencia": med,
                "abs": x - med,
                "pct": None if med == 0 else (x - med) / med,
                "z": None if z is None or np.isinf(z) else float(z),
                "mad": mad,
                "volume_pequeno": x < VOLUME_PEQUENO,
                "limiar": MAD_LIMIAR,
                "janela": "mesmo mês civil em anos anteriores; senão, demais meses completos",
                "n_ref": int(len(ref)),
            }
        )
    return pd.DataFrame(linhas)


def ranking_crescimento(df_inst: pd.DataFrame, coluna: str, granularidade: str) -> pd.DataFrame:
    if df_inst is None or df_inst.empty or "slug" not in df_inst.columns:
        return pd.DataFrame()
    linhas = []
    lag = {"mes": 12, "trimestre": 4, "ano": 1}[granularidade]
    for slug, g in df_inst.groupby("slug"):
        g = g.sort_values("periodo")
        if len(g) < lag + 1:
            continue
        atual = g.iloc[-1]
        if len(g) <= lag:
            continue
        ant = g.iloc[-1 - lag]
        var = variacao(atual[coluna], ant[coluna])
        linhas.append(
            {
                "slug": slug,
                "atual": float(atual[coluna]),
                "anterior": float(ant[coluna]),
                "abs": var["abs"],
                "pct": var["pct"],
                "status": var["status"],
                "periodo": str(atual["periodo"]),
            }
        )
    return pd.DataFrame(linhas).sort_values("pct", ascending=False, na_position="last")


def quadrantes(ranking: pd.DataFrame, cons: pd.Series | None = None) -> pd.DataFrame:
    if ranking is None or ranking.empty:
        return ranking
    d = ranking.dropna(subset=["pct"]).copy()
    if d.empty:
        return d
    limiar_vol = float(d["atual"].median())
    d["volume_alto"] = d["atual"] >= limiar_vol
    d["crescimento_pos"] = d["pct"] >= 0
    def quad(r):
        if r["volume_alto"] and r["crescimento_pos"]:
            return "Alto volume e crescimento positivo"
        if r["volume_alto"] and not r["crescimento_pos"]:
            return "Alto volume e crescimento negativo"
        if r["crescimento_pos"]:
            return "Baixo volume e crescimento positivo"
        return "Baixo volume e crescimento negativo"
    d["quadrante"] = d.apply(quad, axis=1)
    d["limiar_volume"] = limiar_vol
    if cons is not None:
        d["cons"] = d["slug"].map(cons).fillna(0)
    return d


def insights(kpis: dict, ranking: pd.DataFrame, anom: pd.DataFrame, assuntos: pd.DataFrame, ufs: pd.DataFrame) -> list[dict]:
    itens = []
    if ranking is not None and not ranking.empty and ranking["pct"].notna().any():
        top = ranking.dropna(subset=["pct"]).iloc[0]
        itens.append(
            {
                "titulo": "Maior crescimento institucional elegível",
                "texto": f"{top.get('banco_curto') or top['slug']}: {_pct(top['pct'])} no período {top.get('periodo')}.",
                "evidencia": top.to_dict(),
            }
        )
    if kpis.get("pico_periodo"):
        itens.append(
            {
                "titulo": "Mês de maior volume observado",
                "texto": f"{kpis['pico_periodo']}: {_fmt(kpis.get('pico_valor'))} no universo do recorte.",
                "evidencia": {"periodo": kpis["pico_periodo"], "n": kpis.get("pico_valor")},
            }
        )
    if assuntos is not None and not assuntos.empty and "abs" in assuntos.columns:
        a = assuntos.dropna(subset=["abs"]).sort_values("abs", ascending=False).head(1)
        if not a.empty:
            r = a.iloc[0]
            itens.append(
                {
                    "titulo": "Assunto com maior aumento absoluto",
                    "texto": f"{r.get('assunto_folha') or r.get('assunto')}: +{_fmt(r['abs'])}.",
                    "evidencia": r.to_dict(),
                }
            )
    if ufs is not None and not ufs.empty and "pct" in ufs.columns:
        u = ufs.dropna(subset=["pct"]).sort_values("pct", ascending=False)
        u = u[u.get("atual", 0) >= VOLUME_PEQUENO] if "atual" in u.columns else u
        if not u.empty:
            r = u.iloc[0]
            itens.append(
                {
                    "titulo": "UF com maior variação percentual elegível",
                    "texto": f"{r.get('uf')}: {_pct(r['pct'])} (volume mínimo {VOLUME_PEQUENO}).",
                    "evidencia": r.to_dict(),
                }
            )
    if anom is not None and not anom.empty:
        r = anom.iloc[0]
        itens.append(
            {
                "titulo": "Período estatisticamente atípico",
                "texto": f"{r['periodo']}: observado {_fmt(r['observado'])} contra mediana {_fmt(r['referencia'])}. Não indica fraude nem risco jurídico.",
                "evidencia": r.to_dict() if hasattr(r, "to_dict") else dict(r),
            }
        )
    return itens[:6]


def _fmt(n) -> str:
    try:
        return f"{int(round(float(n))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def _pct(v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    return f"{100 * float(v):+.1f}%".replace(".", ",")
