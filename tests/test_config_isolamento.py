from __future__ import annotations

import os

import pytest

from jusbr_analises import config


def _dev_ok(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("PGHOST", "127.0.0.1")
    monkeypatch.setenv("PGPORT", "55432")
    monkeypatch.setenv("PGDATABASE", "juris_intelligence_dev")
    monkeypatch.setenv("PGUSER", "juris_dev_reader")
    monkeypatch.setenv("PGPASSWORD", "x")
    monkeypatch.setenv("PGSSLMODE", "disable")


def test_flask_nao_carrega_dotenv_de_producao():
    assert os.environ.get("FLASK_SKIP_DOTENV") == "1"


def test_app_env_ausente(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="obrigatório"):
        config.db_config()


def test_app_env_invalido(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    with pytest.raises(RuntimeError, match="inválido"):
        config.db_config()


def test_porta_5432_rejeitada_em_development(monkeypatch):
    _dev_ok(monkeypatch)
    monkeypatch.setenv("PGPORT", "5432")
    with pytest.raises(RuntimeError, match="produção|5432"):
        config.db_config()


def test_banco_scraper_unificado_rejeitado(monkeypatch):
    _dev_ok(monkeypatch)
    monkeypatch.setenv("PGDATABASE", "scraper_unificado")
    with pytest.raises(RuntimeError, match="produção|scraper"):
        config.db_config()


def test_usuario_scraper_rejeitado(monkeypatch):
    _dev_ok(monkeypatch)
    monkeypatch.setenv("PGUSER", "scraper")
    with pytest.raises(RuntimeError, match="produção|scraper"):
        config.db_config()


def test_host_nao_local_rejeitado(monkeypatch):
    _dev_ok(monkeypatch)
    monkeypatch.setenv("PGHOST", "212.47.68.222")
    with pytest.raises(RuntimeError, match="development só aceita"):
        config.db_config()


def test_development_ok(monkeypatch):
    _dev_ok(monkeypatch)
    cfg = config.db_config()
    assert cfg.host == "127.0.0.1"
    assert cfg.port == 55432
    assert cfg.database == "juris_intelligence_dev"
    assert cfg.user == "juris_dev_reader"
    assert "5432" not in cfg.url.split("55432")[0] or cfg.port == 55432


def test_url_producao_rejeitada(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://scraper:x@127.0.0.1:5432/scraper_unificado",
    )
    with pytest.raises(RuntimeError):
        config.db_config()


def test_sem_fallback_quando_incompleto(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("PGHOST", raising=False)
    monkeypatch.delenv("PGPORT", raising=False)
    monkeypatch.delenv("PGDATABASE", raising=False)
    monkeypatch.delenv("PGUSER", raising=False)
    monkeypatch.delenv("PGPASSWORD", raising=False)
    monkeypatch.setattr(config, "load_dotenv", lambda *a, **k: False)
    with pytest.raises(RuntimeError, match="incompleta|obrigatório|só aceita"):
        config.db_config()
