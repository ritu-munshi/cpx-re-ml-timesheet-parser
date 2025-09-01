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
- Training script: `train_models_docker.py` (located in the container, uses `ml_models` and `ml_feedback` folders).
- You can add new feedback data to `ml_feedback/` and new training data to `ml_models/`.
- The service will automatically pick up new data and retrain the models.

## How to Teach the Model

1. **Add feedback or new training samples:**
	- Place feedback files (e.g., corrected timesheet samples) in `ml_feedback/`.
	- Place new training data in `ml_models/`.
2. **Wait for the next training cycle:**
	- The service retrains every hour automatically.
	- You can also manually trigger training by running the training script inside the container:
	  ```bash
	  docker exec ml-trainer python train_models_docker.py --model-dir ml_models --feedback-dir ml_feedback --quiet
	  ```

## Stopping the Services

```bash
docker-compose down
```

---
For more details, see the documentation or ask for specific usage examples.
# cpx-re-ml-timesheet-parser
Repo for training ml data according to hours and names
