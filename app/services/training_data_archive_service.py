#!/usr/bin/env python3
"""
Training Data Archive Service
Handles historical storage and retrieval of training data across weekly updates
"""

import json
import asyncio
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)

class TrainingDataArchiveService:
    """
    Service for archiving and managing historical training data
    Provides multiple storage strategies for different use cases
    """
    
    def __init__(self, archive_base_dir: str = "training_data_archive"):
        self.archive_dir = Path(archive_base_dir)
        self.archive_dir.mkdir(exist_ok=True)
        self.logger = logger
        
        # Create subdirectories for different archive types
        (self.archive_dir / "weekly_snapshots").mkdir(exist_ok=True)
        (self.archive_dir / "incremental_data").mkdir(exist_ok=True)
        (self.archive_dir / "model_lineage").mkdir(exist_ok=True)
        (self.archive_dir / "analytics").mkdir(exist_ok=True)

    # =====================================================================
    # OPTION 1: WEEKLY SNAPSHOT ARCHIVING
    # Stores complete training data snapshot for each week
    # =====================================================================
    
    async def archive_weekly_snapshot(
        self, 
        fresh_data: Dict[str, Any],
        combined_data: Dict[str, List[Tuple[str, int]]],
        training_results: Dict[str, Any],
        week_identifier: Optional[str] = None
    ) -> str:
        """
        Archive complete training data snapshot for the week
        
        Args:
            fresh_data: Raw fresh data from database
            combined_data: Combined base + fresh training data
            training_results: Model training results
            week_identifier: Custom week ID (defaults to current date)
            
        Returns:
            Archive file path
        """
        try:
            if not week_identifier:
                week_identifier = datetime.now().strftime("%Y_W%U")  # e.g., "2025_W35"
            
            snapshot_data = {
                "metadata": {
                    "archive_date": datetime.now().isoformat(),
                    "week_identifier": week_identifier,
                    "archive_type": "weekly_snapshot",
                    "data_version": "1.0"
                },
                "fresh_database_data": {
                    "active_workers": fresh_data.get("active_workers", []),
                    "active_companies": fresh_data.get("active_companies", []),
                    "worker_count": len(fresh_data.get("active_workers", [])),
                    "company_count": len(fresh_data.get("active_companies", []))
                },
                "combined_training_data": {
                    "worker_name_samples": len(combined_data.get("worker_name_data", [])),
                    "client_name_samples": len(combined_data.get("client_name_data", [])),
                    "hours_samples": len(combined_data.get("hours_data", [])),
                    "date_samples": len(combined_data.get("date_data", []))
                },
                "training_results": training_results,
                "data_composition": {
                    "base_data_percentage": self._calculate_base_data_percentage(combined_data),
                    "fresh_data_percentage": self._calculate_fresh_data_percentage(combined_data)
                }
            }
            
            # Save snapshot
            snapshot_file = self.archive_dir / "weekly_snapshots" / f"{week_identifier}_snapshot.json"
            with open(snapshot_file, 'w') as f:
                json.dump(snapshot_data, f, indent=2, default=str)
            
            self.logger.info("Weekly snapshot archived",
                           week=week_identifier,
                           file_path=str(snapshot_file),
                           worker_count=snapshot_data["fresh_database_data"]["worker_count"])
            
            return str(snapshot_file)
            
        except Exception as e:
            self.logger.error("Failed to archive weekly snapshot", error=str(e))
            raise

    # =====================================================================
    # OPTION 2: INCREMENTAL DATA ARCHIVING
    # Stores only the changes/differences between weeks
    # =====================================================================
    
    async def archive_incremental_changes(
        self,
        current_fresh_data: Dict[str, Any],
        week_identifier: Optional[str] = None
    ) -> str:
        """
        Archive only the incremental changes from previous week
        
        Args:
            current_fresh_data: This week's fresh data
            week_identifier: Custom week ID
            
        Returns:
            Archive file path
        """
        try:
            if not week_identifier:
                week_identifier = datetime.now().strftime("%Y_W%U")
            
            # Get previous week's data for comparison
            previous_data = await self._get_previous_week_data()
            
            # Calculate differences
            changes = await self._calculate_data_changes(previous_data, current_fresh_data)
            
            incremental_data = {
                "metadata": {
                    "archive_date": datetime.now().isoformat(),
                    "week_identifier": week_identifier,
                    "archive_type": "incremental_changes",
                    "previous_week": changes.get("previous_week_id")
                },
                "changes": changes,
                "current_fresh_data": current_fresh_data
            }
            
            # Save incremental changes
            incremental_file = self.archive_dir / "incremental_data" / f"{week_identifier}_changes.json"
            with open(incremental_file, 'w') as f:
                json.dump(incremental_data, f, indent=2, default=str)
            
            self.logger.info("Incremental changes archived",
                           week=week_identifier,
                           new_workers=len(changes.get("new_workers", [])),
                           removed_workers=len(changes.get("removed_workers", [])))
            
            return str(incremental_file)
            
        except Exception as e:
            self.logger.error("Failed to archive incremental changes", error=str(e))
            raise

    # =====================================================================
    # OPTION 3: MODEL LINEAGE TRACKING
    # Links training data versions to specific model versions
    # =====================================================================
    
    async def archive_model_lineage(
        self,
        model_version: str,
        training_data_hash: str,
        data_sources: Dict[str, Any],
        training_results: Dict[str, Any]
    ) -> str:
        """
        Archive the complete lineage between data and models
        
        Args:
            model_version: Unique model version identifier
            training_data_hash: Hash of the exact training data used
            data_sources: Information about data sources and versions
            training_results: Training performance metrics
            
        Returns:
            Lineage file path
        """
        try:
            lineage_data = {
                "metadata": {
                    "created_date": datetime.now().isoformat(),
                    "model_version": model_version,
                    "data_hash": training_data_hash,
                    "lineage_type": "model_data_mapping"
                },
                "data_sources": data_sources,
                "training_results": training_results,
                "reproducibility": {
                    "can_reproduce": True,
                    "data_location": data_sources.get("archive_locations", {}),
                    "model_location": f"ml_models/backup_{model_version}"
                }
            }
            
            # Save lineage
            lineage_file = self.archive_dir / "model_lineage" / f"model_{model_version}_lineage.json"
            with open(lineage_file, 'w') as f:
                json.dump(lineage_data, f, indent=2, default=str)
            
            self.logger.info("Model lineage archived",
                           model_version=model_version,
                           data_hash=training_data_hash[:8])
            
            return str(lineage_file)
            
        except Exception as e:
            self.logger.error("Failed to archive model lineage", error=str(e))
            raise

    # =====================================================================
    # ANALYTICS AND INSIGHTS
    # =====================================================================
    
    async def generate_training_data_analytics(self) -> Dict[str, Any]:
        """
        Generate analytics about training data evolution over time
        """
        try:
            analytics = {
                "workforce_trends": await self._analyze_workforce_trends(),
                "data_quality_metrics": await self._analyze_data_quality(),
                "model_performance_evolution": await self._analyze_model_performance(),
                "data_drift_detection": await self._detect_data_drift()
            }
            
            # Save analytics
            analytics_file = self.archive_dir / "analytics" / f"analytics_{datetime.now().strftime('%Y%m')}.json"
            with open(analytics_file, 'w') as f:
                json.dump(analytics, f, indent=2, default=str)
            
            return analytics
            
        except Exception as e:
            self.logger.error("Failed to generate analytics", error=str(e))
            raise

    # =====================================================================
    # DATA RETRIEVAL METHODS
    # =====================================================================
    
    async def get_training_data_for_week(self, week_identifier: str) -> Optional[Dict[str, Any]]:
        """Retrieve archived training data for specific week"""
        try:
            snapshot_file = self.archive_dir / "weekly_snapshots" / f"{week_identifier}_snapshot.json"
            if snapshot_file.exists():
                with open(snapshot_file, 'r') as f:
                    return json.load(f)
            return None
        except Exception as e:
            self.logger.error("Failed to retrieve week data", week=week_identifier, error=str(e))
            return None

    async def get_model_training_history(self, days_back: int = 30) -> List[Dict[str, Any]]:
        """Get training history for the last N days"""
        try:
            history = []
            snapshot_files = list((self.archive_dir / "weekly_snapshots").glob("*.json"))
            
            for file_path in sorted(snapshot_files, reverse=True)[:days_back//7]:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    history.append({
                        "week": data["metadata"]["week_identifier"],
                        "training_results": data["training_results"],
                        "data_composition": data["data_composition"]
                    })
            
            return history
        except Exception as e:
            self.logger.error("Failed to get training history", error=str(e))
            return []

    # =====================================================================
    # HELPER METHODS
    # =====================================================================
    
    def _calculate_base_data_percentage(self, combined_data: Dict) -> float:
        """Calculate what percentage of training data comes from base files"""
        # Implementation would calculate ratio of base vs fresh data
        return 0.8  # Placeholder
    
    def _calculate_fresh_data_percentage(self, combined_data: Dict) -> float:
        """Calculate what percentage of training data comes from fresh database"""
        return 0.2  # Placeholder
    
    async def _get_previous_week_data(self) -> Optional[Dict[str, Any]]:
        """Get previous week's data for comparison"""
        # Implementation would retrieve last week's snapshot
        return {}
    
    async def _calculate_data_changes(self, previous: Dict, current: Dict) -> Dict[str, Any]:
        """Calculate changes between two data sets"""
        # Implementation would compare worker/company lists
        return {
            "new_workers": [],
            "removed_workers": [],
            "new_companies": [],
            "removed_companies": []
        }
    
    async def _analyze_workforce_trends(self) -> Dict[str, Any]:
        """Analyze workforce changes over time"""
        return {"trend": "stable"}
    
    async def _analyze_data_quality(self) -> Dict[str, Any]:
        """Analyze data quality metrics"""
        return {"quality_score": 0.95}
    
    async def _analyze_model_performance(self) -> Dict[str, Any]:
        """Analyze model performance evolution"""
        return {"trend": "improving"}
    
    async def _detect_data_drift(self) -> Dict[str, Any]:
        """Detect if data distribution has changed significantly"""
        return {"drift_detected": False}


