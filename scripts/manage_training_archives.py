#!/usr/bin/env python3
"""
Training Data Archive Management Script
Command-line tool for managing historical training data archives
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Add app directory to path
sys.path.append('/app')

from app.services.training_data_archive_service import TrainingDataArchiveService
from app.config.archive_config import ArchiveConfig

async def list_archives(archive_service: TrainingDataArchiveService, archive_type: str = "all"):
    """List all available archives"""
    print(f"\n📁 Available Training Data Archives ({archive_type})")
    print("=" * 60)
    
    if archive_type in ["all", "snapshots"]:
        snapshot_files = list((archive_service.archive_dir / "weekly_snapshots").glob("*.json"))
        if snapshot_files:
            print("\n🗂️  Weekly Snapshots:")
            for file_path in sorted(snapshot_files, reverse=True):
                week_id = file_path.stem.replace("_snapshot", "")
                file_size = file_path.stat().st_size / 1024  # KB
                print(f"  {week_id:<12} | {file_size:>6.1f} KB | {file_path.name}")
    
    if archive_type in ["all", "changes"]:
        change_files = list((archive_service.archive_dir / "incremental_data").glob("*.json"))
        if change_files:
            print("\n🔄 Incremental Changes:")
            for file_path in sorted(change_files, reverse=True):
                week_id = file_path.stem.replace("_changes", "")
                file_size = file_path.stat().st_size / 1024  # KB
                print(f"  {week_id:<12} | {file_size:>6.1f} KB | {file_path.name}")
    
    if archive_type in ["all", "lineage"]:
        lineage_files = list((archive_service.archive_dir / "model_lineage").glob("*.json"))
        if lineage_files:
            print("\n🔗 Model Lineage:")
            for file_path in sorted(lineage_files, reverse=True):
                model_version = file_path.stem.replace("model_", "").replace("_lineage", "")
                file_size = file_path.stat().st_size / 1024  # KB
                print(f"  {model_version:<20} | {file_size:>6.1f} KB | {file_path.name}")

async def show_archive_stats(archive_service: TrainingDataArchiveService):
    """Show archive statistics"""
    print("\n📊 Archive Statistics")
    print("=" * 50)
    
    archive_dir = archive_service.archive_dir
    
    # Count files by type
    snapshot_count = len(list((archive_dir / "weekly_snapshots").glob("*.json")))
    changes_count = len(list((archive_dir / "incremental_data").glob("*.json")))
    lineage_count = len(list((archive_dir / "model_lineage").glob("*.json")))
    
    # Calculate total size
    total_size = 0
    for file_path in archive_dir.rglob("*.json"):
        total_size += file_path.stat().st_size
    
    print(f"Weekly Snapshots:     {snapshot_count:>3} files")
    print(f"Incremental Changes:  {changes_count:>3} files")
    print(f"Model Lineage:        {lineage_count:>3} files")
    print(f"Total Archive Size:   {total_size / (1024*1024):>6.1f} MB")
    
    # Show date range
    if snapshot_count > 0:
        snapshot_files = sorted(list((archive_dir / "weekly_snapshots").glob("*.json")))
        oldest = snapshot_files[0].stem.split("_")[0] + "_" + snapshot_files[0].stem.split("_")[1]
        newest = snapshot_files[-1].stem.split("_")[0] + "_" + snapshot_files[-1].stem.split("_")[1]
        print(f"Date Range:           {oldest} to {newest}")

async def view_archive_details(archive_service: TrainingDataArchiveService, week_id: str):
    """View details of specific archive"""
    print(f"\n🔍 Archive Details: {week_id}")
    print("=" * 50)
    
    # Try to load the archive
    archive_data = await archive_service.get_training_data_for_week(week_id)
    
    if not archive_data:
        print(f"❌ Archive not found for week: {week_id}")
        return
    
    # Display metadata
    metadata = archive_data.get("metadata", {})
    print(f"Archive Date:     {metadata.get('archive_date', 'Unknown')}")
    print(f"Archive Type:     {metadata.get('archive_type', 'Unknown')}")
    print(f"Data Version:     {metadata.get('data_version', 'Unknown')}")
    
    # Display fresh data stats
    fresh_data = archive_data.get("fresh_database_data", {})
    print(f"\n👥 Fresh Database Data:")
    print(f"  Active Workers:   {fresh_data.get('worker_count', 0)}")
    print(f"  Active Companies: {fresh_data.get('company_count', 0)}")
    
    # Display training data composition
    combined_data = archive_data.get("combined_training_data", {})
    print(f"\n📊 Combined Training Data:")
    print(f"  Worker Name Samples:  {combined_data.get('worker_name_samples', 0)}")
    print(f"  Client Name Samples:  {combined_data.get('client_name_samples', 0)}")
    print(f"  Hours Samples:        {combined_data.get('hours_samples', 0)}")
    print(f"  Date Samples:         {combined_data.get('date_samples', 0)}")
    
    # Display training results
    training_results = archive_data.get("training_results", {})
    if training_results:
        print(f"\n🎯 Training Results:")
        for model_name, results in training_results.items():
            if isinstance(results, dict) and "train_accuracy" in results:
                print(f"  {model_name:<25} | Accuracy: {results['train_accuracy']:.3f}")

async def compare_weeks(archive_service: TrainingDataArchiveService, week1: str, week2: str):
    """Compare two weeks of training data"""
    print(f"\n⚖️  Comparing Weeks: {week1} vs {week2}")
    print("=" * 60)
    
    data1 = await archive_service.get_training_data_for_week(week1)
    data2 = await archive_service.get_training_data_for_week(week2)
    
    if not data1 or not data2:
        print("❌ One or both archives not found")
        return
    
    # Compare worker counts
    workers1 = data1.get("fresh_database_data", {}).get("worker_count", 0)
    workers2 = data2.get("fresh_database_data", {}).get("worker_count", 0)
    worker_diff = workers2 - workers1
    
    # Compare company counts
    companies1 = data1.get("fresh_database_data", {}).get("company_count", 0)
    companies2 = data2.get("fresh_database_data", {}).get("company_count", 0)
    company_diff = companies2 - companies1
    
    print(f"Active Workers:   {workers1:>3} → {workers2:>3} ({worker_diff:+d})")
    print(f"Active Companies: {companies1:>3} → {companies2:>3} ({company_diff:+d})")
    
    # Compare model performance
    results1 = data1.get("training_results", {})
    results2 = data2.get("training_results", {})
    
    if results1 and results2:
        print(f"\n🎯 Model Performance Changes:")
        for model_name in set(results1.keys()) & set(results2.keys()):
            if ("train_accuracy" in results1.get(model_name, {}) and 
                "train_accuracy" in results2.get(model_name, {})):
                acc1 = results1[model_name]["train_accuracy"]
                acc2 = results2[model_name]["train_accuracy"]
                diff = acc2 - acc1
                print(f"  {model_name:<25} | {acc1:.3f} → {acc2:.3f} ({diff:+.3f})")

async def cleanup_old_archives(archive_service: TrainingDataArchiveService, days_to_keep: int):
    """Clean up archives older than specified days"""
    print(f"\n🧹 Cleaning up archives older than {days_to_keep} days")
    print("=" * 50)
    
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    deleted_count = 0
    
    for archive_type in ["weekly_snapshots", "incremental_data", "model_lineage"]:
        archive_subdir = archive_service.archive_dir / archive_type
        if not archive_subdir.exists():
            continue
            
        for file_path in archive_subdir.glob("*.json"):
            file_date = datetime.fromtimestamp(file_path.stat().st_mtime)
            if file_date < cutoff_date:
                print(f"  Deleting: {file_path.name}")
                file_path.unlink()
                deleted_count += 1
    
    print(f"\n✅ Deleted {deleted_count} old archive files")

async def generate_analytics_report(archive_service: TrainingDataArchiveService):
    """Generate analytics report from historical data"""
    print("\n📈 Generating Analytics Report")
    print("=" * 50)
    
    try:
        analytics = await archive_service.generate_training_data_analytics()
        
        print("\n📊 Analytics Summary:")
        for category, data in analytics.items():
            print(f"  {category}: {data}")
        
        print("\n✅ Full analytics saved to analytics/ directory")
        
    except Exception as e:
        print(f"❌ Failed to generate analytics: {e}")

async def main():
    parser = argparse.ArgumentParser(description="Training Data Archive Management")
    parser.add_argument("command", choices=[
        "list", "stats", "view", "compare", "cleanup", "analytics"
    ], help="Command to execute")
    
    parser.add_argument("--week", help="Week identifier (e.g., 2025_W35)")
    parser.add_argument("--week1", help="First week for comparison")
    parser.add_argument("--week2", help="Second week for comparison")
    parser.add_argument("--type", choices=["snapshots", "changes", "lineage", "all"], 
                       default="all", help="Archive type to list")
    parser.add_argument("--days", type=int, default=365, help="Days to keep for cleanup")
    parser.add_argument("--archive-dir", default="training_data_archive", 
                       help="Archive directory path")
    
    args = parser.parse_args()
    
    # Initialize archive service
    archive_service = TrainingDataArchiveService(args.archive_dir)
    
    try:
        if args.command == "list":
            await list_archives(archive_service, args.type)
        
        elif args.command == "stats":
            await show_archive_stats(archive_service)
        
        elif args.command == "view":
            if not args.week:
                print("❌ --week required for view command")
                return
            await view_archive_details(archive_service, args.week)
        
        elif args.command == "compare":
            if not args.week1 or not args.week2:
                print("❌ --week1 and --week2 required for compare command")
                return
            await compare_weeks(archive_service, args.week1, args.week2)
        
        elif args.command == "cleanup":
            await cleanup_old_archives(archive_service, args.days)
        
        elif args.command == "analytics":
            await generate_analytics_report(archive_service)
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
