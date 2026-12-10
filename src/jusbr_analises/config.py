from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv

# Flask/Dash carregam `.env` automaticamente no debug; isso apontaria ao túnel.
os.environ["FLASK_SKIP_DOTENV"] = "1"

_RAIZ = Path(__file__).resolve().parents[2]

SCHEMA = "jusbr"
TABELA_PROCESSO = f"{SCHEMA}.processo"
TABELA_INSTITUICAO = f"{SCHEMA}.instituicao"
TABELA_MARCADOR = f"{SCHEMA}.dev_marcador"

DATA_MIN = date(1990, 1, 1)

AMBIENTES = frozenset({"development", "production"})

DEV_HOST = "127.0.0.1"
DEV_PORT = 55432
DEV_DB = "juris_intelligence_dev"
DEV_USER = "juris_dev_reader"
DEV_MARCADOR = "development"

_PROIBIDO_DEV = frozenset({"5432", "scraper_unificado", "scraper"})


def data_max() -> date:
    return date.today()


def _carregar_dotenv() -> None:
    env = (os.getenv("APP_ENV") or "").strip()
    if not env:
        raise RuntimeError(
            "APP_ENV é obrigatório (development ou production). "
            "Não há fallback para o banco de produção."
        )
    if env not in AMBIENTES:
        raise RuntimeError(f"APP_ENV inválido: {env!r}")
    arquivo = _RAIZ / f".env.{env}"
    if arquivo.is_file():
        load_dotenv(arquivo, override=False)
    # Nunca carrega .env (túnel / produção).


@dataclass(frozen=True)
class DbConfig:
    url: str
    ambiente: str
    host: str
    port: int
    database: str
    user: str


def _url_psycopg2(url: str) -> str:
    if url.startswith("postgresql+psycopg2://"):
        return url
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    return url


def _parse_url(url: str) -> tuple[str, int, str, str]:
    normal = url.replace("postgresql+psycopg2://", "postgresql://", 1)
    u = urlparse(normal)
    host = u.hostname or ""
    port = int(u.port or 0)
    database = (u.path or "").lstrip("/")
    user = unquote(u.username or "")
    return host, port, database, user


def db_config() -> DbConfig:
    _carregar_dotenv()
    ambiente = (os.getenv("APP_ENV") or "").strip()
    if ambiente not in AMBIENTES:
        raise RuntimeError("APP_ENV é obrigatório e deve ser development ou production.")

    url = (os.getenv("DATABASE_URL") or "").strip()
    if url:
        host, port, database, user = _parse_url(url)
    else:
        host = (os.getenv("PGHOST") or "").strip()
        port_s = (os.getenv("PGPORT") or "").strip()
        database = (os.getenv("PGDATABASE") or "").strip()
        user = (os.getenv("PGUSER") or "").strip()
        password = os.getenv("PGPASSWORD") or ""
        ssl = os.getenv("PGSSLMODE") or "disable"
        if not (host and port_s and database and user):
            raise RuntimeError(
                "Configuração incompleta: defina DATABASE_URL ou PGHOST/PGPORT/PGDATABASE/PGUSER."
            )
        port = int(port_s)
        url = f"postgresql://{user}:{password}@{host}:{port}/{database}?sslmode={ssl}"

    if ambiente == "development":
        if str(port) in _PROIBIDO_DEV or database in _PROIBIDO_DEV or user in _PROIBIDO_DEV:
            raise RuntimeError(
                "Destino de produção recusado em development "
                "(porta 5432, banco scraper_unificado ou usuário scraper)."
            )
        if host != DEV_HOST or port != DEV_PORT or database != DEV_DB or user != DEV_USER:
            raise RuntimeError(
                "development só aceita "
                f"{DEV_USER}@{DEV_HOST}:{DEV_PORT}/{DEV_DB}."
            )

    return DbConfig(
        url=_url_psycopg2(url),
        ambiente=ambiente,
        host=host,
        port=port,
        database=database,
        user=user,
    )
