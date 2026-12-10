from __future__ import annotations

import re
from datetime import date

import pandas as pd

from jusbr_analises.catalogo import (
    CURTO_POR_SLUG,
    NOME_POR_SLUG,
    RAMO_EXIBICAO,
    RAMO_POR_JUSTICA,
)
from jusbr_analises.config import DATA_MIN, data_max

_RE_CLASSE = re.compile(r"^(.*)\s*\((-?\d+)\)\s*$")
_RE_ASSUNTO_ITEM = re.compile(r"^\s*\((\-?\d+)\)\s*(.+?)\s*$")


def nome_banco(slug: str | None) -> str:
    if not slug:
        return "(sem banco)"
    return NOME_POR_SLUG.get(slug, slug)


def nome_curto(slug: str | None) -> str:
    if not slug:
        return "(sem banco)"
    return CURTO_POR_SLUG.get(slug, slug)


def rotulo_ramo(ramo: str | None, cnj_justica: str | None = None) -> str:
    if ramo:
        return RAMO_EXIBICAO.get(ramo, ramo)
    if cnj_justica:
        chave = RAMO_POR_JUSTICA.get(str(cnj_justica).strip())
        if chave:
            return RAMO_EXIBICAO.get(chave, chave)
        return f"segmento CNJ {cnj_justica} (sem mapa)"
    return "sem ramo"


def eixo_geo(uf: str | None, ramo: str | None, tribunal: str | None = None) -> str:
    """UF só quando existe. Federal e TRT interestadual não viram estado inventado."""
    if uf:
        return uf
    if (ramo or "") == "federal" or (tribunal or "").startswith("Federal"):
        return tribunal or "Justiça federal (sem UF)"
    if ramo:
        return f"{rotulo_ramo(ramo)} (sem UF)"
    return "sem mapa"


def parse_classe(texto: str | None) -> dict[str, str | None]:
    bruto = (texto or "").strip()
    if not bruto or bruto == "-":
        return {"classe_nome": None, "classe_codigo": None, "classe_invalida": False}
    m = _RE_CLASSE.match(bruto)
    if not m:
        return {"classe_nome": bruto, "classe_codigo": None, "classe_invalida": False}
    nome, codigo = m.group(1).strip(), m.group(2)
    invalida = codigo == "-1" or "inválido" in nome.lower() or "invalido" in nome.lower()
    return {"classe_nome": nome, "classe_codigo": codigo, "classe_invalida": invalida}


def parse_assunto(texto: str | None) -> dict[str, str | bool | None]:
    bruto = (texto or "").strip()
    if not bruto:
        return {
            "assunto_folha": None,
            "assunto_folha_codigo": None,
            "assunto_cadeia": None,
            "consignado": False,
        }
    partes = [p.strip() for p in bruto.split("|") if p.strip()]
    folha = partes[0] if partes else bruto
    m = _RE_ASSUNTO_ITEM.match(folha)
    if m:
        codigo, nome = m.group(1), m.group(2).strip()
    else:
        codigo, nome = None, folha
    return {
        "assunto_folha": nome,
        "assunto_folha_codigo": codigo,
        "assunto_cadeia": bruto,
        "consignado": "consignad" in bruto.lower(),
    }


def data_exibivel(valor) -> date | None:
    if valor is None or pd.isna(valor):
        return None
    if isinstance(valor, pd.Timestamp):
        valor = valor.date()
    if not isinstance(valor, date):
        return None
    if valor.year >= 9999:
        return None
    if valor < DATA_MIN or valor > data_max():
        return None
    return valor


def ano_exibivel(ano) -> int | None:
    if ano is None or pd.isna(ano):
        return None
    y = int(ano)
    if y < DATA_MIN.year or y > data_max().year:
        return None
    return y


def enriquecer_banco(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "slug" in out.columns:
        out["banco"] = out["slug"].map(nome_banco)
        out["banco_curto"] = out["slug"].map(nome_curto)
    return out


def enriquecer_ramo(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    just = out["cnj_justica"] if "cnj_justica" in out.columns else None
    if "ramo" in out.columns:
        if just is not None:
            out["ramo_rotulo"] = [
                rotulo_ramo(r, j) for r, j in zip(out["ramo"], just)
            ]
        else:
            out["ramo_rotulo"] = out["ramo"].map(lambda r: rotulo_ramo(r))
    return out


def enriquecer_classe(df: pd.DataFrame) -> pd.DataFrame:
    parsed = df["classe"].map(parse_classe)
    extra = pd.DataFrame(list(parsed))
    return pd.concat([df.reset_index(drop=True), extra], axis=1)


def enriquecer_assunto(df: pd.DataFrame) -> pd.DataFrame:
    parsed = df["assunto"].map(parse_assunto)
    extra = pd.DataFrame(list(parsed))
    return pd.concat([df.reset_index(drop=True), extra], axis=1)


def filtrar_anos_validos(df: pd.DataFrame, coluna: str = "ano") -> pd.DataFrame:
    out = df.copy()
    out["ano_ok"] = out[coluna].map(ano_exibivel)
    return out.dropna(subset=["ano_ok"]).astype({"ano_ok": int})
