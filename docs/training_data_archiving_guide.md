# Training Data Historical Archiving Guide

## 🎯 **Overview**

This guide covers the **Training Data Historical Archiving System** that addresses the question:

> *"When NEW2 data comes, what happens to NEW1 text data?"*

**Answer**: With archiving enabled, NEW1 data is **preserved in historical archives** while NEW2 replaces it in active training. This gives you the best of both worlds: **fresh models** + **complete data lineage**.

---

## 📊 **Current vs Proposed System**

### **❌ Before (In-Memory Only)**
```mermaid
graph LR
    A[Week 1: NEW1 Data] --> B[Training]
    B --> C[Week 2: NEW2 Data]
    C --> D[Training]
    D --> E[Week 3: NEW3 Data]
    
    style A fill:#ffcccc
    style C fill:#ffcccc
    style E fill:#ccffcc
    
    note1[NEW1 & NEW2 Lost]
    note2[Only NEW3 Available]
```

### **✅ After (With Archiving)**
```mermaid
graph TB
    A[Week 1: NEW1 Data] --> B[Training + Archive]
    B --> C[Week 2: NEW2 Data]
    C --> D[Training + Archive]
    D --> E[Week 3: NEW3 Data]
    E --> F[Training + Archive]
    
    B --> G[Archive: NEW1]
    D --> H[Archive: NEW2]
    F --> I[Archive: NEW3]
    
    G --> J[Historical Analytics]
    H --> J
    I --> J
    
    style A fill:#ccffcc
    style C fill:#ccffcc
    style E fill:#ccffcc
    style G fill:#cceeff
    style H fill:#cceeff
    style I fill:#cceeff
```

---

## 🏗️ **Archive Structure**

### **Directory Layout**
```
training_data_archive/
├── weekly_snapshots/           # Complete data snapshots
│   ├── 2025_W35_snapshot.json
│   ├── 2025_W36_snapshot.json
│   └── 2025_W37_snapshot.json
├── incremental_data/          # Week-to-week changes
│   ├── 2025_W35_changes.json
│   ├── 2025_W36_changes.json
│   └── 2025_W37_changes.json
├── model_lineage/             # Data → Model mapping
│   ├── model_20250902_102055_lineage.json
│   └── model_weekly_2025_W35_lineage.json
└── analytics/                 # Trend analysis
    ├── analytics_202509.json
    └── workforce_trends.json
```

### **Data Content Examples**

#### **Weekly Snapshot** (`2025_W35_snapshot.json`)
```json
{
  "metadata": {
    "archive_date": "2025-09-02T10:30:00",
    "week_identifier": "2025_W35",
    "archive_type": "weekly_snapshot"
  },
  "fresh_database_data": {
    "active_workers": [
      {"id": 1, "full_name": "John Doe", "last_first_format": "Doe, John"},
      {"id": 2, "full_name": "Jane Smith", "last_first_format": "Smith, Jane"}
    ],
    "active_companies": [
      {"id": 1, "client_name": "ACME Corp"},
      {"id": 2, "client_name": "XYZ Industries"}
    ],
    "worker_count": 2,
    "company_count": 2
  },
  "combined_training_data": {
    "worker_name_samples": 8245,
    "client_name_samples": 2103,
    "hours_samples": 1876,
    "date_samples": 2234
  },
  "training_results": {
    "worker_name_classifier": {
      "train_accuracy": 0.96,
      "test_accuracy": 0.94,
      "training_samples": 8245
    },
    "client_name_classifier": {
      "train_accuracy": 0.93,
      "test_accuracy": 0.91,
      "training_samples": 2103
    }
  }
}
```

#### **Incremental Changes** (`2025_W36_changes.json`)
```json
{
  "metadata": {
    "archive_date": "2025-09-09T10:30:00",
    "week_identifier": "2025_W36",
    "archive_type": "incremental_changes",
    "previous_week": "2025_W35"
  },
  "changes": {
    "new_workers": [
      {"id": 3, "full_name": "Bob Johnson", "last_first_format": "Johnson, Bob"}
    ],
    "removed_workers": [],
    "new_companies": [
      {"id": 3, "client_name": "Tech Solutions LLC"}
    ],
    "removed_companies": [
      {"id": 2, "client_name": "XYZ Industries"}
    ]
  },
  "current_fresh_data": {
    "worker_count": 3,
    "company_count": 2
  }
}
```

---

## 🔧 **Implementation Options**

### **Option 1: Full Archiving (Recommended)**
```python
# Enable all archiving features
service = WeeklyMLUpdateService(enable_archiving=True)
```

