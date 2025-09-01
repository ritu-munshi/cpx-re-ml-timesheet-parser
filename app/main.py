from fastapi import FastAPI
from app.api.v1 import ml_training, predictions, data_management

app = FastAPI(title="CPX RE ML Timesheet Parser", version="1.0.0")

app.include_router(ml_training.router, prefix="/api/v1/training", tags=["training"])
app.include_router(predictions.router, prefix="/api/v1/predictions", tags=["predictions"])
app.include_router(data_management.router, prefix="/api/v1/data", tags=["data"])


@app.get("/health", tags=["health"])
async def health_check():
	"""Lightweight health endpoint used by Docker healthcheck."""
	return {"status": "ok"}
