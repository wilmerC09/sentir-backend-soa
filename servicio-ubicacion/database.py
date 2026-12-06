import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool

_default_sqlite = (
    "sqlite:////tmp/sentir_ubicacion.db"
    if os.getenv("VERCEL")
    else "sqlite:///./sentir_ubicacion.db"
)
DATABASE_URL = os.getenv("DATABASE_URL", _default_sqlite).strip()

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql+psycopg2://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql+psycopg2://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # NullPool evita agotar el límite de conexiones en funciones serverless (Vercel + Supabase)
    engine_kwargs = {"pool_pre_ping": True}
    if os.getenv("VERCEL"):
        engine_kwargs["poolclass"] = NullPool
    engine = create_engine(DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
