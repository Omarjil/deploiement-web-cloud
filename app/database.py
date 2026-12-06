import os
import time

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://cloudapp:cloudapp@localhost:5432/cloudapp",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def wait_for_db(max_attempts: int = 30, delay: int = 2) -> None:
    """Attend que PostgreSQL accepte les connexions (utile au démarrage Docker)."""
    for attempt in range(1, max_attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as exc:  # noqa: BLE001 - on veut voir la cause
            print(f"[db] pas encore prête ({attempt}/{max_attempts}) : {exc}", flush=True)
            time.sleep(delay)
    raise RuntimeError("Impossible de joindre PostgreSQL après plusieurs tentatives")