**Stores**: Weekly snapshots + incremental changes + model lineage + analytics

**Pros**: Complete audit trail, full reproducibility, trend analysis
**Cons**: Larger storage requirements, slightly slower updates

### **Option 2: Minimal Archiving**
```python
# Configure selective archiving
from app.config.archive_config import ArchiveConfig

config = ArchiveConfig(
    enabled=True,
    enable_weekly_snapshots=True,
    enable_incremental_changes=False,  # Skip incremental
    enable_model_lineage=False,        # Skip lineage
    enable_analytics=False             # Skip analytics
)
```

**Stores**: Only weekly snapshots
**Pros**: Minimal storage, fast updates
**Cons**: Limited historical insights

### **Option 3: No Archiving (Current Behavior)**
```python
# Disable archiving entirely
service = WeeklyMLUpdateService(enable_archiving=False)
```

**Stores**: Nothing (current in-memory behavior)
**Pros**: Fastest, no storage overhead
**Cons**: No historical data, no audit trail

---

## 📝 **Configuration**

### **Environment Variables**
```bash
# Enable/disable archiving
ARCHIVE_ENABLED=true

# Archive types
ARCHIVE_WEEKLY_SNAPSHOTS=true
ARCHIVE_INCREMENTAL=true
ARCHIVE_MODEL_LINEAGE=true
ARCHIVE_ANALYTICS=false

# Storage settings
ARCHIVE_BASE_DIR=training_data_archive
ARCHIVE_MAX_SIZE_MB=1000
ARCHIVE_RETENTION_DAYS=365

# Performance
ARCHIVE_COMPRESS=true
ARCHIVE_ASYNC=true
ARCHIVE_CONTINUE_ON_FAILURE=true
```

### **Docker Compose Integration**
```yaml
services:
  ml-app:
    environment:
      - ARCHIVE_ENABLED=true
      - ARCHIVE_BASE_DIR=/app/training_data_archive
      - ARCHIVE_RETENTION_DAYS=365
    volumes:
      - ./training_data_archive:/app/training_data_archive
```

---

## 🛠️ **Usage Examples**

### **1. View Available Archives**
```bash
python scripts/manage_training_archives.py list --type snapshots
```
Output:
```
📁 Available Training Data Archives (snapshots)
========================================

🗂️  Weekly Snapshots:
  2025_W35     |   45.2 KB | 2025_W35_snapshot.json
  2025_W36     |   48.1 KB | 2025_W36_snapshot.json
  2025_W37     |   51.3 KB | 2025_W37_snapshot.json
```

### **2. Compare Two Weeks**
```bash
python scripts/manage_training_archives.py compare --week1 2025_W35 --week2 2025_W36
```
Output:
```
⚖️  Comparing Weeks: 2025_W35 vs 2025_W36
===========================================

Active Workers:   15 → 18 (+3)
Active Companies:  8 →  9 (+1)

🎯 Model Performance Changes:
  worker_name_classifier   | 0.960 → 0.962 (+0.002)
  client_name_classifier   | 0.930 → 0.934 (+0.004)
```

### **3. View Archive Details**
```bash
python scripts/manage_training_archives.py view --week 2025_W35
```

### **4. Generate Analytics**
```bash
python scripts/manage_training_archives.py analytics
```

---

## 🔍 **Data Flow with Archiving**

### **Weekly Update Process**
```mermaid
sequenceDiagram
    participant WU as Weekly Update Service
    participant DB as Database
    participant AS as Archive Service
    participant FS as File System
    
    WU->>DB: Extract fresh worker/company data
    WU->>WU: Combine with base training data
    WU->>WU: Train updated models
    WU->>WU: Deploy new models
    
    WU->>AS: Archive weekly snapshot
    AS->>FS: Save complete data snapshot
    
    WU->>AS: Archive incremental changes
    AS->>FS: Save week-to-week differences
    
    WU->>AS: Archive model lineage
    AS->>FS: Save data→model mapping
    
    Note over WU,FS: NEW1 data preserved in archives
    Note over WU,FS: NEW2 data becomes active training data
```

### **Data Lifecycle**
```mermaid
graph TD
    A[NEW1: Week 35 Data] --> B[Active Training]
    B --> C[Model v35]
    A --> D[Archive Snapshot 35]
    
    E[NEW2: Week 36 Data] --> F[Active Training]
    F --> G[Model v36]
    E --> H[Archive Snapshot 36]
    E --> I[Archive Changes 35→36]
    
    J[NEW3: Week 37 Data] --> K[Active Training]
    K --> L[Model v37]
    J --> M[Archive Snapshot 37]
    J --> N[Archive Changes 36→37]
    
    D --> O[Historical Analytics]
    H --> O
    M --> O
    
    style A fill:#ffcccc
    style E fill:#ccffcc
    style J fill:#ccffcc
    style D fill:#cceeff
    style H fill:#cceeff
    style M fill:#cceeff
```

