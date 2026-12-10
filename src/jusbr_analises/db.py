from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from jusbr_analises.config import DEV_DB, DEV_MARCADOR, TABELA_MARCADOR, db_config

_engine: Engine | None = None


def reset_engine() -> None:
    global _engine
    if _engine is not None:
        _engine.dispose()
        _engine = None


def engine() -> Engine:
    global _engine
    if _engine is None:
        cfg = db_config()
        _engine = create_engine(
            cfg.url,
            pool_pre_ping=True,
            pool_size=2,
            max_overflow=0,
        )
    return _engine


def _validar_destino(conn, ambiente: str) -> None:
    row = conn.execute(text("SELECT current_database()")).fetchone()
    db = row[0] if row else ""
    if ambiente == "development":
        if db != DEV_DB:
            raise RuntimeError(f"Banco inesperado: {db!r}")
        marca = conn.execute(
            text(f"SELECT ambiente FROM {TABELA_MARCADOR} WHERE id = 1")
        ).fetchone()
        if not marca or marca[0] != DEV_MARCADOR:
            raise RuntimeError("Marcador de desenvolvimento ausente ou inválido.")


@contextmanager
def conexao_leitura() -> Iterator:
    cfg = db_config()
    with engine().connect() as conn:
        conn.execute(text("SET default_transaction_read_only = on"))
        _validar_destino(conn, cfg.ambiente)
        yield conn


def ler_sql(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Devolve o resultado de um SELECT agregado. Não use para a capa inteira."""
    with conexao_leitura() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})
