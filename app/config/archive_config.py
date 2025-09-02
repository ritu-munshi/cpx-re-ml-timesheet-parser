#!/usr/bin/env python3
"""
Training Data Archive Configuration
Settings for controlling historical data archiving behavior
"""

from dataclasses import dataclass
from typing import Optional
import os

@dataclass
class ArchiveConfig:
    """Configuration for training data archiving"""
    
    # Enable/disable archiving
    enabled: bool = True
    
    # Archive strategies to use
    enable_weekly_snapshots: bool = True
    enable_incremental_changes: bool = True
    enable_model_lineage: bool = True
    enable_analytics: bool = False  # More resource intensive
    
    # Storage settings
    archive_base_dir: str = "training_data_archive"
    max_archive_size_mb: int = 1000  # Maximum archive size in MB
    retention_days: int = 365  # Keep archives for 1 year
    
    # Performance settings
    compress_archives: bool = True
    async_archiving: bool = True  # Archive in background
    
    # Failure handling
    continue_on_archive_failure: bool = True  # Don't fail entire update if archiving fails
    
    @classmethod
    def from_env(cls) -> 'ArchiveConfig':
        """Create config from environment variables"""
        return cls(
            enabled=os.getenv("ARCHIVE_ENABLED", "true").lower() == "true",
            enable_weekly_snapshots=os.getenv("ARCHIVE_WEEKLY_SNAPSHOTS", "true").lower() == "true",
            enable_incremental_changes=os.getenv("ARCHIVE_INCREMENTAL", "true").lower() == "true",
            enable_model_lineage=os.getenv("ARCHIVE_MODEL_LINEAGE", "true").lower() == "true",
            enable_analytics=os.getenv("ARCHIVE_ANALYTICS", "false").lower() == "true",
            archive_base_dir=os.getenv("ARCHIVE_BASE_DIR", "training_data_archive"),
            max_archive_size_mb=int(os.getenv("ARCHIVE_MAX_SIZE_MB", "1000")),
            retention_days=int(os.getenv("ARCHIVE_RETENTION_DAYS", "365")),
            compress_archives=os.getenv("ARCHIVE_COMPRESS", "true").lower() == "true",
            async_archiving=os.getenv("ARCHIVE_ASYNC", "true").lower() == "true",
            continue_on_archive_failure=os.getenv("ARCHIVE_CONTINUE_ON_FAILURE", "true").lower() == "true"
        )