---

## 📈 **Benefits of Historical Archiving**

### **1. Data Governance**
- **Audit Trail**: Track exactly what data was used for each model version
- **Compliance**: Meet regulatory requirements for data lineage
- **Reproducibility**: Recreate any historical model with exact data

### **2. Model Debugging**
- **Performance Drops**: Identify when and why model accuracy decreased
- **Data Quality Issues**: Detect corrupted or unusual training data
- **Rollback Capability**: Revert to previous model versions with their data

### **3. Business Intelligence**
- **Workforce Trends**: Analyze hiring/termination patterns over time
- **Seasonal Patterns**: Understand cyclical changes in workforce composition
- **Client Portfolio Evolution**: Track changes in company relationships

### **4. ML Operations**
- **A/B Testing**: Compare model performance across different time periods
- **Data Drift Detection**: Identify when fresh data differs significantly from historical patterns
- **Incremental Learning**: Build models that incorporate historical knowledge

---

## ⚡ **Performance Considerations**

### **Storage Requirements**
- **Weekly Snapshot**: ~50KB per week (depends on workforce size)
- **Incremental Changes**: ~5-10KB per week
- **Model Lineage**: ~2-5KB per week
- **Annual Storage**: ~3-5MB per year for typical workforce

### **Update Performance Impact**
- **With Archiving**: +10-30 seconds per weekly update
- **Async Archiving**: Minimal impact (archiving happens in background)
- **Failure Handling**: Updates continue even if archiving fails

### **Optimization Options**
```python
# Lightweight archiving
config = ArchiveConfig(
    enable_weekly_snapshots=True,
    enable_incremental_changes=False,
    enable_analytics=False,
    async_archiving=True
)

# High-performance archiving  
config = ArchiveConfig(
    compress_archives=True,
    async_archiving=True,
    continue_on_archive_failure=True
)
```

---

## 🚀 **Migration Plan**

### **Phase 1: Enable Basic Archiving**
```bash
# Update environment
export ARCHIVE_ENABLED=true
export ARCHIVE_WEEKLY_SNAPSHOTS=true

# Restart service
docker compose restart ml-app
```

### **Phase 2: Add Incremental Tracking**
```bash
export ARCHIVE_INCREMENTAL=true
docker compose restart ml-app
```

### **Phase 3: Full Analytics** 
```bash
export ARCHIVE_MODEL_LINEAGE=true
export ARCHIVE_ANALYTICS=true
docker compose restart ml-app
```

### **Phase 4: Historical Analysis**
```bash
# Generate insights from accumulated data
python scripts/manage_training_archives.py analytics
```

---

## ❓ **FAQ**

### **Q: Will archiving slow down weekly updates?**
A: Minimal impact with async archiving (~10-30 seconds added). Updates continue even if archiving fails.

### **Q: How much storage will this use?**
A: ~3-5MB per year for typical workforce. Configurable retention and compression available.

### **Q: Can I disable archiving later?**
A: Yes, set `ARCHIVE_ENABLED=false`. Existing archives remain available for analysis.

### **Q: What happens if archiving fails?**
A: Weekly updates continue normally. Archive failures are logged but don't stop training.

### **Q: Can I recreate old models from archives?**
A: Yes, with model lineage enabled, you can reproduce any historical model with its exact training data.

### **Q: How does this solve the NEW1→NEW2 data loss issue?**
A: NEW1 data is preserved in weekly snapshots. NEW2 replaces NEW1 in active training but doesn't delete historical records.

---

## 🎯 **Recommendation**

**YES, implement historical archiving** because:

1. **Solves the core problem**: NEW1 data is preserved when NEW2 arrives
2. **Minimal overhead**: ~50KB storage per week, <30 seconds processing time
3. **Huge benefits**: Audit trail, debugging, compliance, analytics
4. **Configurable**: Can start minimal and expand as needed
5. **Backward compatible**: Doesn't change existing training logic

**Suggested starting configuration**:
```bash
ARCHIVE_ENABLED=true
ARCHIVE_WEEKLY_SNAPSHOTS=true
ARCHIVE_INCREMENTAL=true
ARCHIVE_MODEL_LINEAGE=false  # Add later
ARCHIVE_ANALYTICS=false      # Add later
```

This gives you **complete data preservation** with **minimal performance impact**.
