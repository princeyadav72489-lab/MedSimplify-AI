from collections.abc import Iterator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import get_settings

_url = get_settings().database_url
_connect_args = {"check_same_thread": False} if _url.startswith("sqlite") else {}
engine: Engine = create_engine(_url, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


if _url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_conn, _record):  # pragma: no cover - trivial
        dbapi_conn.execute("PRAGMA foreign_keys=ON")


def _migrate(eng: Engine = engine) -> None:
    """Add columns introduced after a database file was first created (no Alembic needed)."""
    true_literal = "1" if eng.dialect.name == "sqlite" else "TRUE"
    wanted = {
        "source": "VARCHAR(20) NOT NULL DEFAULT 'printed'",
        "verified": f"BOOLEAN NOT NULL DEFAULT {true_literal}",
    }
    existing = {c["name"] for c in inspect(eng).get_columns("reports")}
    with eng.begin() as conn:
        for name, ddl in wanted.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE reports ADD COLUMN {name} {ddl}"))


def init_db() -> None:
    from backend.database import models  # noqa: F401  (register tables)

    Base.metadata.create_all(engine)
    _migrate()


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
