import logging
import os

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from orion_v0.config import DatabaseConfig
from orion_v0.errors import DatabaseError
from orion_v0.memory.models import Base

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

def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a factory that creates database sessions. """
    return sessionmaker(bind=engine, expire_on_commit=False)

def init_db(engine: Engine) -> None:
    """Create any missing tables."""
    try:
        Base.metadata.create_all(engine)
    except SQLAlchemyError as exc:
        raise DatabaseError(
            "could not create database tables. Does the database user have "
            "CREATE permission on the public schema?"
        ) from exc
    logger.info("Database tables ready")
