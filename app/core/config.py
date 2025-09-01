"""
Configuration module.

This module contains the application configuration settings including database,
security, and logging configurations.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from typing import List, Optional
import urllib.parse
from app.constants.app_defaults import (
    BATCH_MAX_CONCURRENT_OPERATIONS,
    BATCH_OPERATION_TIMEOUT_SECONDS,
    BATCH_MAX_ITEMS_PER_REQUEST,
    BATCH_SEMAPHORE_TIMEOUT_SECONDS,
)
from pydantic import field_validator
import structlog
# from azure.cognitiveservices.vision.computervision import ComputerVisionClient
# from azure.cognitiveservices.vision.computervision.models import OperationStatusCodes
# from msrest.authentication import CognitiveServicesCredentials
# from azure.core.credentials import AzureKeyCredential

logger = structlog.get_logger(__name__)


class Settings(BaseSettings):
    """
    Application settings.

    This class defines all the configuration settings for the application.
    Settings can be overridden using environment variables.
    """

    # Application settings
    PROJECT_NAME: str = "CPX RE Timesheet Service"
    # Message shown at root endpoint
    ROOT_MESSAGE: str = "Welcome to CPX Re Timesheet Service"

    # Database settings
    DB_USER: str
    DB_PASSWORD: str
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DATABASE_URL: str
    # New fields for DB connection options
    DB_DRIVER: str = "ODBC Driver 18 for SQL Server"
    DB_TRUST_SERVER_CERTIFICATE: str = "yes"
    DB_ENCRYPT: str = "Optional"

    # @property
    # def DATABASE_URL(self) -> str:
    #     user = urllib.parse.quote_plus(self.DB_USER)
    #     password = urllib.parse.quote_plus(self.DB_PASSWORD)
    #     driver = urllib.parse.quote_plus(self.DB_DRIVER)
    #     return (
    #         f"mssql+aioodbc://{user}:{password}@{self.DB_HOST}:{self.DB_PORT}/"
    #         f"{self.DB_NAME}?driver={driver}"
    #         f"&TrustServerCertificate={self.DB_TRUST_SERVER_CERTIFICATE}"
    #         f"&Encrypt={self.DB_ENCRYPT}"
    #     )

    # Database connection pooling settings
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800  # 30 minutes in seconds
    DB_POOL_PRE_PING: bool = True
    DB_ECHO: bool = False  # Controls SQLAlchemy echo parameter for SQL query logging

    # Security settings
    SECRET_KEY: str

    # Logging settings
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # Options: "json" or "text"
    LOG_DIR: str = "logs"  # Directory for log files
    LOG_FILE_MAX_SIZE_MB: int = 10  # Maximum log file size in megabytes
    LOG_FILE_BACKUP_COUNT: int = 5  # Number of backup files to keep

    # API Settings
    API_V1_STR: str = "/api/v1"

    # Auth Service Settings
    AUTH_SERVICE_URL: str = "http://auth-app:8000"  # URL of the auth service
    AUTH_SVC_PORT: int = 8001  # Port for the auth service

    WORKFLOW_SERVICE_URL: str = "http://workflow-app:8000"  # URL of the workflow service
    WORKFLOW_SVC_PORT: int = 8003  # Port for the workflow service

    # Redis Settings
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379

    # OpenTelemetry Settings
    ENABLE_OTEL_EXPORT: bool = False  # Controls export to OpenTelemetry
    # collector
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    OTEL_SERVICE_NAME: str = "cpx-re-timesheet-service"
    OTEL_TRACES_SAMPLER: str = "always_on"
    OTEL_METRICS_EXPORTER: str = "otlp"

    # Metrics Settings
    METRICS_PORT: int = 9090  # Separate port for metrics endpoint
    METRICS_ENABLED: bool = True  # Whether to enable separate metrics server

    # Environment settings
    ENVIRONMENT: str = "development"  # development, staging, production

    # Rate Limiting Settings
    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_REQUESTS: int = 5  # Maximum requests allowed
    RATE_LIMIT_WINDOW_SECONDS: int = 60  # Changed from RATE_LIMIT_WINDOW

    # Logging Settings
    EXCLUDED_LOGGING_PATHS: List[str] = ["/health", "/metrics"]

    # CORS Settings
    CORS_ENABLED: bool = False
    CORS_ORIGINS: str = "http://localhost:5173"
    CORS_METHODS: str = "GET,POST,PUT,DELETE,OPTIONS"
    CORS_HEADERS: str = "*"
    CORS_CREDENTIALS: bool = True

    # Pagination Settings
    DEFAULT_PAGE_SIZE: int = 10  # Default number of records per page
    MAX_PAGE_SIZE: int = 100  # Maximum number of records per page
    MIN_PAGE_SIZE: int = 1  # Minimum number of records per page

    
    # Azure Blob Storage settings
    #AZURE_BLOB_CONNECTION_STRING: str = ""
    #AZURE_BLOB_CONTAINER_NAME: str = ""
    AZURITE_HOST_PORT: Optional[str] = None

    # Azure Blob Storage CORS settings
    AZURE_CORS_ORIGINS: str = CORS_ORIGINS  # Default: same as CORS_ORIGINS
    AZURE_CORS_METHODS: str = "PUT,GET"  # Default: "PUT,GET"
    AZURE_CORS_HEADERS: str = CORS_HEADERS  # Default: same as CORS_HEADERS
    AZURE_EXPOSED_HEADERS: str = "x-ms-blob-type,x-ms-meta-*"
    AZURE_CORS_MAX_AGE_SECONDS: int = 3600

    # Batch processing settings
    BATCH_MAX_CONCURRENT_OPERATIONS: int = BATCH_MAX_CONCURRENT_OPERATIONS
    BATCH_OPERATION_TIMEOUT_SECONDS: int = BATCH_OPERATION_TIMEOUT_SECONDS
    BATCH_MAX_ITEMS_PER_REQUEST: int = BATCH_MAX_ITEMS_PER_REQUEST
    BATCH_SEMAPHORE_TIMEOUT_SECONDS: int = BATCH_SEMAPHORE_TIMEOUT_SECONDS

    # Azure AI OCR settings
    VISION_KEY: str = Field(default="", env="VISION_KEY")
    VISION_ENDPOINT: str = Field(
        default="https://dev-ai-lancesoft.cognitiveservices.azure.com/computervision/imageanalysis:analyze",
        env="VISION_ENDPOINT"
    )
    # Initialize Azure client as None (will be set in startup)
    computervision_client = None

    # computervision_client = ComputerVisionClient(VISION_ENDPOINT, CognitiveServicesCredentials(VISION_KEY))
    @property
    def CORS_ORIGINS_LIST(self) -> List[str]:
        """
        Parse CORS_ORIGINS from comma-separated string to list.

        Returns:
            List[str]: List of allowed origins for CORS
        """
        return (
            [
                origin.strip()
                for origin in self.CORS_ORIGINS.split(",")
                if origin.strip()
            ]
            if self.CORS_ORIGINS
            else ["http://localhost:5173"]
        )

    @property
    def CORS_METHODS_LIST(self) -> List[str]:
        """
        Parse CORS_METHODS from comma-separated string to list.

        Returns:
            List[str]: List of allowed HTTP methods for CORS
        """
        return (
            [
                method.strip()
                for method in self.CORS_METHODS.split(",")
                if method.strip()
            ]
            if self.CORS_METHODS
            else ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
        )

    @property
    def CORS_HEADERS_LIST(self) -> List[str]:
        """
        Parse CORS_HEADERS from comma-separated string to list.

        Returns:
            List[str]: List of allowed headers for CORS
        """
        return (
            [
                header.strip()
                for header in self.CORS_HEADERS.split(",")
                if header.strip()
            ]
            if self.CORS_HEADERS
            else ["*"]
        )

    @property
    def computervision_client(self):
        return ComputerVisionClient(
            endpoint=self.VISION_ENDPOINT,
            credentials=AzureKeyCredential(self.VISION_KEY),
        )

    # @field_validator(
    #     "AZURE_BLOB_CONNECTION_STRING", "AZURE_BLOB_CONTAINER_NAME", mode="after"
    # )
    @classmethod
    def warn_if_azure_blob_config_empty(cls, v, info):
        if not v:
            logger.warning(
                "Azure Blob Storage configuration missing",
                field=info.field_name,
                msg_part1="This may cause document APIs to fail.",
                msg_part2="Please set this value in your environment or .env file.",
            )
        return v

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings with caching.

    Uses lru_cache to cache the settings instance for better performance.

    Returns:
        Settings: Application settings instance
    """
    return Settings()


settings = get_settings()
