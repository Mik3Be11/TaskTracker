import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


settings = get_settings()

engine_options = {
    "pool_pre_ping": True,
    "connect_args": {
        "connect_timeout": 10,
    },
}

if os.getenv("VERCEL") == "1":
    engine_options["poolclass"] = NullPool
else:
    engine_options.update(
        pool_size=5,
        max_overflow=5,
        pool_timeout=30,
    )

engine = create_engine(
    settings.database_url,
    **engine_options,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
