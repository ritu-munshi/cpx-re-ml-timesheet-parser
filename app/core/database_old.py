"""
Database session management module.

This module handles the creation and management of database sessions using SQLAlchemy.
It provides async database session functionality for the application.
"""

from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError
import structlog
from typing import AsyncGenerator
from fastapi import HTTPException, status
from contextlib import asynccontextmanager

from .config import get_settings

logger = structlog.get_logger("app.database")
settings = get_settings()

# Create async engine with aioodbc and proper connection pooling
try:
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DB_ECHO,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        pool_recycle=settings.DB_POOL_RECYCLE,  # Recycle connections after 30 minutes
    )
except Exception as e:
    logger.critical("database_engine_creation_failed", error=str(e), exc_info=True)
    raise RuntimeError(f"Failed to create database engine: {str(e)}")

# Create async session factory
AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency function that yields database sessions.

    This function is used as a FastAPI dependency to provide database sessions
    to route handlers. It ensures proper session cleanup after use.

    Yields:
        AsyncSession: An async database session.

    Raises:
        HTTPException: If there's an error creating or managing the database session.
    """
    session = AsyncSessionLocal()
    try:
        logger.debug("database_session_started")
        yield session
        logger.debug("database_transaction_completed_successfully")
    except HTTPException:
        # Re-raise HTTP exceptions as they are already properly formatted
        raise
    except SQLAlchemyError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}",
        )
    except Exception as e:
        logger.error(
            "unexpected_database_error",
            error_type=type(e).__name__,
            error_message=str(e),
            exc_info=True,
        )
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred",
        )
    finally:
        await session.close()
        logger.debug("database_session_closed")


@asynccontextmanager
async def async_session_context() -> AsyncGenerator[AsyncSession, None]:
    """
    Provides an async context manager for SQLAlchemy AsyncSession lifecycle management.

    This function yields an AsyncSession instance for use within an async context ("async with" block).
    It ensures that the session is always properly closed after use, and handles rollback and logging
    in case of SQLAlchemy or unexpected errors.

    Usage:
        async with async_session_context() as session:
            # Use the session for database operations
            ...

    Yields:
        AsyncSession: An active SQLAlchemy async session for database operations.

    Error Handling:
        - On SQLAlchemyError or general Exception, rolls back the session (if open), logs the error,
          and re-raises the exception.
        - Always closes the session and logs session closure in the 'finally' block.
    """
    session = None
    try:
        session = AsyncSessionLocal()
        logger.debug("context_managed_database_session_started")
        yield session
        logger.debug("context_managed_database_session_completed_successfully")
    except SQLAlchemyError as e:
        if session:
            await session.rollback()
        logger.error(
            "context_managed_database_session_sqlalchemy_error",
            error_type=type(e).__name__,
            error_message=str(e),
            exc_info=True,
        )
        raise
    except Exception as e:
        if session:
            await session.rollback()
        logger.error(
            "context_managed_database_session_unexpected_error",
            error_type=type(e).__name__,
            error_message=str(e),
            exc_info=True,
        )
        raise
    finally:
        if session:
            await session.close()
            logger.debug("context_managed_database_session_closed")


def register_sqlalchemy_event_listeners():
    """Register SQLAlchemy event listeners for connection logging."""

    @event.listens_for(engine.sync_engine, "connect")
    def on_connect(dbapi_connection, connection_record):
        """Log when a new database connection is established."""
        logger.info(
            "database_connection_established", connection_id=id(dbapi_connection)
        )

    @event.listens_for(engine.sync_engine, "checkout")
    def on_checkout(dbapi_connection, connection_record, connection_proxy):
        """Log when a connection is checked out from the pool."""
        logger.debug(
            "database_connection_checked_out", connection_id=id(dbapi_connection)
        )

    @event.listens_for(engine.sync_engine, "checkin")
    def on_checkin(dbapi_connection, connection_record):
        """Log when a connection is returned to the pool."""
        logger.debug(
            "database_connection_checked_in", connection_id=id(dbapi_connection)
        )

    @event.listens_for(engine.sync_engine.pool, "close", insert=True)
    def on_disconnect(dbapi_connection, connection_record):
        """Log when a database connection is closed."""
        logger.info("database_connection_closed", connection_id=id(dbapi_connection))


# Call the function to register the event listeners
register_sqlalchemy_event_listeners()


async def init_db() -> None:
    """Verify database connectivity and log the process."""
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("database_connection_initialization_successful")
    except SQLAlchemyError as e:
        logger.error(
            "database_connection_initialization_failed",
            error_type=type(e).__name__,
            error_message=str(e),
            exc_info=True,
        )
        raise
