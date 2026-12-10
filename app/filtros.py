"""Estado central dos filtros. Vive no dcc.Store da sessão do navegador."""

from __future__ import annotations

from jusbr_analises.catalogo import CURTO_POR_SLUG, INSTITUICOES, RAMO_EXIBICAO, UFS_BR
from jusbr_analises.tratar import nome_curto

VAZIO: dict = {
    "geracao": 0,
    "instituicoes": [],
    "ufs": [],
    "assuntos": [],
    "consignado": False,
    "ramos": [],
    "ajuiz_ini": None,
    "ajuiz_fim": None,
}


def novo(base: dict | None = None) -> dict:
    estado = {**VAZIO, **(base or {})}
    estado["geracao"] = int(estado.get("geracao") or 0) + 1
    for chave in ("instituicoes", "ufs", "assuntos", "ramos"):
        vals = estado.get(chave) or []
        estado[chave] = [v for v in vals if v]
    return estado


def opcoes_instituicao() -> list[dict]:
    return [{"label": i["nome_curto"], "value": i["slug"]} for i in INSTITUICOES]


def opcoes_uf() -> list[dict]:
    return [{"label": uf, "value": uf} for uf in UFS_BR]


def opcoes_ramo() -> list[dict]:
    return [{"label": rotulo, "value": chave} for chave, rotulo in RAMO_EXIBICAO.items() if chave in {"estadual", "federal", "trabalhista", "eleitoral"}]


def chips(estado: dict) -> list[dict]:
    itens = []
    for slug in estado.get("instituicoes") or []:
        itens.append({"tipo": "instituicoes", "valor": slug, "rotulo": f"Instituição: {nome_curto(slug)}"})
    for uf in estado.get("ufs") or []:
        itens.append({"tipo": "ufs", "valor": uf, "rotulo": f"UF: {uf}"})
    for ass in estado.get("assuntos") or []:
        itens.append({"tipo": "assuntos", "valor": ass, "rotulo": f"Assunto: {ass}"})
    if estado.get("consignado"):
        itens.append({"tipo": "consignado", "valor": True, "rotulo": "Crédito consignado"})
    for ramo in estado.get("ramos") or []:
        itens.append({"tipo": "ramos", "valor": ramo, "rotulo": f"Ramo: {RAMO_EXIBICAO.get(ramo, ramo)}"})
    if estado.get("ajuiz_ini") or estado.get("ajuiz_fim"):
        ini = estado.get("ajuiz_ini") or "…"
        fim = estado.get("ajuiz_fim") or "…"
        itens.append({"tipo": "ajuiz", "valor": "x", "rotulo": f"Ajuizamento: {ini}–{fim}"})
    return itens


def remover(estado: dict, tipo: str, valor) -> dict:
    atual = novo(estado)
    if tipo == "consignado":
        atual["consignado"] = False
    elif tipo == "ajuiz":
        atual["ajuiz_ini"] = None
        atual["ajuiz_fim"] = None
    elif tipo in atual and isinstance(atual[tipo], list):
        atual[tipo] = [v for v in atual[tipo] if v != valor]
    return atual


def rotulo_curto(slug: str) -> str:
    return CURTO_POR_SLUG.get(slug, slug)
