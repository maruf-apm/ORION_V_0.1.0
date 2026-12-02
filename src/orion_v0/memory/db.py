import logging
import os
from re import S
from sys import version

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine
from sqlalchemy.exc import SQLAlchemyError

from orion_v0.config import DatabaseConfig
from orion_v0.errors import DatabaseError

logger = logging.getLogger(__name__)

def build_engine(settings: DatabaseConfig) -> Engine:
    """Create the SQLAlchemy engine. This does not nonnect yet."""

    password = os.environ.get(settings.password_env)
    if not password:
        raise DatabaseError(
            f"Environment variable {settings.password_env} is not set. "
            "Check your .env file."
        )

    url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.user,
        password=password,
        host=settings.host,
        port=settings.port,
        database=settings.name
    )
    return create_engine(url, pool_pre_ping=True)

def check_connection(engine: Engine) -> None:
    """Run a trivial query to prove the database is reachable."""
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version()")).scalar_one()
    except SQLAlchemyError as exc:
        raise DatabaseError(
            "Cannot connect to PostgreSQL. Is the postgresql service running, "
            "and does the password in .env match the database?"
        ) from exc

    logger.info("Connected to PostgreSQL: %s", version)
