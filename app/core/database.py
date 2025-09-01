"""
Database session management module for Azure Functions.

This module handles the creation and management of database sessions using SQLAlchemy,
optimized for Azure Functions environment.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
import structlog
from typing import AsyncGenerator, Dict, Any, Optional
from contextlib import asynccontextmanager
import asyncio
import time
from collections import OrderedDict
import urllib.parse
import os

logger = structlog.get_logger("azure_function.database")

# Global variables for periodic logging
_last_stats_log_time = time.time()
_stats_log_interval = int(
    os.environ.get("CACHE_DB_ENGINE_STATS_LOG_INTERVAL_SECONDS", "300")
)  # 5 minutes default
_stats_log_lock = asyncio.Lock()  # Lock for synchronizing stats logging

# Configuration for memory management (optimized for Azure Functions)
CACHE_DB_MAX_ENGINES = int(
    os.environ.get("CACHE_DB_MAX_ENGINES", "10")
)  # Smaller limit for Azure Functions
CACHE_DB_ENGINE_TTL_SECONDS = int(
    os.environ.get("CACHE_DB_ENGINE_TTL_SECONDS", "1800")
)  # 30 minutes TTL
CACHE_DB_ENGINE_CLEANUP_INTERVAL_SECONDS = int(
    os.environ.get("CACHE_DB_ENGINE_CLEANUP_INTERVAL_SECONDS", "300")
)  # 5 minutes

# Global cache for engines and session factories with LRU behavior
_engines: OrderedDict[str, Any] = OrderedDict()
_session_factories: OrderedDict[str, Any] = OrderedDict()
_engine_locks: Dict[str, asyncio.Lock] = {}
_engine_timestamps: Dict[str, float] = {}
_last_cleanup_time = time.time()
_cleanup_lock = asyncio.Lock()  # Lock for synchronizing cleanup operations


class Base(DeclarativeBase):
    pass


def convert_connection_string_to_url(connection_string: str) -> str:
    """
    Convert a SQL Server connection string to SQLAlchemy URL format.
    Supports both on-premises SQL Server and Azure SQL Database connection strings.
    Handles parameters in a case-insensitive manner.

    Args:
        connection_string: SQL Server or Azure SQL connection string

    Returns:
        str: SQLAlchemy URL format

    Raises:
        ValueError: If connection string cannot be parsed
    """
    # If it's already a URL format, return as is
    if connection_string.startswith(
        ("mssql+", "sqlite://", "postgresql://", "mysql://")
    ):
        return connection_string

    # Parse SQL Server connection string
    # Extract key-value pairs in a case-insensitive manner
    params = {}
    for part in connection_string.split(";"):
        if "=" in part:
            key, value = part.split("=", 1)
            # Normalize key to lowercase for case-insensitive comparison
            params[key.strip().lower()] = value.strip()

    # Extract required parameters with case-insensitive support
    # Try multiple possible key variations for each parameter
    data_source = (
        params.get("data source") or params.get("server") or params.get("datasource")
    )
    initial_catalog = (
        params.get("initial catalog")
        or params.get("database")
        or params.get("initialcatalog")
    )
    user_id = params.get("user id") or params.get("uid") or params.get("userid")
    password = params.get("password") or params.get("pwd")
    trusted_connection = (
        params.get("trusted_connection", "false").lower() == "true"
        or params.get("trusted connection", "false").lower() == "true"
    )
    integrated_security = (
        params.get("integrated security", "false").lower() == "true"
        or params.get("integratedsecurity", "false").lower() == "true"
    )

    # Azure SQL specific parameters
    encrypt = params.get("encrypt", "optional")
    trust_server_certificate = (
        params.get("trustservercertificate", "false").lower() == "true"
        or params.get("trust server certificate", "false").lower() == "true"
    )

    # Parse driver - handle both "Driver={driver_name}" and "driver=driver_name" formats
    driver_raw = params.get("driver", "ODBC Driver 18 for SQL Server")

    if driver_raw.startswith("{") and driver_raw.endswith("}"):
        # Extract driver name from {driver_name} format
        driver = driver_raw[1:-1]  # Remove curly braces

    else:
        driver = driver_raw

    # Validate required parameters
    if not data_source or data_source.strip() == "":
        raise ValueError("Data Source or Server not found in connection string")

    if not initial_catalog or initial_catalog.strip() == "":
        raise ValueError("Initial Catalog or Database not found in connection string")

    # Parse server name and port
    server = data_source
    port = None

    # Handle Azure SQL format: tcp:<server-name>.database.windows.net,1433
    if data_source.startswith("tcp:"):
        # Azure SQL format
        server_part = data_source[4:]  # Remove "tcp:" prefix
        if "," in server_part:
            server, port_str = server_part.split(",", 1)
            try:
                port = int(port_str)
            except ValueError:
                port = None
        else:
            server = server_part
    elif "\\" in data_source:
        # Named instance: SERVER\INSTANCE
        server, instance = data_source.split("\\", 1)
        port = None
    elif ":" in data_source and not data_source.startswith("tcp:"):
        # Server with port: SERVER:PORT
        server, port_str = data_source.split(":", 1)
        try:
            port = int(port_str)
        except ValueError:
            port = None

    # Build SQLAlchemy URL
    if trusted_connection or integrated_security:
        # Windows Authentication
        if port:
            url = f"mssql+aioodbc://@{server}:{port}/{initial_catalog}"
        else:
            url = f"mssql+aioodbc://@{server}/{initial_catalog}"

        # Add driver and authentication parameters
        driver_encoded = urllib.parse.quote_plus(driver)
        url += f"?driver={driver_encoded}"
        url += "&Trusted_Connection=yes"

        # Handle encryption settings
        if encrypt.lower() == "yes":
            url += "&Encrypt=yes"
            if not trust_server_certificate:
                url += "&TrustServerCertificate=no"
        else:
            url += "&Encrypt=Optional"
    else:
        # SQL Authentication
        if not user_id or not password:
            raise ValueError("User ID and Password required for SQL Authentication")

        user_id_encoded = urllib.parse.quote_plus(user_id)
        password_encoded = urllib.parse.quote_plus(password)

        if port:
            url = (
                f"mssql+aioodbc://{user_id_encoded}:{password_encoded}"
                f"@{server}:{port}/{initial_catalog}"
            )
        else:
            url = (
                f"mssql+aioodbc://{user_id_encoded}:{password_encoded}"
                f"@{server}/{initial_catalog}"
            )

        # Add driver and encryption parameters
        driver_encoded = urllib.parse.quote_plus(driver)
        url += f"?driver={driver_encoded}"

        # Handle encryption settings
        if encrypt.lower() == "yes":
            url += "&Encrypt=yes"
            if not trust_server_certificate:
                url += "&TrustServerCertificate=no"
        else:
            url += "&Encrypt=Optional"

    # Add additional parameters if present (case-insensitive exclusion)
    additional_params = []
    excluded_keys = {
        "data source",
        "server",
        "datasource",
        "initial catalog",
        "database",
        "initialcatalog",
        "user id",
        "uid",
        "userid",
        "password",
        "pwd",
        "trusted_connection",
        "trusted connection",
        "integrated security",
        "integratedsecurity",
        "driver",
        "encrypt",
        "trustservercertificate",
        "trust server certificate",
    }

    for key, value in params.items():
        if key.lower() not in excluded_keys:
            # Encode parameter values
            encoded_value = urllib.parse.quote_plus(value)
            additional_params.append(f"{key}={encoded_value}")

    if additional_params:
        url += "&" + "&".join(additional_params)

    return url


def get_engine_lock(connection_string: str) -> asyncio.Lock:
    """
    Get or create a lock for a specific connection string to prevent race conditions
    when creating engines.

    Args:
        connection_string: The connection string to get a lock for

    Returns:
        asyncio.Lock: A lock for the connection string
    """
    if connection_string not in _engine_locks:
        _engine_locks[connection_string] = asyncio.Lock()
    return _engine_locks[connection_string]


async def cleanup_expired_engines():
    """
    Clean up expired engines based on TTL and enforce maximum engine limit.
    This function should be called periodically to prevent memory leaks.
    """
    global _last_cleanup_time

    current_time = time.time()

    # Acquire lock to synchronize cleanup timing check and update
    async with _cleanup_lock:
        # Only run cleanup if enough time has passed
        if current_time - _last_cleanup_time < CACHE_DB_ENGINE_CLEANUP_INTERVAL_SECONDS:
            return

        _last_cleanup_time = current_time

        # Log engine stats before cleanup
        await log_engine_stats_periodically()

    try:
        # Remove expired engines
        expired_engines = []
        for connection_string, timestamp in _engine_timestamps.items():
            if current_time - timestamp > CACHE_DB_ENGINE_TTL_SECONDS:
                expired_engines.append(connection_string)

        for connection_string in expired_engines:
            # Capture the age before removing the engine
            age_seconds = current_time - _engine_timestamps[connection_string]
            await _remove_engine(connection_string)
            logger.info(
                "engine_expired_and_removed",
                connection_string_hash=hash(connection_string),
                age_seconds=age_seconds,
            )

        # If we still have too many engines, remove the oldest ones
        while len(_engines) > CACHE_DB_MAX_ENGINES:
            # Remove the oldest engine (first in OrderedDict)
            oldest_connection_string = next(iter(_engines))
            await _remove_engine(oldest_connection_string)
            logger.warning(
                "engine_removed_due_to_limit",
                connection_string_hash=hash(oldest_connection_string),
                current_count=len(_engines),
                max_limit=CACHE_DB_MAX_ENGINES,
            )

    except Exception as e:
        logger.error("engine_cleanup_failed", error=str(e), exc_info=True)


async def _remove_engine(connection_string: str):
    """
    Remove an engine and its associated resources.

    Args:
        connection_string: The connection string to remove
    """
    try:
        # Dispose of the engine
        if connection_string in _engines:
            engine = _engines[connection_string]
            await engine.dispose()
            logger.debug(
                "engine_disposed", connection_string_hash=hash(connection_string)
            )

        # Remove from all caches
        _engines.pop(connection_string, None)
        _session_factories.pop(connection_string, None)
        _engine_timestamps.pop(connection_string, None)

        # Clean up lock if no other engines are using it
        if connection_string in _engine_locks:
            del _engine_locks[connection_string]

    except Exception as e:
        logger.error(
            "engine_removal_failed",
            connection_string_hash=hash(connection_string),
            error=str(e),
        )


async def get_or_create_engine_and_session_factory(
    connection_string: str,
) -> tuple[Any, Any]:
    """
    Get or create an engine and session factory for a given connection string.
    Uses caching to avoid recreating engines for the same connection string.
    Implements memory management with LRU behavior and TTL.

    Args:
        connection_string: The database connection string

    Returns:
        tuple: (engine, session_factory)

    Raises:
        RuntimeError: If engine creation fails
    """
    # Run cleanup before checking cache
    await cleanup_expired_engines()

    # Log engine stats periodically
    await log_engine_stats_periodically()

    # Check if we already have this engine cached
    if connection_string in _engines:
        # Move to end (most recently used)
        _engines.move_to_end(connection_string)
        _session_factories.move_to_end(connection_string)
        _engine_timestamps[connection_string] = time.time()

        logger.debug(
            "using_cached_engine", connection_string_hash=hash(connection_string)
        )
        return _engines[connection_string], _session_factories[connection_string]

    # Use lock to prevent race conditions when creating engines
    lock = get_engine_lock(connection_string)
    async with lock:
        # Double-check after acquiring lock
        if connection_string in _engines:
            _engines.move_to_end(connection_string)
            _session_factories.move_to_end(connection_string)
            _engine_timestamps[connection_string] = time.time()

            logger.debug(
                "using_cached_engine_after_lock",
                connection_string_hash=hash(connection_string),
            )
            return _engines[connection_string], _session_factories[connection_string]

        # Check if we're at the limit
        if len(_engines) >= CACHE_DB_MAX_ENGINES:
            logger.warning(
                "engine_limit_reached",
                current_count=len(_engines),
                max_limit=CACHE_DB_MAX_ENGINES,
                new_connection_hash=hash(connection_string),
            )
            # Remove the oldest engine to make room
            oldest_connection_string = next(iter(_engines))
            await _remove_engine(oldest_connection_string)

        try:
            logger.debug(
                "creating_new_engine", connection_string_hash=hash(connection_string)
            )

            # Convert connection string to SQLAlchemy URL format if needed
            try:
                sqlalchemy_url = convert_connection_string_to_url(connection_string)
                logger.debug(
                    "connection_string_converted",
                    original_hash=hash(connection_string),
                    url_hash=hash(sqlalchemy_url),
                )
            except ValueError as e:
                logger.error(
                    "connection_string_conversion_failed",
                    error=str(e),
                    connection_string_hash=hash(connection_string),
                )
                raise RuntimeError(f"Invalid connection string: {str(e)}")

            # Create dynamic engine with Azure Functions optimized settings
            dynamic_engine = create_async_engine(
                sqlalchemy_url,
                echo=os.environ.get("DB_ECHO", "False").lower() == "true",
                pool_pre_ping=os.environ.get("DB_POOL_PRE_PING", "True").lower()
                == "true",
                # Smaller pool size for Azure Functions
                pool_size=int(os.environ.get("DB_POOL_SIZE", "5")),
                max_overflow=int(os.environ.get("DB_MAX_OVERFLOW", "10")),
                pool_timeout=float(os.environ.get("DB_POOL_TIMEOUT", "30")),
                # Shorter recycle time for Azure Functions
                pool_recycle=int(os.environ.get("DB_POOL_RECYCLE", "900")),
                isolation_level="READ COMMITTED",
            )

            # Create dynamic session factory using async_sessionmaker
            dynamic_session_factory = async_sessionmaker(
                bind=dynamic_engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False,
            )

            # Cache the engine and session factory (adds to end of OrderedDict)
            _engines[connection_string] = dynamic_engine
            _session_factories[connection_string] = dynamic_session_factory
            _engine_timestamps[connection_string] = time.time()

            logger.info(
                "dynamic_engine_created",
                connection_string_hash=hash(connection_string),
                total_engines=len(_engines),
            )
            return dynamic_engine, dynamic_session_factory

        except Exception as e:
            logger.error(
                "dynamic_engine_creation_failed",
                error=str(e),
                connection_string_hash=hash(connection_string),
                exc_info=True,
            )
            raise RuntimeError(f"Failed to create database engine: {str(e)}")


def init_db_engine(
    connection_string: Optional[str] = None, connection_id: str = "default"
):
    """
    Initialize the database engine with the provided connection string.

    This function should be called during Azure Function initialization
    to configure the database connection.

    Args:
        connection_string: Database connection string. If None, will try to get from environment.
        connection_id: Identifier for this database connection. Defaults to "default".

    Returns:
        str: The connection_id used for this connection
    """
    # Get connection string from parameter or environment variable
    db_url = connection_string

    if not db_url:
        logger.critical("database_url_missing")
        raise ValueError("Database connection string not provided")

    try:
        # Convert connection string to URL format if needed
        try:
            sqlalchemy_url = convert_connection_string_to_url(db_url)
            logger.debug(
                "connection_string_converted",
                original_hash=hash(db_url),
                url_hash=hash(sqlalchemy_url),
            )
        except ValueError as e:
            logger.error(
                "connection_string_conversion_failed",
                error=str(e),
                connection_string_hash=hash(db_url),
            )
            raise RuntimeError(f"Invalid connection string: {str(e)}")

        # Create async engine with Azure Functions optimized settings
        engine = create_async_engine(
            sqlalchemy_url,
            echo=os.environ.get("DB_ECHO", "False").lower() == "true",
            pool_pre_ping=os.environ.get("DB_POOL_PRE_PING", "True").lower() == "true",
            # Smaller pool size for Azure Functions
            pool_size=int(os.environ.get("DB_POOL_SIZE", "5")),
            max_overflow=int(os.environ.get("DB_MAX_OVERFLOW", "10")),
            pool_timeout=float(os.environ.get("DB_POOL_TIMEOUT", "30")),
            # Shorter recycle time for Azure Functions
            pool_recycle=int(os.environ.get("DB_POOL_RECYCLE", "900")),
            isolation_level="READ COMMITTED",
        )

        # Create async session factory
        session_factory = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        # Store in dictionaries
        _engines[connection_id] = engine
        _session_factories[connection_id] = session_factory
        _engine_timestamps[connection_id] = time.time()

        logger.info("database_engine_initialized", connection_id=connection_id)
    except Exception as e:
        logger.critical(
            "database_engine_creation_failed",
            connection_id=connection_id,
            error=str(e),
            exc_info=True,
        )
        raise RuntimeError(f"Failed to create database engine: {str(e)}")


@asynccontextmanager
async def get_db_session(
    connection_id: str = "default",
) -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager for database sessions in Azure Functions.

    Usage:
        async with get_db_session(connection_id="tenant1") as session:
            # Use session for database operations

    Args:
        connection_id: Identifier for the database connection to use. Defaults to "default".

    Yields:
        AsyncSession: An async database session.

    Raises:
        RuntimeError: If the database engine hasn't been initialized for the given connection_id.
    """
    if connection_id not in _session_factories:
        logger.error("database_engine_not_initialized", connection_id=connection_id)
        raise RuntimeError(
            f"Database engine not initialized for connection_id: {connection_id}. "
            "Call init_db_engine first."
        )

    session = _session_factories[connection_id]()
    try:
        logger.debug("database_session_started", connection_id=connection_id)
        yield session
        await session.commit()
        logger.debug("database_transaction_committed", connection_id=connection_id)
    except SQLAlchemyError as e:
        await session.rollback()
        logger.error(
            "database_error",
            connection_id=connection_id,
            error_type=type(e).__name__,
            error_message=str(e),
            exc_info=True,
        )
        raise
    except Exception as e:
        await session.rollback()
        logger.error(
            "unexpected_database_error",
            connection_id=connection_id,
            error_type=type(e).__name__,
            error_message=str(e),
            exc_info=True,
        )
        raise
    finally:
        await session.close()
        logger.debug("database_session_closed", connection_id=connection_id)


