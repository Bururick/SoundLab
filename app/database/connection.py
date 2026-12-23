from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Путь к базе данных
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DATABASE_URL = f"sqlite:///{DATA_DIR / 'soundlab.db'}"


# Создаём подключение
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)


# Создаём фабрику сессий
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# Базовый класс моделей
class Base(DeclarativeBase):
    pass

def create_tables():
    from app.database import models
    Base.metadata.create_all(bind=engine)