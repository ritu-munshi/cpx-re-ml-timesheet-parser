# Training Guide

## Current System: Binary Confidence Scoring (No Training Required)

**Important**: The current working system uses **existing trained models for confidence scoring only**. No retraining is required for the production system.

## Working System Overview

### **Current Architecture (Recommended)**
- **File**: `app/services/binary_confidence_service.py` (316 lines)
- **Approach**: Uses existing ML models as confidence scorers
- **Models Used**: `worker_name_classifier.pkl`, `hours_classifier.pkl`, `date_classifier.pkl`, `client_name_classifier.pkl`, `vectorizer.pkl`
- **Status**: ✅ **Working perfectly** - correctly extracts "Branch, Jordan" from Fieldglass timesheets

### **How It Works**
1. **Text Input** → **ML Confidence Scores** (0.76-0.91 range)
2. **Confidence Scores** → **Strategy Selection** (High/Medium/Low confidence patterns)
3. **Strategy Selection** → **Appropriate Regex Patterns** → **Accurate Results**

## Training (Only if needed for new models)

### **Docker-Based Training (Recommended)**
```bash
# Use existing working training script
python ml_training/train_models_docker.py
```

### **What Gets Trained**
- Binary classifiers for confidence scoring
- TfidfVectorizer for text features
- Models: LogisticRegression, RandomForest

### **Training Data Sources**
```python
# All these files are actively used
data/worker_name_data.py     # Worker name patterns
data/hours_data.py          # Hours extraction patterns  
data/date_data.py           # Date/period patterns
data/client_name_data.py    # Client/job posting patterns
```

## Deprecated Training Approaches ❌

### **Do NOT Use These Files (Legacy)**
- `ml_training/simple_ml_trainer.py` - Old approach
- `ml_training/simple_ml_trainer_clean.py` - Complex multiclass (unused)
- `ml_training/trainer.py` - Old infrastructure
- `ml_training/binary_confidence_trainer.py` - Created but not used in production
- `app/services/advanced_prediction_service.py` - 753 lines, replaced by binary confidence

## Performance Validation

### **Success Metrics (Current System)**
```json
{
  "worker_info": {
    "name": "Branch, Jordan",         // ✅ Correct extraction
    "id": "ALUSWK00003935"
  },
  "total_hours": 40.0,               // ✅ Correct calculation  
  "confidence_scores": {
    "worker_name_classifier": 0.76,   // ✅ High confidence
    "hours_classifier": 0.82,
    "date_classifier": 0.91
  }
}
```

### **Validation Commands**
```bash
# Test the working system
curl -X POST http://localhost:8000/api/v1/predictions/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "your_timesheet_text"}'
```

## Troubleshooting

### **If Models Not Found**
```bash
# Ensure models exist
ls ml_models/
# Should show: worker_name_classifier.pkl, hours_classifier.pkl, etc.
```

### **If Low Accuracy**
1. **Don't retrain** - the current system works
2. **Check input text** format
3. **Verify confidence thresholds** in binary_confidence_service.py

## Summary

✅ **Use**: `binary_confidence_service.py` (working system)
❌ **Don't Use**: Any files in the "Deprecated" section above

The current binary confidence system achieves **0.76-0.91 confidence scores** and **correctly extracts all timesheet fields** without requiring any training.
