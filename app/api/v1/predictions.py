from fastapi import APIRouter, Query
from app.services.binary_confidence_service import BinaryConfidencePredictionService
from app.schemas.predictions import PredictionRequest, PredictionResponse
from typing import Dict, Any

router = APIRouter()

# Initialize the binary confidence prediction service
prediction_service = BinaryConfidencePredictionService()

@router.post("/parse-timesheet", response_model=Dict[str, Any])
async def parse_timesheet(request: PredictionRequest):
    """Parse timesheet text and extract structured information using binary confidence ML-guided extraction."""
    result = prediction_service.parse_timesheet(request.text)
    return {"parsed_data": result, "status": "success"}

@router.get("/parse-timesheet-simple")
async def parse_timesheet_simple(text: str = Query(..., description="Raw timesheet text")):
    """Simple GET endpoint for testing timesheet parsing without JSON escaping issues."""
    result = prediction_service.predict_timesheet(text)
    return {"parsed_data": result, "status": "success"}
