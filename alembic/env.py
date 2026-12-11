"""Alembic environment, as in meta-analytics, but for the "monday" schema only.

Alembic keeps its own version table in that schema (monday.alembic_version), so it never touches the
socials_analytics schema or its migrations.
"""

from logging.config import fileConfig

from sqlalchemy import create_engine, pool, text

from alembic import context
from src.models import SCHEMA, Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def include_name(name, type_, parent_names):
    """Only look at our own schema."""
    if type_ == "schema":
        return name == SCHEMA
    return True


OPTIONS = {
    "target_metadata": target_metadata,
    "version_table_schema": SCHEMA,
    "include_schemas": True,
    "include_name": include_name,
}


def run_migrations_offline():
    """`alembic upgrade head --sql`: print the SQL instead of running it (no database connection needed)."""
    context.configure(dialect_name="postgresql", literal_binds=True, **OPTIONS)
    with context.begin_transaction():
        context.execute(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"')  # before the version table in it
        context.run_migrations()


def run_migrations_online():
    from src.db_conn import connection_url  # only here: --sql needs no database login

    engine = create_engine(connection_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"'))
        connection.commit()

        context.configure(connection=connection, **OPTIONS)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
