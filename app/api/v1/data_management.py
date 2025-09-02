from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.services.data_extraction_service import DataExtractionService

router = APIRouter()

@router.get("/active-workers")
async def active_workers(db: AsyncSession = Depends(get_db)):
    service = DataExtractionService()
    workers = await service.get_active_workers(db)
    return {"workers": workers}

@router.get("/active-companies")
async def active_companies(db: AsyncSession = Depends(get_db)):
    service = DataExtractionService()
    companies = await service.get_active_companies(db)
    return {"companies": companies}

@router.get("/training-data-summary")
async def training_data_summary(db: AsyncSession = Depends(get_db)):
    """Get a summary of unique client names and worker names for ML training"""
    service = DataExtractionService()
    summary = await service.get_training_data_summary(db)
    return summary
