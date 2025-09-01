"""
Scheduler Service for Weekly ML Updates
Integrates with your existing task scheduling system to run weekly ML updates
"""

import asyncio
import schedule
import time
from datetime import datetime, timedelta
from typing import Dict, Any
import structlog
from threading import Thread

from app.core.database import get_db_session
from app.services.data_service import DataService

logger = structlog.get_logger("app.services.scheduler")

class MLUpdateScheduler:
    """
    Scheduler service for weekly ML model updates
    """
    
    def __init__(self, azure_blob_container_name: str):
        self.data_service = DataService(azure_blob_container_name)
        self.is_running = False
        self.logger = logger
        
    def schedule_weekly_updates(self):
        """
        Schedule weekly ML updates to run every Sunday at 2 AM
        """
        # Schedule weekly updates for Sunday at 2 AM
        schedule.every().sunday.at("02:00").do(self._run_weekly_update_sync)
        
        # For testing purposes, you can also schedule it to run every hour
        # schedule.every().hour.do(self._run_weekly_update_sync)
        
        self.logger.info("Weekly ML update scheduled for every Sunday at 2:00 AM")
    
    def _run_weekly_update_sync(self):
        """
        Synchronous wrapper for the async weekly update function
        """
        try:
            asyncio.run(self._run_weekly_update_async())
        except Exception as e:
            self.logger.error(f"Failed to run weekly ML update: {e}")
    
    async def _run_weekly_update_async(self):
        """
        Async function to run the weekly ML update
        """
        try:
            self.logger.info("Starting scheduled weekly ML update...")
            
            async with get_db_session() as db:
                result = await self.data_service.update_ml_models_with_active_data(
                    db=db,
                    connection_id="weekly_scheduler"
                )
                
            self.logger.info(f"Weekly ML update completed: {result}")
            return result
            
        except Exception as e:
            self.logger.error(f"Weekly ML update failed: {e}")
            raise
    
    def start_scheduler(self):
        """
        Start the scheduler in a background thread
        """
        if self.is_running:
            self.logger.warning("Scheduler is already running")
            return
            
        self.is_running = True
        self.schedule_weekly_updates()
        
        # Run scheduler in background thread
        scheduler_thread = Thread(target=self._run_scheduler_loop, daemon=True)
        scheduler_thread.start()
        
        self.logger.info("ML Update Scheduler started successfully")
    
    def _run_scheduler_loop(self):
        """
        Main scheduler loop
        """
        while self.is_running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                self.logger.error(f"Scheduler loop error: {e}")
                time.sleep(300)  # Wait 5 minutes before retrying
    
    def stop_scheduler(self):
        """
        Stop the scheduler
        """
        self.is_running = False
        schedule.clear()
        self.logger.info("ML Update Scheduler stopped")
    
    async def trigger_manual_update(self) -> Dict[str, Any]:
        """
        Manually trigger an ML update (for testing or immediate needs)
        """
        try:
            self.logger.info("Manually triggering ML update...")
            
            async with get_db_session() as db:
                result = await self.data_service.update_ml_models_with_active_data(
                    db=db,
                    connection_id="manual_trigger"
                )
                
            self.logger.info(f"Manual ML update completed: {result}")
            return result
            
        except Exception as e:
            error_result = {
                "status": "failed",
                "message": f"Manual ML update failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
            self.logger.error(f"Manual ML update failed: {error_result}")
            return error_result

# Global scheduler instance
ml_scheduler: MLUpdateScheduler = None

def initialize_scheduler(azure_blob_container_name: str):
    """
    Initialize the global ML scheduler
    """
    global ml_scheduler
    ml_scheduler = MLUpdateScheduler(azure_blob_container_name)
    ml_scheduler.start_scheduler()
    return ml_scheduler

def get_scheduler() -> MLUpdateScheduler:
    """
    Get the global scheduler instance
    """
    return ml_scheduler

# Integration with FastAPI startup
async def startup_scheduler(azure_blob_container_name: str):
    """
    Function to call during FastAPI app startup
    """
    try:
        scheduler = initialize_scheduler(azure_blob_container_name)
        logger.info("ML Update Scheduler initialized during startup")
        return scheduler
    except Exception as e:
        logger.error(f"Failed to initialize scheduler during startup: {e}")
        raise

# Integration with FastAPI shutdown
async def shutdown_scheduler():
    """
    Function to call during FastAPI app shutdown
    """
    try:
        global ml_scheduler
        if ml_scheduler:
            ml_scheduler.stop_scheduler()
            logger.info("ML Update Scheduler stopped during shutdown")
    except Exception as e:
        logger.error(f"Failed to stop scheduler during shutdown: {e}")
