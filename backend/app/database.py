import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parents[1]

# Memuat .env secara eksplisit
env_path = BASE_DIR / ".env"
load_dotenv(dotenv_path=env_path)

# Mengambil URL MySQL
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{BASE_DIR / 'simponi.db'}",
)

def ensure_database_configured() -> None:
    if os.getenv("VERCEL") == "1" and SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
        raise RuntimeError(
            "DATABASE_URL harus menunjuk ke database persisten saat backend berjalan di Vercel"
        )

connect_args = {"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()