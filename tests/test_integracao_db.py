"""Integração só no PostgreSQL local. Nunca tenta produção."""

from __future__ import annotations

from pathlib import Path

import pytest
from dotenv import load_dotenv

from jusbr_analises.analises import CapaAnalise
from jusbr_analises.db import ler_sql, reset_engine

_ENV_DEV = Path(__file__).resolve().parents[1] / ".env.development"


@pytest.fixture
def capa(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    for var in ("DATABASE_URL", "PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD"):
        monkeypatch.delenv(var, raising=False)
    if not _ENV_DEV.is_file():
        pytest.skip("sem .env.development")
    load_dotenv(_ENV_DEV, override=True)
    reset_engine()
    try:
        ler_sql("SELECT 1 AS ok")
    except Exception as exc:
        pytest.skip(f"postgres local indisponivel: {type(exc).__name__}")
    return CapaAnalise()


def test_reconcilicao_capa_completa(capa):
    erros = capa.erros_totais()
    assert erros == [], erros


def test_qualidade_tem_colunas(capa):
    q = capa.qualidade().iloc[0]
    for col in (
        "ocorrencias",
        "cnj_unicos",
        "compartilhados",
        "exclusivos",
        "inst_cadastradas",
        "inst_com_dados",
        "inst_recorte",
        "ocorrencias_consignado",
        "cnj_consignado",
    ):
        assert col in q.index
    assert int(q["ocorrencias"]) >= int(q["cnj_unicos"])
    assert int(q["exclusivos"]) + int(q["compartilhados"]) == int(q["cnj_unicos"])


def test_filtro_consignado_nao_estoura(capa):
    q = capa.qualidade(assuntos=["Empréstimo consignado"]).iloc[0]
    assert int(q["ocorrencias"]) == int(q["ocorrencias_consignado"])
    assert capa.consignado_percentual_trivial(["Empréstimo consignado"])


def test_marcador_development(capa):
    df = ler_sql("SELECT ambiente FROM jusbr.dev_marcador WHERE id = 1")
    assert df.iloc[0]["ambiente"] == "development"


def test_nao_e_banco_producao(capa):
    df = ler_sql("SELECT current_database() AS db")
    assert df.iloc[0]["db"] == "juris_intelligence_dev"
