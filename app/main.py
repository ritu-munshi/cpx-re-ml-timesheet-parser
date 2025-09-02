import os
from fastapi import FastAPI
from app.api.v1 import ml_training, predictions, data_management
from app.core.database import init_db_engine
import structlog

logger = structlog.get_logger("app.main")

app = FastAPI(title="CPX RE ML Timesheet Parser", version="1.0.0")

app.include_router(ml_training.router, prefix="/api/v1/training", tags=["training"])
app.include_router(predictions.router, prefix="/api/v1/predictions", tags=["predictions"])
app.include_router(data_management.router, prefix="/api/v1/data", tags=["data"])


@app.on_event("startup")
async def startup_event():
    """Initialize database engine on application startup."""
    try:
        # Build connection string from environment variables
        db_user = os.getenv("DB_USER")
        db_password = os.getenv("DB_PASSWORD")
        db_host = os.getenv("DB_HOST", "localhost")
        db_port = os.getenv("DB_PORT", "1433")
        db_name = os.getenv("DB_NAME")
        db_driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
        db_trust_cert = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes")
        db_encrypt = os.getenv("DB_ENCRYPT", "Optional")
        
        if not db_user or not db_password or not db_name:
            raise ValueError("Missing required database environment variables: DB_USER, DB_PASSWORD, DB_NAME")
        
        # Build SQL Server connection string
        connection_string = (
            f"Driver={{{db_driver}}};"
            f"Server={db_host},{db_port};"
            f"Database={db_name};"
            f"Uid={db_user};"
            f"Pwd={db_password};"
            f"TrustServerCertificate={db_trust_cert};"
            f"Encrypt={db_encrypt};"
        )
        
        logger.info("Initializing database engine", db_host=db_host, db_name=db_name)
        init_db_engine(connection_string=connection_string, connection_id="default")
        logger.info("Database engine initialized successfully")
        
    except Exception as e:
        logger.error("Failed to initialize database engine", error=str(e))
        raise


@app.get("/health", tags=["health"])
async def health_check():
	"""Lightweight health endpoint used by Docker healthcheck."""
	return {"status": "ok"}
