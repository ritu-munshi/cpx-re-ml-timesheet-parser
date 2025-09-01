from pydantic import BaseModel
from typing import Dict, Any, List, Optional

class PredictionRequest(BaseModel):
    text: str

class WorkerInfo(BaseModel):
    name: Optional[str] = None
    id: Optional[str] = None

class Period(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None

class DailyEntry(BaseModel):
    date: str
    day: str
    hours: float

class JobPosting(BaseModel):
    job_posting: Optional[str] = None
    site: Optional[str] = None

class Rates(BaseModel):
    pay_rate: Optional[float] = None
    bill_rate: Optional[float] = None

class PredictionResponse(BaseModel):
    worker_info: WorkerInfo
    period: Period
    daily_hours: List[DailyEntry]
    total_hours: float
    job_posting: JobPosting
    rates: Rates
    raw_text: str
