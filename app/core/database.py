"""Conexión a Postgres: engine, sesiones y creación de tablas.

Síncrono a propósito: lo usan comandos de línea (parsing, chunking), donde
`async` no aporta. Si el querying de FastAPI lo necesita, se agrega un
engine async aparte.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.core.db_models import Base

# `pool_pre_ping`: verifica la conexión antes de usarla (útil si Postgres se
# reinició o, en la nube, si la base serverless se "durmió").
engine = create_engine(settings.database_url, pool_pre_ping=True)

# `expire_on_commit=False`: los objetos siguen legibles después del commit.
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def init_db() -> None:
    """Crea la extensión y las tablas que falten. No modifica tablas existentes.

    VERSIÓN PRELIMINAR: para cambiar columnas de una tabla ya creada hará
    falta Alembic (migraciones). Mientras tanto: `docker compose down -v`
    y recargar desde los JSON de data/processed/.
    """
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
