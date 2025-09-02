# ML Timesheet Parser - Training & Usage

## Running the ML Trainer Service

1. **Ensure Docker and Docker Compose are installed.**
2. **Set environment variables:**
	- Copy `.env.example` to `.env` and fill in required values (DB credentials, secrets, etc).
3. **Start SQL Server (if not already running):**
	```bash
	docker-compose up sqlserver
	```
4. **Start the ML Trainer service:**
	```bash
	docker-compose --profile ml-training up ml-trainer
	```
	This will build and run the ML trainer container, exposing ports 8000 (API) and 9090 (metrics).

## How Training Works

- The ML trainer service runs a loop that retrains models every hour using feedback and training data.
- **Weekly Updates**: The service also performs weekly updates with fresh database data (active workers/companies).
- Training script: `train_models_docker.py` (located in the container, uses `ml_models` and `ml_feedback` folders).
- You can add new feedback data to `ml_feedback/` and new training data to `ml_models/`.
- The service will automatically pick up new data and retrain the models.

## Historical Data Archiving

**NEW FEATURE**: Training data is now archived to preserve historical information.

- **Problem Solved**: When NEW2 data arrives, NEW1 data is preserved in archives (not lost)
- **Archive Location**: `training_data_archive/` directory
- **Configuration**: Set `ARCHIVE_ENABLED=true` in environment variables
- **Management**: Use `python scripts/manage_training_archives.py` for archive operations

For complete details, see [Training Data Archiving Guide](docs/training_data_archiving_guide.md).

## How to Teach the Model

1. **Add feedback or new training samples:**
	- Place feedback files (e.g., corrected timesheet samples) in `ml_feedback/`.
	- Place new training data in `ml_models/`.
2. **Wait for the next training cycle:**
	- The service retrains every hour automatically.
	- Weekly updates happen automatically via scheduler.
	- You can also manually trigger training by running the training script inside the container:
	  ```bash
	  docker exec ml-trainer python train_models_docker.py --model-dir ml_models --feedback-dir ml_feedback --quiet
	  ```

## API Endpoints

- **Weekly Updates**: `POST /api/v1/training/weekly-update` - Trigger weekly model update
- **Training Status**: `GET /api/v1/training/status` - Check training status
- **Weekly Status**: `GET /api/v1/training/weekly-status` - Check weekly update system
- **Data Management**: `GET /api/v1/data/active-workers` - View active workers
- **Data Management**: `GET /api/v1/data/active-companies` - View active companies

## Stopping the Services

```bash
docker-compose down
```

---
For more details, see the documentation:
- [Training Data Archiving Guide](docs/training_data_archiving_guide.md)
- [Weekly ML Update Guide](docs/weekly_ml_update_guide.md)
- [API Reference](docs/api_reference.md)

# cpx-re-ml-timesheet-parser
Repo for training ml data according to hours and names
