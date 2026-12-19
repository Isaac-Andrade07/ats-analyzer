from alembic import context

from app.db import Base, engine
from app import models  # noqa: F401  (registra as tabelas)

target_metadata = Base.metadata


def run_migrations_online():
    with engine.connect() as conexao:
        context.configure(connection=conexao, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
