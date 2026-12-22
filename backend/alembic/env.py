from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection, create_engine

from app import models  # noqa: F401
from app.config import settings
from app.db import Base, engine

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_offline() -> None:
    context.configure(
        dialect_name=engine.dialect.name,
        target_metadata=Base.metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # Tests pass their own connection so they can roll everything back.
    connection = config.attributes.get("connection")
    if connection is not None:
        run_migrations(connection)
        return
    owner = create_engine(settings.migration_url, hide_parameters=True)
    try:
        with owner.connect() as new_connection:
            run_migrations(new_connection)
    finally:
        owner.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