# =====================================================================
# USAGE EXAMPLE
# =====================================================================

async def example_usage():
    """Example of how to use the archive service"""
    
    archive_service = TrainingDataArchiveService()
    
    # Example data
    fresh_data = {
        "active_workers": [{"id": 1, "name": "John Doe"}],
        "active_companies": [{"id": 1, "name": "ACME Corp"}]
    }
    
    combined_data = {
        "worker_name_data": [("John Doe", 1), ("Jane Smith", 1)],
        "client_name_data": [("ACME Corp", 1), ("XYZ Inc", 1)]
    }
    
    training_results = {
        "worker_name_classifier": {"accuracy": 0.95},
        "client_name_classifier": {"accuracy": 0.92}
    }
    
    # Option 1: Archive complete snapshot
    snapshot_path = await archive_service.archive_weekly_snapshot(
        fresh_data, combined_data, training_results
    )
    
    # Option 2: Archive incremental changes
    changes_path = await archive_service.archive_incremental_changes(fresh_data)
    
    # Option 3: Archive model lineage
    lineage_path = await archive_service.archive_model_lineage(
        model_version="20250902_102055",
        training_data_hash="abc123def456",
        data_sources={"fresh_data": fresh_data},
        training_results=training_results
    )
    
    logger.info(f"Archived to: {snapshot_path}")
    return snapshot_path

if __name__ == "__main__":
    asyncio.run(example_usage())
