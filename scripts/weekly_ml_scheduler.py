#!/usr/bin/env python3
"""
Weekly ML Update Scheduler Startup Script
Runs the weekly ML model update scheduler as a background service
"""

import asyncio
import sys
import signal
import logging
from pathlib import Path

# Add app directory to path
sys.path.append('/app')

from app.services.weekly_ml_update_service import WeeklyMLUpdateService
import structlog

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = structlog.get_logger("weekly_ml_scheduler")

class WeeklyMLScheduler:
    """Standalone scheduler for weekly ML updates"""
    
    def __init__(self):
        self.service = WeeklyMLUpdateService()
        self.running = False
        
    async def start(self):
        """Start the weekly ML update scheduler"""
        self.running = True
        logger.info("Starting Weekly ML Update Scheduler")
        
        try:
            await self.service.schedule_weekly_updates()
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, shutting down...")
            self.running = False
        except Exception as e:
            logger.error("Scheduler error", error=str(e))
            raise
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        logger.info("Weekly ML Update Scheduler stopped")

# Global scheduler instance
scheduler = WeeklyMLScheduler()

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down scheduler...")
    scheduler.stop()
    sys.exit(0)

async def main():
    """Main entry point"""
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("Weekly ML Update Scheduler starting up...")
    
    try:
        await scheduler.start()
    except Exception as e:
        logger.error("Scheduler failed", error=str(e))
        sys.exit(1)

if __name__ == "__main__":
    # Check if this is a one-time run or continuous scheduler
    if len(sys.argv) > 1 and sys.argv[1] == "--run-once":
        # Run update once and exit
        async def run_once():
            service = WeeklyMLUpdateService()
            result = await service.run_weekly_update()
            print("Weekly update completed:")
            print(result)
        
        asyncio.run(run_once())
    else:
        # Run continuous scheduler
        asyncio.run(main())
