from logging.config import fileConfig
import logging
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.config import settings
from app.core.database import Base
from app.core.logging_config import setup_logging

# Import ALL models here for autogenerate
from app.models.user import User

# Setup application logging
setup_logging()
logger = logging.getLogger('alembic')

config = context.config

# Set database URL from settings
config.set_main_option('sqlalchemy.url', settings.DATABASE_URL)

# Don't use Alembic's logging - use our custom setup
# if config.config_file_name is not None:
#     fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    logger.info(f"Running offline migrations")
    
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()
    
    logger.info("Offline migrations completed")


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    logger.info("Starting online migrations")
    
    try:
        connectable = engine_from_config(
            config.get_section(config.config_ini_section, {}),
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
                logger.info("Running migrations...")
                context.run_migrations()
                logger.info("Migrations completed successfully")
    
    except Exception as e:
        logger.exception(f"Migration failed: {str(e)}")
        raise


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()