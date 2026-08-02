import os
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

from database.database import Base

# Importar todos os modelos é necessário para que
# o Alembic registre as tabelas no Base.metadata.
from app.models.alerta import Alerta  # noqa: F401
from app.models.bookmaker import Bookmaker  # noqa: F401
from app.models.bookmaker_fonte import BookmakerFonte  # noqa: F401
from app.models.historico_odd import HistoricoOdd  # noqa: F401
from app.models.jogo import Jogo  # noqa: F401
from app.models.odd import Odd  # noqa: F401
from app.models.surebet import Surebet  # noqa: F401


load_dotenv()

config = context.config


if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def obter_database_url() -> str:
    """
    Retorna a URL definida no ambiente.

    Quando DATABASE_URL não existir, utiliza a URL
    configurada no arquivo alembic.ini.
    """

    database_url = os.getenv("DATABASE_URL")

    if database_url:
        return database_url

    return config.get_main_option(
        "sqlalchemy.url",
    )


DATABASE_URL = obter_database_url()

# Substitui sqlalchemy.url em tempo de execução.
# Assim, o mesmo Alembic funciona com SQLite,
# PostgreSQL, Docker e produção.
config.set_main_option(
    "sqlalchemy.url",
    DATABASE_URL.replace("%", "%%"),
)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Executa migrations sem abrir conexão direta
    com o banco.
    """

    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={
            "paramstyle": "named",
        },
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Executa migrations com conexão ativa.
    """

    configuracao = config.get_section(
        config.config_ini_section,
        {},
    )

    configuracao["sqlalchemy.url"] = DATABASE_URL

    connectable = engine_from_config(
        configuracao,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()