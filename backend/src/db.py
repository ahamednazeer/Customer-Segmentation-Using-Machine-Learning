from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from .config import Settings


class Base(DeclarativeBase):
    pass


def init_db(settings: Settings):
    # SQLite file under backend/data/app.db
    engine = create_engine(settings.db_url, connect_args={"check_same_thread": False} if settings.db_url.startswith("sqlite") else {})
    Base.metadata.create_all(engine)
    global SessionLocal
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()