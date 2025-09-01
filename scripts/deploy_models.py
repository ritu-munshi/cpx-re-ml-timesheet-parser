#!/usr/bin/env python3
"""
ML Model Deployment Script
Handles deployment of trained ML models to production environment
"""

import os
import sys
import shutil
import pickle
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import argparse

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from production_ml_extractor import ProductionMLExtractor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MLModelDeployer:
    """Handle ML model deployment and validation"""
    
    def __init__(self, model_dir: str = "ml_models", backup_dir: str = "ml_models_backup"):
        self.model_dir = Path(model_dir)
        self.backup_dir = Path(backup_dir)
        self.required_models = [
            "worker_name_classifier.pkl",
            "client_name_classifier.pkl", 
            "date_classifier.pkl",
            "hours_classifier.pkl",
            "vectorizer.pkl"
        ]
        self.metadata_file = "metadata.json"
        self.training_history_file = "training_history.json"
    
    def validate_models(self) -> bool:
        """Validate that all required model files exist and can be loaded"""
        logger.info("🔍 Validating ML models...")
        
        # Check if model directory exists
        if not self.model_dir.exists():
            logger.error(f"❌ Model directory {self.model_dir} does not exist")
            return False
        
        # Check for required model files
        missing_models = []
        for model_file in self.required_models:
            model_path = self.model_dir / model_file
            if not model_path.exists():
                missing_models.append(model_file)
        
        if missing_models:
            logger.error(f"❌ Missing model files: {missing_models}")
            return False
        
        # Try to load each model to ensure they're valid
        try:
            extractor = ProductionMLExtractor(str(self.model_dir))
            extractor.load_models()
            
            if not extractor.is_loaded:
                logger.error("❌ Failed to load ML models")
                return False
                
            logger.info("✅ All ML models validated successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error loading models: {e}")
            return False
    
    def backup_existing_models(self) -> bool:
        """Create backup of existing models before deployment"""
        if not self.model_dir.exists():
            logger.info("📁 No existing models to backup")
            return True
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = self.backup_dir / f"backup_{timestamp}"
            backup_path.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"💾 Creating backup at {backup_path}")
            
            # Copy all files from model directory to backup
            for item in self.model_dir.iterdir():
                if item.is_file():
                    shutil.copy2(item, backup_path / item.name)
            
            logger.info("✅ Backup created successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to create backup: {e}")
            return False
    
    def deploy_models(self, source_dir: str) -> bool:
        """Deploy models from source directory to production"""
        source_path = Path(source_dir)
        
        if not source_path.exists():
            logger.error(f"❌ Source directory {source_path} does not exist")
            return False
        
        try:
            # Create model directory if it doesn't exist
            self.model_dir.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"🚀 Deploying models from {source_path} to {self.model_dir}")
            
            # Copy model files
            deployed_files = []
            for model_file in self.required_models:
                source_file = source_path / model_file
                target_file = self.model_dir / model_file
                
                if source_file.exists():
                    shutil.copy2(source_file, target_file)
                    deployed_files.append(model_file)
                    logger.info(f"📦 Deployed {model_file}")
                else:
                    logger.warning(f"⚠️ Source file {model_file} not found")
            
            # Copy metadata files if they exist
            for meta_file in [self.metadata_file, self.training_history_file]:
                source_meta = source_path / meta_file
                target_meta = self.model_dir / meta_file
                
                if source_meta.exists():
                    shutil.copy2(source_meta, target_meta)
                    deployed_files.append(meta_file)
                    logger.info(f"📋 Deployed {meta_file}")
            
            logger.info(f"✅ Deployed {len(deployed_files)} files successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Deployment failed: {e}")
            return False
    
    def update_metadata(self, version: str, description: str = "") -> bool:
        """Update model metadata after deployment"""
        try:
            metadata = {
                "version": version,
                "deployment_date": datetime.now().isoformat(),
                "description": description,
                "model_files": self.required_models,
                "deployed_by": os.getenv("USER", "system")
            }
            
            metadata_path = self.model_dir / self.metadata_file
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"📝 Updated metadata for version {version}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to update metadata: {e}")
            return False
    
    def test_deployment(self) -> bool:
        """Test deployed models with sample data"""
        logger.info("🧪 Testing deployed models...")
        
        try:
            extractor = ProductionMLExtractor(str(self.model_dir))
            
            # Test with sample timesheet data
            test_lines = [
                "Worker: John Smith",
                "Client: ABC Company", 
                "Date: 8/28/2025",
                "Hours: 8.0",
                "Time In: 9:00 AM",
                "Time Out: 5:00 PM"
            ]
            
            results = extractor.extract_from_vision_text(test_lines)
            
            # Check if we got reasonable results
            if (results.get('worker_names') and 
                results.get('client_names') and 
                results.get('dates')):
                logger.info("✅ Model testing successful")
                logger.info(f"🎯 Test results: {len(results.get('worker_names', []))} workers, "
                          f"{len(results.get('client_names', []))} clients, "
                          f"{len(results.get('dates', []))} dates")
                return True
            else:
                logger.warning("⚠️ Model testing returned unexpected results")
                return False
                
        except Exception as e:
            logger.error(f"❌ Model testing failed: {e}")
            return False
    
    def rollback_deployment(self, backup_timestamp: str = None) -> bool:
        """Rollback to previous model version"""
        try:
            if backup_timestamp:
                backup_path = self.backup_dir / f"backup_{backup_timestamp}"
            else:
                # Find the most recent backup
                backup_dirs = [d for d in self.backup_dir.iterdir() if d.is_dir() and d.name.startswith("backup_")]
                if not backup_dirs:
                    logger.error("❌ No backups found for rollback")
                    return False
                backup_path = max(backup_dirs, key=os.path.getctime)
            
            if not backup_path.exists():
                logger.error(f"❌ Backup directory {backup_path} not found")
                return False
            
            logger.info(f"🔄 Rolling back to backup: {backup_path}")
            
            # Remove current models
            if self.model_dir.exists():
                shutil.rmtree(self.model_dir)
            
            # Restore from backup
            shutil.copytree(backup_path, self.model_dir)
            
            logger.info("✅ Rollback completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Rollback failed: {e}")
            return False

