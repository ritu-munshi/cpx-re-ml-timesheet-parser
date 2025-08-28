from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.services.ml_training_service import MLTrainingService

router = APIRouter()

@router.post("/update-models")
async def update_models(db: AsyncSession = Depends(get_db)):
    service = MLTrainingService()
    await service.train_models(db)
    return {"status": "training started"}

@router.get("/status")
async def training_status():
    # Return training status
    return {"status": "idle"}
