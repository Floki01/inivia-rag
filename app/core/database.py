"""Conexión a Postgres y creación del esquema `content`.

Las tablas se definen con SQLAlchemy Core en app/core/schema.py. Aquí solo
está el engine (la "fábrica" de conexiones) y la inicialización.

Uso típico (una transacción: commit al salir, rollback si hay error):

    with engine.begin() as conn:
        conn.execute(...)
"""

from sqlalchemy import create_engine, text

from app.config import settings
from app.core.schema import metadata

# `pool_pre_ping`: verifica la conexión antes de usarla (útil si Postgres se
# reinició o, en la nube, si una base serverless se "durmió").
engine = create_engine(settings.database_url, pool_pre_ping=True)


def init_db() -> None:
    """Crea la extensión, el esquema y las tablas que falten.

    Es seguro ejecutarlo sobre una base existente: `create_all` solo crea lo
    que no existe y NUNCA modifica tablas ya creadas. Para cambiar columnas
    de una tabla existente hará falta una migración (Alembic).
    """
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS content"))
        metadata.create_all(conn)
