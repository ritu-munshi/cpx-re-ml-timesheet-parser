from fastapi import APIRouter
from app.services.prediction_service import PredictionService

router = APIRouter()

@router.post("/parse-timesheet")
async def parse_timesheet(text: str):
    service = PredictionService()
    result = service.predict_timesheet(text)
    return {"result": result}
