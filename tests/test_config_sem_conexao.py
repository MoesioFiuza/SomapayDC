"""Simula destinos proibidos sem abrir socket."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from jusbr_analises import config
from jusbr_analises import db as dbmod


def test_engine_nao_e_chamado_se_config_invalida(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://scraper:x@127.0.0.1:5432/scraper_unificado",
    )
    dbmod.reset_engine()
    with patch("jusbr_analises.db.create_engine") as factory:
        with pytest.raises(RuntimeError):
            dbmod.engine()
        factory.assert_not_called()


def test_marcador_invalido_fecha_antes_de_consultar_dados(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("PGHOST", "127.0.0.1")
    monkeypatch.setenv("PGPORT", "55432")
    monkeypatch.setenv("PGDATABASE", "juris_intelligence_dev")
    monkeypatch.setenv("PGUSER", "juris_dev_reader")
    monkeypatch.setenv("PGPASSWORD", "x")

    class _FakeConn:
        def __init__(self):
            self._n = 0

        def execute(self, stmt, *_a, **_k):
            self._n += 1
            sql = str(stmt)

            class _R:
                def __init__(self, row):
                    self._row = row

                def fetchone(self):
                    return self._row

            if "current_database" in sql:
                return _R(("juris_intelligence_dev",))
            return _R(("staging",))

    cfg = config.db_config()
    with pytest.raises(RuntimeError, match="Marcador"):
        dbmod._validar_destino(_FakeConn(), cfg.ambiente)