def main():
    """Main deployment function"""
    parser = argparse.ArgumentParser(description="Deploy ML models for timesheet parser")
    parser.add_argument("--source", "-s", required=True, help="Source directory containing trained models")
    parser.add_argument("--version", "-v", required=True, help="Model version identifier")
    parser.add_argument("--description", "-d", default="", help="Deployment description")
    parser.add_argument("--model-dir", default="ml_models", help="Target model directory")
    parser.add_argument("--backup-dir", default="ml_models_backup", help="Backup directory")
    parser.add_argument("--no-backup", action="store_true", help="Skip backup creation")
    parser.add_argument("--no-test", action="store_true", help="Skip deployment testing")
    parser.add_argument("--rollback", help="Rollback to specific backup timestamp")
    
    args = parser.parse_args()
    
    deployer = MLModelDeployer(args.model_dir, args.backup_dir)
    
    # Handle rollback
    if args.rollback:
        logger.info(f"🔄 Starting rollback to {args.rollback}")
        if deployer.rollback_deployment(args.rollback):
            logger.info("✅ Rollback completed successfully")
            return 0
        else:
            logger.error("❌ Rollback failed")
            return 1
    
    # Validate source models
    logger.info("🚀 Starting ML model deployment process")
    temp_deployer = MLModelDeployer(args.source, args.backup_dir)
    if not temp_deployer.validate_models():
        logger.error("❌ Source model validation failed")
        return 1
    
    # Create backup if requested
    if not args.no_backup:
        if not deployer.backup_existing_models():
            logger.error("❌ Backup creation failed")
            return 1
    
    # Deploy models
    if not deployer.deploy_models(args.source):
        logger.error("❌ Model deployment failed")
        return 1
    
    # Update metadata
    if not deployer.update_metadata(args.version, args.description):
        logger.warning("⚠️ Metadata update failed, but deployment succeeded")
    
    # Test deployment
    if not args.no_test:
        if not deployer.test_deployment():
            logger.warning("⚠️ Deployment testing failed, but models are deployed")
            return 1
    
    logger.info("🎉 ML model deployment completed successfully!")
    logger.info(f"📦 Deployed version: {args.version}")
    
    return 0

if __name__ == "__main__":
    exit(main())