async def verify_db_connection(connection_id: str = "default") -> bool:
    """
    Verify database connectivity for a specific connection.

    Args:
        connection_id: Identifier for the database connection to verify. Defaults to "default".

    Returns:
        bool: True if connection is successful, False otherwise.
    """
    if connection_id not in _session_factories:
        logger.error("database_engine_not_initialized", connection_id=connection_id)
        return False

    try:
        async with _session_factories[connection_id]() as session:
            await session.execute(text("SELECT 1"))
            logger.info(
                "database_connection_verification_successful",
                connection_id=connection_id,
            )
            return True
    except SQLAlchemyError as e:
        logger.error(
            "database_connection_verification_failed",
            connection_id=connection_id,
            error_type=type(e).__name__,
            error_message=str(e),
            exc_info=True,
        )
        raise


def get_available_connections() -> list[str]:
    """
    Get a list of all available connection IDs.

    Returns:
        list[str]: List of connection IDs that have been initialized.
    """
    return list(_engines.keys())


def get_engine_stats() -> Dict[str, Any]:
    """
    Get statistics about the current engine cache.

    Returns:
        Dict containing cache statistics
    """
    return {
        "total_engines": len(_engines),
        "max_engines": CACHE_DB_MAX_ENGINES,
        "cache_utilization": (
            len(_engines) / CACHE_DB_MAX_ENGINES if CACHE_DB_MAX_ENGINES > 0 else 0
        ),
        "engine_connection_strings": [hash(cs) for cs in _engines.keys()],
        "oldest_engine_age": (
            time.time() - min(_engine_timestamps.values()) if _engine_timestamps else 0
        ),
        "newest_engine_age": (
            time.time() - max(_engine_timestamps.values()) if _engine_timestamps else 0
        ),
        "default_engine_configured": "default" in _engines,
    }


