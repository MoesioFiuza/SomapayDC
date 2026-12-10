"""Formato CNJ e dígitos verificadores. Não prova que o processo existe no tribunal."""

from __future__ import annotations

import re

RE_FORMATO = re.compile(r"^[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4}$")


def so_digitos(numero: str) -> str:
    return re.sub(r"\D", "", numero or "")


def formato_valido(numero: str | None) -> bool:
    return bool(numero and RE_FORMATO.match(numero.strip()))


def dv_valido(numero: str | None) -> bool:
    """Módulo 97 (Resolução CNJ). Formato inválido implica DV inválido."""
    if not formato_valido(numero):
        return False
    n = so_digitos(numero)
    if len(n) != 20:
        return False
    informado = int(n[7:9])
    corpo = n[0:7] + n[9:]
    resto = int(corpo + "00") % 97
    esperado = 98 - resto
    return informado == esperado
