#!/usr/bin/env python3
"""
Test script for Weekly ML Update Service
Tests the weekly update functionality without full scheduling
"""

import asyncio
import sys
import json
from pathlib import Path

# Add app directory to path
sys.path.append('/app')

from app.services.weekly_ml_update_service import WeeklyMLUpdateService
import structlog

async def test_weekly_update():
    """Test the weekly update service"""
    print("🧪 Testing Weekly ML Update Service...")
    print("=" * 50)
    
    service = WeeklyMLUpdateService()
    
    try:
        # Test the full weekly update process
        print("1. Running full weekly update...")
        result = await service.run_weekly_update()
        
        print("\n✅ Weekly Update Results:")
        print(json.dumps(result, indent=2))
        
        # Verify models were created/updated
        model_dir = Path("ml_models")
        expected_models = [
            "worker_name_classifier.pkl",
            "hours_classifier.pkl", 
            "date_classifier.pkl",
            "client_name_classifier.pkl",
            "vectorizer.pkl"
        ]
        
        print("\n📁 Model File Status:")
        for model_file in expected_models:
            model_path = model_dir / model_file
            if model_path.exists():
                size_kb = model_path.stat().st_size / 1024
                print(f"  ✅ {model_file}: {size_kb:.1f} KB")
            else:
                print(f"  ❌ {model_file}: Missing")
        
        # Check metadata
        metadata_path = model_dir / "metadata.json"
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            print(f"\n📊 Metadata:")
            print(f"  Update Date: {metadata.get('update_date', 'Unknown')}")
            print(f"  Model Count: {metadata.get('model_count', 'Unknown')}")
            print(f"  Training Type: {metadata.get('training_type', 'Unknown')}")
        
        print(f"\n🎉 Test completed successfully!")
        print(f"Status: {result.get('status', 'unknown')}")
        
        if result.get('status') == 'success':
            print("✅ Weekly ML update system is working correctly!")
            return True
        else:
            print("❌ Weekly ML update encountered issues")
            return False
            
    except Exception as e:
        print(f"\n💥 Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_data_extraction():
    """Test just the data extraction part"""
    print("\n🔍 Testing Fresh Data Extraction...")
    
    service = WeeklyMLUpdateService()
    
    try:
        fresh_data = await service._get_fresh_training_data()
        
        print(f"📊 Fresh Data Statistics:")
        print(f"  Active Workers: {fresh_data['worker_count']}")
        print(f"  Active Companies: {fresh_data['company_count']}")
        print(f"  Extraction Date: {fresh_data['extraction_date']}")
        
        if fresh_data['worker_count'] > 0:
            print(f"\n👥 Sample Workers:")
            for i, worker in enumerate(fresh_data['active_workers'][:3]):
                print(f"  {i+1}. {worker['full_name']} ({worker.get('client_name', 'N/A')})")
        
        if fresh_data['company_count'] > 0:
            print(f"\n🏢 Sample Companies:")
            for i, company in enumerate(fresh_data['active_companies'][:3]):
                print(f"  {i+1}. {company['client_name']} ({company['project_count']} projects)")
        
        return True
        
    except Exception as e:
        print(f"❌ Data extraction failed: {e}")
        return False

if __name__ == "__main__":
    # Choose test type
    if len(sys.argv) > 1 and sys.argv[1] == "--data-only":
        # Test only data extraction
        success = asyncio.run(test_data_extraction())
    else:
        # Test full update
        success = asyncio.run(test_weekly_update())
    
    sys.exit(0 if success else 1)
