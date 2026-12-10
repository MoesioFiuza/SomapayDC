"""Reconciliação de totais. Operam sobre números já agregados, sem ir ao banco."""

from __future__ import annotations


def ocorrencias_adicionais(ocorrencias: int, cnj_unicos: int) -> int:
    return int(ocorrencias) - int(cnj_unicos)


def erros_reconcilicao(
    *,
    ocorrencias: int,
    cnj_unicos: int,
    compartilhados: int,
    exclusivos: int,
    soma_ocorrencias_por_instituicao: int | None = None,
    soma_unicos_por_instituicao: int | None = None,
) -> list[str]:
    erros: list[str] = []
    if ocorrencias < cnj_unicos:
        erros.append("ocorrencias < cnj_unicos")
    if compartilhados > cnj_unicos:
        erros.append("compartilhados > cnj_unicos")
    if exclusivos + compartilhados != cnj_unicos:
        erros.append("exclusivos + compartilhados != cnj_unicos")
    if soma_ocorrencias_por_instituicao is not None and soma_ocorrencias_por_instituicao != ocorrencias:
        erros.append("soma ocorrencias por instituicao != total ocorrencias")
    if soma_unicos_por_instituicao is not None and soma_unicos_por_instituicao != ocorrencias:
        erros.append(
            "soma de CNJs unicos por instituicao != ocorrencias "
            "(esperado se o par instituicao/CNJ for único)"
        )
    return erros


def proporcao(numerador: int, denominador: int) -> float | None:
    if denominador == 0:
        return None
    return numerador / denominador
