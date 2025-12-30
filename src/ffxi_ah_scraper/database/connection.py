"""Database connection management"""

import os
from contextlib import contextmanager
from typing import Generator, Optional

from loguru import logger
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

from .models import Base


class DatabaseManager:
    """Manages database connections and sessions"""

    def __init__(self, database_url: Optional[str] = None, echo: bool = False):
        """
        Initialize database manager

        Args:
            database_url: PostgreSQL connection string (defaults to env var)
            echo: Whether to echo SQL statements (for debugging)
        """
        self.database_url = database_url or os.getenv(
            "DATABASE_URL", "postgresql://localhost:5432/ffxi_scraper"
        )
        self.echo = echo
        self.engine: Optional[Engine] = None
        self.SessionLocal: Optional[sessionmaker] = None

    def init_engine(self, pool_size: int = 5, max_overflow: int = 10) -> None:
        """
        Initialize database engine and session factory

        Args:
            pool_size: Number of connections to maintain
            max_overflow: Maximum overflow connections
        """
        try:
            logger.info(f"Initializing database engine: {self._safe_url()}")

            # Create engine with connection pooling
            self.engine = create_engine(
                self.database_url,
                echo=self.echo,
                poolclass=QueuePool,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_pre_ping=True,  # Verify connections before using
            )

            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False, autoflush=False, bind=self.engine
            )

            # Test connection
            with self.engine.connect() as conn:
                logger.success("Database connection established")

        except Exception as e:
            logger.error(f"Failed to initialize database: {str(e)}")
            raise

    def create_tables(self) -> None:
        """Create all tables if they don't exist"""
        if not self.engine:
            raise RuntimeError("Engine not initialized. Call init_engine() first")

        try:
            logger.info("Creating database tables...")
            Base.metadata.create_all(bind=self.engine)
            logger.success("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create tables: {str(e)}")
            raise

    def drop_tables(self) -> None:
        """Drop all tables (WARNING: deletes all data)"""
        if not self.engine:
            raise RuntimeError("Engine not initialized. Call init_engine() first")

        logger.warning("Dropping all database tables...")
        Base.metadata.drop_all(bind=self.engine)
        logger.info("All tables dropped")

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Get a database session context manager

        Usage:
            with db_manager.get_session() as session:
                session.query(Item).all()

        Yields:
            Session: SQLAlchemy session
        """
        if not self.SessionLocal:
            raise RuntimeError("Session factory not initialized. Call init_engine() first")

        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Session error: {str(e)}")
            raise
        finally:
            session.close()

    def get_raw_session(self) -> Session:
        """
        Get a raw session (caller responsible for managing it)

        Returns:
            Session: SQLAlchemy session
        """
        if not self.SessionLocal:
            raise RuntimeError("Session factory not initialized. Call init_engine() first")

        return self.SessionLocal()

    def close(self) -> None:
        """Close database engine and cleanup"""
        if self.engine:
            logger.info("Closing database connections...")
            self.engine.dispose()
            logger.success("Database connections closed")

    def _safe_url(self) -> str:
        """Get database URL with password masked"""
        if "@" in self.database_url:
            parts = self.database_url.split("@")
            if "://" in parts[0]:
                protocol, creds = parts[0].split("://")
                if ":" in creds:
                    user = creds.split(":")[0]
                    return f"{protocol}://{user}:****@{parts[1]}"
        return self.database_url

    def __enter__(self):
        """Context manager entry"""
        if not self.engine:
            self.init_engine()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()


# Global database instance (optional)
_db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> DatabaseManager:
    """
    Get or create global database manager instance

    Returns:
        DatabaseManager: Global database manager
    """
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
        _db_manager.init_engine()
    return _db_manager


def init_database(database_url: Optional[str] = None, create_tables: bool = True) -> DatabaseManager:
    """
    Initialize database with tables

    Args:
        database_url: PostgreSQL connection string
        create_tables: Whether to create tables

    Returns:
        DatabaseManager: Configured database manager
    """
    db_manager = DatabaseManager(database_url=database_url)
    db_manager.init_engine()

    if create_tables:
        db_manager.create_tables()

    return db_manager
