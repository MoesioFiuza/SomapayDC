"""Recorte analítico. Neste ciclo só assunto é aplicado nas consultas."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Recorte:
    assuntos: tuple[str, ...] = ()
    # Preparado para ciclos seguintes; ainda não aplicado nas queries.
    instituicoes: tuple[str, ...] = ()
    ufs: tuple[str, ...] = ()
    ramos: tuple[str, ...] = ()
    classes: tuple[str, ...] = ()
    tribunais: tuple[str, ...] = ()
    orgaos: tuple[str, ...] = ()
    periodo_de: str | None = None
    periodo_ate: str | None = None

    def lista_assuntos(self) -> list[str] | None:
        nomes = [a.strip() for a in self.assuntos if a and str(a).strip()]
        return nomes or None


def recorte_assuntos(assuntos: list[str] | None) -> Recorte:
    if not assuntos:
        return Recorte()
    return Recorte(assuntos=tuple(a for a in assuntos if a and str(a).strip()))
