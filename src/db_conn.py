from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import scoped_session, sessionmaker

from src import config


def connection_url():
    """DATABASE_URL if set, otherwise the data science database login from Key Vault."""
    if url := config.get_setting("DATABASE_URL", ""):
        return url
    login = config.dsdb_login()
    return URL.create(
        drivername="postgresql+psycopg2",
        username=login["user"],
        password=login["password"],
        host=login["host"],
        port=int(login["port"]),
        database=login["dbname"],
        query={"sslmode": "require"},
    )


engine = create_engine(connection_url(), echo=False, pool_pre_ping=True)

SessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False))
