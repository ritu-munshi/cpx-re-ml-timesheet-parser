from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.services.ml_training_service import MLTrainingService
from app.services.weekly_ml_update_service import WeeklyMLUpdateService
from typing import Dict, Any

router = APIRouter()

@router.post("/update-models")
async def update_models(db: AsyncSession = Depends(get_db)):
    service = MLTrainingService()
    await service.train_models(db)
    return {"status": "training started"}

@router.post("/weekly-update")
async def trigger_weekly_update(background_tasks: BackgroundTasks):
    """Trigger a weekly ML model update with fresh database data"""
    service = WeeklyMLUpdateService()
    
    # Run the update in background
    background_tasks.add_task(service.run_weekly_update)
    
    return {
        "status": "weekly_update_started",
        "message": "Weekly ML model update has been triggered in the background",
        "update_type": "binary_confidence_models"
    }

@router.post("/weekly-update-sync")
async def run_weekly_update_sync() -> Dict[str, Any]:
    """Run weekly ML model update synchronously (for testing/manual runs)"""
    service = WeeklyMLUpdateService()
    result = await service.run_weekly_update()
    return result

@router.get("/status")
async def training_status():
    # Return training status
    return {"status": "idle"}

@router.get("/weekly-status")
async def weekly_update_status():
    """Get status of weekly update system"""
    import os
    from pathlib import Path
    
    model_dir = Path("ml_models")
    
    # Check if models exist
    model_files = [
        "worker_name_classifier.pkl",
        "hours_classifier.pkl", 
        "date_classifier.pkl",
        "client_name_classifier.pkl",
        "vectorizer.pkl"
    ]
    
    model_status = {}
    for model_file in model_files:
        model_path = model_dir / model_file
        if model_path.exists():
            stat = model_path.stat()
            model_status[model_file] = {
                "exists": True,
                "size_kb": round(stat.st_size / 1024, 2),
                "last_modified": stat.st_mtime
            }
        else:
            model_status[model_file] = {"exists": False}
    
    # Check metadata
    metadata_path = model_dir / "metadata.json"
    metadata_info = None
    if metadata_path.exists():
        import json
        try:
            with open(metadata_path, 'r') as f:
                metadata_info = json.load(f)
        except:
            metadata_info = {"error": "Could not read metadata"}
    
    return {
        "system_status": "active",
        "models": model_status,
        "metadata": metadata_info,
        "weekly_update_available": True
    }
