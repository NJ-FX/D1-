import os
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase


ROOT_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DEFAULT_DATABASE = DATA_DIR / "d1_customer_logbook.db"


def _configured_database_url():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        try:
            import streamlit as st

            database_url = st.secrets.get("DATABASE_URL")
        except FileNotFoundError:
            database_url = None

    if database_url:
        database_url = str(database_url).strip()

        if database_url.startswith("postgres://"):
            database_url = (
                "postgresql+psycopg://"
                + database_url[len("postgres://"):]
            )
        elif database_url.startswith("postgresql://"):
            database_url = (
                "postgresql+psycopg://"
                + database_url[len("postgresql://"):]
            )

        return database_url

    return f"sqlite:///{DEFAULT_DATABASE.as_posix()}"


DATABASE_URL = _configured_database_url()


connect_args = {}

if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}


engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


def init_db():
    """Serialize schema creation and legacy import in one transaction."""
    from database import models
    from database.legacy_csv_import import _import_legacy_csv

    with engine.begin() as connection:
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        elif connection.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(174001, 1)"))
        else:
            raise RuntimeError("Unsupported database dialect for initialization")

        Base.metadata.create_all(bind=connection)
        with SessionLocal(bind=connection) as db:
            imported = _import_legacy_csv(db)
            db.flush()
            db.commit()
        return imported


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()