async def log_engine_stats_periodically() -> None:
    """
    Log engine statistics periodically based on the configured interval.
    This function should be called regularly to monitor engine cache health.
    Thread-safe implementation using asyncio.Lock.
    """
    global _last_stats_log_time

    # Use lock to prevent race conditions
    async with _stats_log_lock:
        current_time = time.time()

        # Only log if enough time has passed since the last log
        if current_time - _last_stats_log_time >= _stats_log_interval:
            try:
                stats = get_engine_stats()
                logger.info(
                    "engine_cache_stats_periodic",
                    total_engines=stats["total_engines"],
                    max_engines=stats["max_engines"],
                    cache_utilization=stats["cache_utilization"],
                    oldest_engine_age=stats["oldest_engine_age"],
                    newest_engine_age=stats["newest_engine_age"],
                    default_engine_configured=stats["default_engine_configured"],
                    available_connections=get_available_connections(),
                )
                _last_stats_log_time = current_time
            except Exception as e:
                logger.error(
                    "engine_stats_logging_failed",
                    error_type=type(e).__name__,
                    error=str(e),
                    exc_info=True,
                )


async def update_stats_log_interval(new_interval_seconds: int) -> None:
    """
    Update the stats logging interval in a thread-safe manner.

    Args:
        new_interval_seconds: New interval in seconds
    """
    global _stats_log_interval

    async with _stats_log_lock:
        _stats_log_interval = new_interval_seconds
        logger.info(
            "stats_log_interval_updated",
            new_interval_seconds=new_interval_seconds,
        )


async def cleanup_engines():
    """
    Clean up all cached engines. This should be called during application shutdown.
    """
    logger.info("cleaning_up_database_engines")

    # Close all dynamic engines
    for connection_string in list(_engines.keys()):
        await _remove_engine(connection_string)

    logger.info("database_engines_cleanup_completed")
