#!/usr/bin/env python3
"""
Test script to demonstrate training data archiving functionality
Shows how NEW1 data is preserved when NEW2 data arrives
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime

# Add app to path
sys.path.append('/app')

from app.services.training_data_archive_service import TrainingDataArchiveService

async def demonstrate_archiving():
    """
    Demonstrate how archiving solves the NEW1 → NEW2 data preservation problem
    """
    print("🧪 Training Data Archiving Demonstration")
    print("=" * 60)
    print("Problem: What happens to NEW1 data when NEW2 data arrives?")
    print("Solution: Historical archiving preserves all data versions")
    print()
    
    # Initialize archive service
    archive_service = TrainingDataArchiveService("demo_archive")
    
    # =========================================================================
    # WEEK 1: NEW1 Data Arrives
    # =========================================================================
    print("📅 WEEK 1 (2025_W35): NEW1 Data Arrives")
    print("-" * 40)
    
    new1_fresh_data = {
        "active_workers": [
            {"id": 1, "full_name": "John Doe", "last_first_format": "Doe, John"},
            {"id": 2, "full_name": "Jane Smith", "last_first_format": "Smith, Jane"},
            {"id": 3, "full_name": "Bob Wilson", "last_first_format": "Wilson, Bob"}
        ],
        "active_companies": [
            {"id": 1, "client_name": "ACME Corporation"},
            {"id": 2, "client_name": "Tech Solutions Inc"}
        ]
    }
    
    new1_combined_data = {
        "worker_name_data": [("John Doe", 1), ("Jane Smith", 1), ("Bob Wilson", 1)] + [("Base Worker", 1)] * 8000,
        "client_name_data": [("ACME Corporation", 1), ("Tech Solutions Inc", 1)] + [("Base Client", 1)] * 2000
    }
    
    new1_training_results = {
        "worker_name_classifier": {"train_accuracy": 0.94, "test_accuracy": 0.92},
        "client_name_classifier": {"train_accuracy": 0.91, "test_accuracy": 0.89}
    }
    
    # Archive NEW1 data
    week1_snapshot = await archive_service.archive_weekly_snapshot(
        new1_fresh_data, new1_combined_data, new1_training_results, "2025_W35"
    )
    
    print(f"✅ NEW1 data archived to: {Path(week1_snapshot).name}")
    print(f"   Workers: {len(new1_fresh_data['active_workers'])}")
    print(f"   Companies: {len(new1_fresh_data['active_companies'])}")
    print(f"   Worker Model Accuracy: {new1_training_results['worker_name_classifier']['train_accuracy']:.3f}")
    print()
    
    # =========================================================================
    # WEEK 2: NEW2 Data Arrives (Replaces NEW1 in memory)
    # =========================================================================
    print("📅 WEEK 2 (2025_W36): NEW2 Data Arrives")
    print("-" * 40)
    print("⚠️  In old system: NEW1 data would be LOST")
    print("✅ With archiving: NEW1 data is PRESERVED")
    print()
    
    new2_fresh_data = {
        "active_workers": [
            {"id": 1, "full_name": "John Doe", "last_first_format": "Doe, John"},
            {"id": 4, "full_name": "Alice Johnson", "last_first_format": "Johnson, Alice"},  # NEW
            {"id": 5, "full_name": "Mike Brown", "last_first_format": "Brown, Mike"}         # NEW
            # Note: Jane Smith and Bob Wilson no longer active
        ],
        "active_companies": [
            {"id": 1, "client_name": "ACME Corporation"},
            {"id": 3, "client_name": "Global Industries LLC"}  # NEW company
            # Note: Tech Solutions Inc no longer active
        ]
    }
    
    new2_combined_data = {
        "worker_name_data": [("John Doe", 1), ("Alice Johnson", 1), ("Mike Brown", 1)] + [("Base Worker", 1)] * 8000,
        "client_name_data": [("ACME Corporation", 1), ("Global Industries LLC", 1)] + [("Base Client", 1)] * 2000
    }
    
    new2_training_results = {
        "worker_name_classifier": {"train_accuracy": 0.96, "test_accuracy": 0.94},
        "client_name_classifier": {"train_accuracy": 0.93, "test_accuracy": 0.91}
    }
    
    # Archive NEW2 data
    week2_snapshot = await archive_service.archive_weekly_snapshot(
        new2_fresh_data, new2_combined_data, new2_training_results, "2025_W36"
    )
    
    # Archive incremental changes
    week2_changes = await archive_service.archive_incremental_changes(
        new2_fresh_data, "2025_W36"
    )
    
    print(f"✅ NEW2 data archived to: {Path(week2_snapshot).name}")
    print(f"   Workers: {len(new2_fresh_data['active_workers'])}")
    print(f"   Companies: {len(new2_fresh_data['active_companies'])}")
    print(f"   Worker Model Accuracy: {new2_training_results['worker_name_classifier']['train_accuracy']:.3f}")
    print()
    
    # =========================================================================
    # DEMONSTRATE DATA RETRIEVAL
    # =========================================================================
    print("🔍 HISTORICAL DATA RETRIEVAL")
    print("-" * 40)
    
    # Retrieve NEW1 data (should still be available)
    week1_archived_data = await archive_service.get_training_data_for_week("2025_W35")
    week2_archived_data = await archive_service.get_training_data_for_week("2025_W36")
    
    if week1_archived_data and week2_archived_data:
        print("✅ Both NEW1 and NEW2 data successfully retrieved from archives!")
        print()
        
        # Show the differences
        week1_workers = week1_archived_data["fresh_database_data"]["active_workers"]
        week2_workers = week2_archived_data["fresh_database_data"]["active_workers"]
        
        week1_worker_names = {w["full_name"] for w in week1_workers}
        week2_worker_names = {w["full_name"] for w in week2_workers}
        
        print("👥 Worker Changes:")
        print(f"   Week 1 Workers: {', '.join(week1_worker_names)}")
        print(f"   Week 2 Workers: {', '.join(week2_worker_names)}")
        print(f"   Removed: {', '.join(week1_worker_names - week2_worker_names)}")
        print(f"   Added: {', '.join(week2_worker_names - week1_worker_names)}")
        print()
        
        # Show model performance evolution
        week1_accuracy = week1_archived_data["training_results"]["worker_name_classifier"]["train_accuracy"]
        week2_accuracy = week2_archived_data["training_results"]["worker_name_classifier"]["train_accuracy"]
        accuracy_change = week2_accuracy - week1_accuracy
        
        print("📈 Model Performance Evolution:")
        print(f"   Week 1 Accuracy: {week1_accuracy:.3f}")
        print(f"   Week 2 Accuracy: {week2_accuracy:.3f}")
        print(f"   Change: {accuracy_change:+.3f}")
        print()
    
    # =========================================================================
    # SHOW ARCHIVE STRUCTURE
    # =========================================================================
    print("📁 ARCHIVE STRUCTURE")
    print("-" * 40)
    
    archive_dir = Path("demo_archive")
    if archive_dir.exists():
        for subdir in ["weekly_snapshots", "incremental_data", "model_lineage"]:
            subdir_path = archive_dir / subdir
            if subdir_path.exists():
                files = list(subdir_path.glob("*.json"))
                print(f"📂 {subdir}/")
                for file_path in sorted(files):
                    size_kb = file_path.stat().st_size / 1024
                    print(f"   📄 {file_path.name} ({size_kb:.1f} KB)")
        print()
    
    # =========================================================================
    # CONCLUSION
    # =========================================================================
    print("🎯 CONCLUSION")
    print("-" * 40)
    print("✅ Problem SOLVED: NEW1 data is NOT lost when NEW2 arrives")
    print("✅ Historical Audit Trail: Complete data lineage preserved")
    print("✅ Performance Tracking: Model evolution over time")
    print("✅ Compliance Ready: Full reproducibility of any model version")
    print()
    print("💡 Benefits:")
    print("   • Debug model performance issues")
    print("   • Analyze workforce evolution trends")
    print("   • Meet regulatory compliance requirements")
    print("   • Reproduce any historical model exactly")
    print()
    print("🔧 Implementation: Add ARCHIVE_ENABLED=true to environment")

async def main():
    try:
        await demonstrate_archiving()
        print("\n✅ Demo completed successfully!")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
