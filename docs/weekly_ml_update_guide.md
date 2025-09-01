# Weekly ML Update System Guide

## 🔄 **Overview**

The Weekly ML Update System automatically refreshes your binary confidence ML models with fresh data from your database every week. This ensures your models stay current with active workers and companies.

## 🏗️ **System Architecture**

```
Database (Active Workers/Companies) 
         ↓
Weekly ML Update Service
         ↓
Fresh Training Data Generation
         ↓  
Combined Training Data (Base + Fresh)
         ↓
Updated Binary Confidence Models
         ↓
Automatic Model Deployment
```

## 🚀 **How to Use**

### **Option 1: Automatic Weekly Scheduler**

Start the weekly update service that runs every Sunday at 2 AM:

```bash
# Start with weekly updater profile
docker-compose --profile weekly-updater up -d

# Check logs
docker logs weekly-ml-updater -f
```

### **Option 2: Manual API Trigger**

Trigger updates manually via API:

```bash
# Background update (non-blocking)
curl -X POST http://localhost:8000/api/v1/training/weekly-update

# Synchronous update (wait for completion)
curl -X POST http://localhost:8000/api/v1/training/weekly-update-sync

# Check status
curl http://localhost:8000/api/v1/training/weekly-status
```

### **Option 3: Direct Script Execution**

Run updates directly:

```bash
# One-time update
python scripts/weekly_ml_scheduler.py --run-once

# Continuous scheduler
python scripts/weekly_ml_scheduler.py
```

## 📊 **What Gets Updated**

### **Models Updated**
- `worker_name_classifier.pkl` - Enhanced with current active workers
- `client_name_classifier.pkl` - Enhanced with current active companies  
- `hours_classifier.pkl` - Refreshed training
- `date_classifier.pkl` - Refreshed training
- `vectorizer.pkl` - Updated with new vocabulary

### **Data Sources**
1. **Base Training Data**: Static data from `data/*_data.py` files
2. **Fresh Database Data**: 
   - Active workers from `vw_project_min` table
   - Active companies with project counts
   - Generated in multiple formats for robust training

### **Training Data Enhancement**

For each active worker, generates training samples like:
```python
# Worker: "John Smith"
"John Smith" (label=1)
"Smith, John" (label=1)  
"Worker\nSmith, John" (label=1)
"Employee: John Smith" (label=1)
"John Smith(EMP123)" (label=1)  # If VMS ref available
```

For each active company, generates:
```python
# Company: "ABC Corporation"
"ABC Corporation" (label=1)
"Client: ABC Corporation" (label=1)
"Job Posting ABC Corporation" (label=1)
"Working at ABC Corporation" (label=1)
```

## 🔧 **Configuration**

### **Environment Variables**
```bash
# Database connection (required)
DB_USER=sa
DB_PASSWORD=your_password
DB_HOST=sqlserver
DB_NAME=dCPX_LanceSoft

# Model directory (optional)
ML_MODEL_DIR=/app/ml_models

# Logging level (optional)
LOG_LEVEL=INFO
```

### **Scheduling Configuration**

The scheduler runs every **Sunday at 2:00 AM** by default. To change this, modify the `schedule_weekly_updates()` method in `WeeklyMLUpdateService`.

## 📈 **Monitoring & Validation**

### **Check Update Status**
```bash
curl http://localhost:8000/api/v1/training/weekly-status
```

Response includes:
- Model file status (exists, size, last modified)
- Metadata information
- System status

### **View Update Logs**
```bash
# Docker logs
docker logs weekly-ml-updater

# Look for:
# - "Fresh training data extracted" 
# - "Training data combined"
# - "Trained worker_name_classifier"
# - "Models deployed successfully"
```

### **Validate Model Performance**

After update, test with your timesheet parsing:
```bash
curl -X POST http://localhost:8000/api/v1/predictions/parse-timesheet-simple \
  -G -d "text=Worker: Jane Doe (EMP456)..."
```

Check that confidence scores remain high (0.7+) and extraction is accurate.

## 🛡️ **Safety Features**

### **Automatic Backups**
- Old models backed up before deployment
- Backup directory: `ml_models/backup_YYYYMMDD_HHMMSS/`
- Can rollback if issues occur

### **Training Validation**
- Models tested on held-out data before deployment
- Training accuracy logged
- Failed models not deployed

### **Gradual Enhancement**
- Combines fresh data with existing base data
- Doesn't replace base training data
- Maintains model stability

## 🔍 **Troubleshooting**

### **Common Issues**

**1. Database Connection Errors**
```bash
# Check database connectivity
docker exec weekly-ml-updater python -c "
from app.core.database import get_db_session
import asyncio
async def test(): 
    async with get_db_session() as db: 
        print('DB connection OK')
asyncio.run(test())
"
```

**2. No Active Workers Found**
- Check `vw_project_min` table has data
- Verify termination dates are NULL or future dates
- Check database permissions

**3. Training Failures**
- Check logs for specific error messages
- Verify training data modules importable
- Ensure sufficient disk space for models

**4. Model Deployment Issues**
- Check file permissions on `ml_models/` directory
- Verify no processes locking model files
- Review backup directory creation

### **Manual Recovery**

If update fails, restore from backup:
```bash
# List available backups
ls ml_models/backup_*/

# Restore from specific backup
cp ml_models/backup_20250901_020000/*.pkl ml_models/
```

## 📅 **Update Schedule Examples**

### **Default Schedule**
- **Frequency**: Weekly
- **Day**: Sunday
- **Time**: 2:00 AM  
- **Duration**: ~5-15 minutes depending on data size

### **Custom Schedule**
To change schedule, modify `WeeklyMLUpdateService.schedule_weekly_updates()`:

```python
# Example: Daily at midnight
next_update = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)

# Example: Monthly on 1st at 3 AM  
next_month = now.replace(day=1, hour=3, minute=0, second=0, microsecond=0)
if next_month <= now:
    next_month = next_month.replace(month=next_month.month + 1)
```

## 🎯 **Benefits**

1. **Always Current**: Models learn new workers/companies automatically
2. **No Manual Intervention**: Runs completely automatically  
3. **Safe Updates**: Backup and validation ensure reliability
4. **Performance Monitoring**: Comprehensive logging and status APIs
5. **Flexible Triggering**: Schedule, API, or manual execution
6. **Binary Confidence Compatible**: Works with your current working system

## 🚀 **Getting Started**

1. **Start the weekly updater**:
   ```bash
   docker-compose --profile weekly-updater up -d
   ```

2. **Verify it's running**:
   ```bash
   curl http://localhost:8000/api/v1/training/weekly-status
   ```

3. **Optional: Trigger first update manually**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/training/weekly-update-sync
   ```

4. **Monitor logs**:
   ```bash
   docker logs weekly-ml-updater -f
   ```

Your binary confidence ML system will now automatically stay updated with fresh data every week! 🎉
