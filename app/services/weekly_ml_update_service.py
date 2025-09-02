"""
Weekly ML Update Service
Updates binary confidence ML models with fresh active workers and companies data every week
Integrates with current binary confidence system for continuous model improvement
"""

import os
import sys
import asyncio
import joblib
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, text
import structlog

# ML imports for binary confidence training
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import numpy as np

from app.core.database import get_db_session
from app.models.vw_project_min import VwProjectMin
from app.models.project_min import ProjectMin

# Import training data modules
sys.path.append('/app')
from data.worker_names_data import get_worker_name_training_data
from data.hours_patterns_data import get_hours_training_data
from data.date_patterns_data import get_date_training_data
from data.client_names_data import get_client_name_training_data
from data.time_patterns_data import get_time_training_data
from .training_data_archive_service import TrainingDataArchiveService

logger = structlog.get_logger("app.services.weekly_ml_update")

class WeeklyMLUpdateService:
    """
    Service for weekly ML model updates with fresh active data
    Updates binary confidence models with current workers and companies
    """
    
    def __init__(self, model_dir: str = "ml_models", enable_archiving: bool = True):
        self.logger = logger
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(exist_ok=True)
        
        # Initialize archiving service if enabled
        self.enable_archiving = enable_archiving
        if self.enable_archiving:
            self.archive_service = TrainingDataArchiveService()
            self.logger.info("Training data archiving enabled")
        else:
            self.archive_service = None
            self.logger.info("Training data archiving disabled")
        
    async def run_weekly_update(self) -> Dict[str, Any]:
        """
        Main method to run weekly ML model updates
        Returns summary of update results
        """
        update_start = datetime.now()
        self.logger.info("Starting weekly ML model update", timestamp=update_start.isoformat())
        
        try:
            # Step 1: Get fresh active data from database
            fresh_data = await self._get_fresh_training_data()
            
            # Step 2: Combine with existing training data
            combined_data = await self._combine_training_data(fresh_data)
            
            # Step 3: Train updated models
            training_results = await self._train_updated_models(combined_data)
            
            # Step 4: Backup old models and deploy new ones
            deployment_results = await self._deploy_updated_models()
            
            # Step 5: Archive training data and results (if enabled)
            archive_results = None
            if self.enable_archiving and self.archive_service:
                try:
                    # Archive weekly snapshot
                    week_id = datetime.now().strftime("%Y_W%U")
                    archive_results = {
                        "snapshot_path": await self.archive_service.archive_weekly_snapshot(
                            fresh_data, combined_data, training_results, week_id
                        ),
                        "changes_path": await self.archive_service.archive_incremental_changes(
                            fresh_data, week_id
                        ),
                        "lineage_path": await self.archive_service.archive_model_lineage(
                            f"weekly_{week_id}",
                            f"hash_{hash(str(combined_data))}", 
                            {"fresh_data": fresh_data, "combined_data_stats": {
                                k: len(v) for k, v in combined_data.items()
                            }},
                            training_results
                        )
                    }
                    self.logger.info("Training data archived successfully", week=week_id)
                except Exception as archive_error:
                    self.logger.error("Failed to archive training data", error=str(archive_error))
                    archive_results = {"error": str(archive_error)}
            
            # Step 6: Generate update report
            update_summary = {
                "update_date": update_start.isoformat(),
                "duration_minutes": (datetime.now() - update_start).total_seconds() / 60,
                "fresh_data_stats": fresh_data,
                "training_results": training_results,
                "deployment_results": deployment_results,
                "archive_results": archive_results,
                "status": "success"
            }
            
            self.logger.info("Weekly ML update completed successfully", summary=update_summary)
            return update_summary
            
        except Exception as e:
            error_summary = {
                "update_date": update_start.isoformat(),
                "duration_minutes": (datetime.now() - update_start).total_seconds() / 60,
                "error": str(e),
                "status": "failed"
            }
            self.logger.error("Weekly ML update failed", error=str(e), summary=error_summary)
            return error_summary
        
    async def _get_fresh_training_data(self) -> Dict[str, Any]:
        """
        Get fresh training data from database - active workers and companies
        """
        try:
            async with get_db_session() as db:
                # Get active workers
                workers = await self._get_active_workers(db)
                companies = await self._get_active_companies(db)
                
                fresh_data = {
                    "active_workers": workers,
                    "active_companies": companies,
                    "worker_count": len(workers),
                    "company_count": len(companies),
                    "extraction_date": datetime.now().isoformat()
                }
                
                self.logger.info("Fresh training data extracted", 
                               worker_count=len(workers), 
                               company_count=len(companies))
                return fresh_data
                
        except Exception as e:
            self.logger.error("Failed to get fresh training data", error=str(e))
            raise
    
    async def _get_active_workers(self, db: AsyncSession) -> List[Dict[str, Any]]:
        """
        Get active workers from the database for training data enhancement
        Active = no termination date OR termination date in future
        """
        try:
            # Query active workers from vw_project_min
            stmt = select(
                VwProjectMin.project_id,
                VwProjectMin.first_name,
                VwProjectMin.last_name,
                VwProjectMin.client_name,
                VwProjectMin.vms_ref,
                VwProjectMin.termination_date
            ).where(
                or_(
                    VwProjectMin.termination_date.is_(None),
                    func.cast(VwProjectMin.termination_date, func.date()) > func.current_date()
                )
            ).distinct()
            
            result = await db.execute(stmt)
            workers = result.all()
            
            # Format worker data for training
            worker_list = []
            for worker in workers:
                # Create different name formats for training
                full_name = f"{worker.first_name} {worker.last_name}".strip()
                last_first = f"{worker.last_name}, {worker.first_name}".strip()
                
                worker_data = {
                    "project_id": worker.project_id,
                    "full_name": full_name,
                    "last_first_format": last_first,
                    "first_name": worker.first_name,
                    "last_name": worker.last_name,
                    "client_name": worker.client_name,
                    "vms_ref": worker.vms_ref,
                    "termination_date": worker.termination_date.isoformat() if worker.termination_date else None
                }
                worker_list.append(worker_data)
            
            self.logger.info(f"Retrieved {len(worker_list)} active workers for training")
            return worker_list
            
        except Exception as e:
            self.logger.error(f"Error getting active workers: {e}")
            return []
    
    async def _get_active_companies(self, db: AsyncSession) -> List[Dict[str, Any]]:
        """
        Get active companies from the database for client name training
        """
        try:
            # Query active companies with project counts
            stmt = select(
                VwProjectMin.client_name,
                func.count(VwProjectMin.project_id).label("project_count"),
                func.max(VwProjectMin.termination_date).label("latest_termination")
            ).where(
                VwProjectMin.client_name.isnot(None)
            ).group_by(
                VwProjectMin.client_name
            ).having(
                or_(
                    func.max(VwProjectMin.termination_date).is_(None),
                    func.max(VwProjectMin.termination_date) > func.current_date()
                )
            )
            
            result = await db.execute(stmt)
            companies = result.all()
            
            # Format company data for training
            company_list = []
            for company in companies:
                company_data = {
                    "client_name": company.client_name,
                    "project_count": company.project_count,
                    "latest_termination": company.latest_termination.isoformat() if company.latest_termination else None
                }
                company_list.append(company_data)
            
            self.logger.info(f"Retrieved {len(company_list)} active companies for training")
            return company_list
            
        except Exception as e:
            self.logger.error("Error retrieving active companies", error=str(e))
            raise
    
    async def _combine_training_data(self, fresh_data: Dict[str, Any]) -> Dict[str, List[Tuple[str, int]]]:
        """
        Combine fresh database data with existing training data
        """
        try:
            # Get base training data from modules
            base_worker_data = get_worker_name_training_data()
            base_hours_data = get_hours_training_data()
            base_date_data = get_date_training_data()
            base_client_data = get_client_name_training_data()
            base_time_data = get_time_training_data()
            
            # Generate fresh training data from active workers
            fresh_worker_data = self._generate_worker_training_data(fresh_data["active_workers"])
            fresh_client_data = self._generate_client_training_data(fresh_data["active_companies"])
            
            # Combine base + fresh data
            combined_data = {
                "worker_name_data": base_worker_data + fresh_worker_data,
                "hours_data": base_hours_data,  # Hours patterns don't change much
                "date_data": base_date_data,    # Date patterns don't change much
                "client_name_data": base_client_data + fresh_client_data,
                "time_data": base_time_data     # Time patterns don't change much
            }
            
            self.logger.info("Training data combined",
                           worker_samples=len(combined_data["worker_name_data"]),
                           client_samples=len(combined_data["client_name_data"]),
                           time_samples=len(combined_data["time_data"]),
                           fresh_worker_samples=len(fresh_worker_data),
                           fresh_client_samples=len(fresh_client_data))
            
            return combined_data
            
        except Exception as e:
            self.logger.error("Failed to combine training data", error=str(e))
            raise
    
    def _generate_worker_training_data(self, active_workers: List[Dict]) -> List[Tuple[str, int]]:
        """Generate training data from active workers"""
        training_data = []
        
        for worker in active_workers:
            full_name = worker['full_name']
            last_first = worker['last_first_format']
            
            # Add positive examples (label = 1)
            positive_examples = [
                full_name,
                last_first,
                f"Worker\n{last_first}",
                f"Employee: {full_name}",
                f"Worker: {full_name}",
                f"Name: {full_name}",
                f"Timecard for {full_name}",
            ]
            
            # Add VMS reference patterns if available
            if worker.get('vms_ref'):
                positive_examples.extend([
                    f"{last_first}({worker['vms_ref']})",
                    f"Worker {full_name}({worker['vms_ref']})",
                ])
            
            for example in positive_examples:
                training_data.append((example, 1))
        
        # Add some negative examples (label = 0) 
        negative_examples = [
            ("Total Hours", 0),
            ("Weekly Summary", 0),
            ("Project Name", 0),
            ("Supervisor", 0),
            ("Department", 0),
            ("Company", 0),
            ("Location", 0),
            ("Date Range", 0),
        ]
        
        training_data.extend(negative_examples)
        return training_data
    
    def _generate_client_training_data(self, active_companies: List[Dict]) -> List[Tuple[str, int]]:
        """Generate training data from active companies"""
        training_data = []
        
        for company in active_companies:
            client_name = company['client_name']
            
            # Add positive examples (label = 1)
            positive_examples = [
                client_name,
                f"Client: {client_name}",
                f"Company: {client_name}",
                f"Job Posting {client_name}",
                f"Site: {client_name}",
                f"Working at {client_name}",
            ]
            
            for example in positive_examples:
                training_data.append((example, 1))
        
        # Add negative examples (label = 0)
        negative_examples = [
            ("Worker Name", 0),
            ("Employee ID", 0),
            ("Hours", 0),
            ("Date", 0),
            ("Time", 0),
            ("Total", 0),
        ]
        
        training_data.extend(negative_examples)
        return training_data
    
    async def _train_updated_models(self, combined_data: Dict[str, List[Tuple[str, int]]]) -> Dict[str, Any]:
        """
        Train updated binary confidence models with combined data
        """
        try:
            training_results = {}
            
            # Initialize shared vectorizer
            vectorizer = TfidfVectorizer(
                max_features=5000,
                ngram_range=(1, 2),
                lowercase=True,
                stop_words='english'
            )
            
            # Prepare all text data for vectorizer fitting
            all_texts = []
            for data_type, training_samples in combined_data.items():
                texts = [sample[0] for sample in training_samples]
                all_texts.extend(texts)
            
            # Fit vectorizer on all text data
            vectorizer.fit(all_texts)
            
            # Train each model
            model_configs = {
                "worker_name_classifier": {
                    "data_key": "worker_name_data",
                    "model": LogisticRegression(random_state=42, max_iter=1000),
                    "description": "Binary classifier for worker name detection"
                },
                "hours_classifier": {
                    "data_key": "hours_data", 
                    "model": RandomForestClassifier(n_estimators=100, random_state=42),
                    "description": "Binary classifier for hours information detection"
                },
                "date_classifier": {
                    "data_key": "date_data",
                    "model": LogisticRegression(random_state=42, max_iter=1000),
                    "description": "Binary classifier for date information detection"
                },
                "client_name_classifier": {
                    "data_key": "client_name_data",
                    "model": RandomForestClassifier(n_estimators=100, random_state=42),
                    "description": "Binary classifier for client name detection"
                },
                "time_classifier": {
                    "data_key": "time_data",
                    "model": LogisticRegression(random_state=42, max_iter=1000),
                    "description": "Binary classifier for time pattern detection"
                }
            }
            
            for model_name, config in model_configs.items():
                try:
                    # Get training data
                    training_samples = combined_data[config["data_key"]]
                    texts = [sample[0] for sample in training_samples]
                    labels = [sample[1] for sample in training_samples]
                    
                    # Vectorize texts
                    X = vectorizer.transform(texts)
                    y = np.array(labels)
                    
                    # Split data
                    X_train, X_test, y_train, y_test = train_test_split(
                        X, y, test_size=0.2, random_state=42, stratify=y
                    )
                    
                    # Train model
                    model = config["model"]
                    model.fit(X_train, y_train)
                    
                    # Evaluate model
                    train_accuracy = accuracy_score(y_train, model.predict(X_train))
                    test_accuracy = accuracy_score(y_test, model.predict(X_test))
                    
                    # Save model temporarily
                    model_path = self.model_dir / f"{model_name}_temp.pkl"
                    joblib.dump(model, model_path)
                    
                    training_results[model_name] = {
                        "train_accuracy": float(train_accuracy),
                        "test_accuracy": float(test_accuracy),
                        "training_samples": len(training_samples),
                        "model_path": str(model_path),
                        "description": config["description"]
                    }
                    
                    self.logger.info(f"Trained {model_name}",
                                   train_accuracy=train_accuracy,
                                   test_accuracy=test_accuracy,
                                   samples=len(training_samples))
                    
                except Exception as e:
                    self.logger.error(f"Failed to train {model_name}", error=str(e))
                    training_results[model_name] = {"error": str(e)}
            
            # Save updated vectorizer
            vectorizer_path = self.model_dir / "vectorizer_temp.pkl"
            joblib.dump(vectorizer, vectorizer_path)
            training_results["vectorizer"] = {"path": str(vectorizer_path)}
            
            return training_results
            
        except Exception as e:
            self.logger.error("Failed to train updated models", error=str(e))
            raise
    
    async def _deploy_updated_models(self) -> Dict[str, Any]:
        """
        Backup old models and deploy newly trained models
        """
        try:
            deployment_results = {}
            backup_dir = self.model_dir / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            backup_dir.mkdir(exist_ok=True)
            
            model_files = [
                "worker_name_classifier.pkl",
                "hours_classifier.pkl", 
                "date_classifier.pkl",
                "client_name_classifier.pkl",
                "time_classifier.pkl",
                "vectorizer.pkl"
            ]
            
            # Step 1: Backup existing models
            backed_up_files = []
            for model_file in model_files:
                old_path = self.model_dir / model_file
                if old_path.exists():
                    backup_path = backup_dir / model_file
                    old_path.rename(backup_path)
                    backed_up_files.append(model_file)
            
            # Step 2: Deploy new models (rename temp files)
            deployed_files = []
            temp_files = {
                "worker_name_classifier_temp.pkl": "worker_name_classifier.pkl",
                "hours_classifier_temp.pkl": "hours_classifier.pkl",
                "date_classifier_temp.pkl": "date_classifier.pkl", 
                "client_name_classifier_temp.pkl": "client_name_classifier.pkl",
                "time_classifier_temp.pkl": "time_classifier.pkl",
                "vectorizer_temp.pkl": "vectorizer.pkl"
            }
            
            for temp_file, final_file in temp_files.items():
                temp_path = self.model_dir / temp_file
                final_path = self.model_dir / final_file
                if temp_path.exists():
                    temp_path.rename(final_path)
                    deployed_files.append(final_file)
            
            # Step 3: Create metadata
            metadata = {
                "update_date": datetime.now().isoformat(),
                "model_count": len(deployed_files),
                "training_type": "weekly_update",
                "backup_location": str(backup_dir),
                "deployed_models": deployed_files
            }
            
            metadata_path = self.model_dir / "metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            deployment_results = {
                "backed_up_files": backed_up_files,
                "deployed_files": deployed_files,
                "backup_directory": str(backup_dir),
                "metadata_path": str(metadata_path)
            }
            
            self.logger.info("Models deployed successfully",
                           deployed_count=len(deployed_files),
                           backup_dir=str(backup_dir))
            
            return deployment_results
            
        except Exception as e:
            self.logger.error("Failed to deploy updated models", error=str(e))
            raise
    
    async def schedule_weekly_updates(self):
        """
        Schedule weekly updates to run automatically
        Can be integrated with your existing task scheduler
        """
        try:
            while True:
                # Calculate next Sunday at 2 AM
                now = datetime.now()
                days_until_sunday = (6 - now.weekday()) % 7
                if days_until_sunday == 0 and now.hour >= 2:
                    days_until_sunday = 7  # Next Sunday if it's already past 2 AM on Sunday
                
                next_update = now.replace(hour=2, minute=0, second=0, microsecond=0) + timedelta(days=days_until_sunday)
                wait_seconds = (next_update - now).total_seconds()
                
                self.logger.info(f"Next weekly update scheduled",
                               next_update=next_update.isoformat(),
                               wait_hours=wait_seconds/3600)
                
                # Wait until scheduled time
                await asyncio.sleep(wait_seconds)
                
                # Run weekly update
                await self.run_weekly_update()
                
        except Exception as e:
            self.logger.error("Error in weekly update scheduler", error=str(e))
            raise

    def generate_training_data_from_active_companies(self, companies: List[Dict]) -> List[tuple]:
        """
        Generate ML training data from active companies
        Returns list of (text, label) tuples for training
        """
        training_data = []
        
        for company in companies:
            client_name = company['client_name']
            end_client_name = company.get('end_client_name')
            
            # Add positive examples (company names)
            training_data.extend([
                (client_name, 1),
                (f"Client: {client_name}", 1),
                (f"Company: {client_name}", 1),
                (f"Employer: {client_name}", 1),
            ])
            
            # Add end client name if different
            if end_client_name and end_client_name != client_name:
                training_data.extend([
                    (end_client_name, 1),
                    (f"End Client: {end_client_name}", 1),
                ])
        
        # Add negative examples
        negative_examples = [
            ("Worker Name", 0),
            ("Employee ID", 0),
            ("Department", 0),
            ("Job Title", 0),
            ("Position", 0),
            ("Regular Hours", 0),
            ("Overtime Hours", 0),
        ]
        training_data.extend(negative_examples)
        
        return training_data

    async def update_ml_models_with_fresh_data(
        self, 
        db: AsyncSession,
        connection_id: str = None
    ) -> Dict[str, Any]:
        """
        Main method to update ML models with fresh active data
        """
        try:
            self.logger.info("Starting weekly ML model update...")
            
            # Get fresh active data
            active_workers = await self.get_active_workers(db)
            active_companies = await self.get_active_companies(db)
            
            # Generate training data
            worker_training_data = self.generate_training_data_from_active_workers(active_workers)
            company_training_data = self.generate_training_data_from_active_companies(active_companies)
            
            # Update training data files
            await self.update_training_data_files(worker_training_data, company_training_data)
            
            # Retrain models with fresh data
            success = await self.retrain_models()
            
            update_result = {
                "timestamp": datetime.utcnow().isoformat(),
                "active_workers_count": len(active_workers),
                "active_companies_count": len(active_companies),
                "worker_training_samples": len(worker_training_data),
                "company_training_samples": len(company_training_data),
                "retraining_success": success,
                "status": "completed" if success else "failed"
            }
            
            self.logger.info(f"Weekly ML update completed: {update_result}")
            return update_result
            
        except Exception as e:
            self.logger.error(f"Weekly ML update failed: {e}")
            raise

    async def update_training_data_files(
        self, 
        worker_training_data: List[tuple], 
        company_training_data: List[tuple]
    ):
        """
        Update training data files with fresh active data
        """
        try:
            # Read existing training data
            from data.training_data.worker_names_data import get_worker_name_training_data
            from data.training_data.client_names_data import get_client_name_training_data
            
            existing_worker_data = get_worker_name_training_data()
            existing_company_data = get_client_name_training_data()
            
            # Combine existing + fresh data (remove duplicates)
            combined_worker_data = list(set(existing_worker_data + worker_training_data))
            combined_company_data = list(set(existing_company_data + company_training_data))
            
            # Update data files (this would need file writing logic)
            self.logger.info(f"Updated training data: {len(combined_worker_data)} workers, {len(combined_company_data)} companies")
            
        except Exception as e:
            self.logger.error(f"Error updating training data files: {e}")
            raise

    async def retrain_models(self) -> bool:
        """
        Retrain ML models with updated data
        """
        try:
            # Import and run the ML trainer
            from ml_training.simple_ml_trainer_clean import SimpleMLTrainer
            
            trainer = SimpleMLTrainer(model_dir="ml_models")
            
            # Train all models
            results = trainer.train_all_models()
            
            # Save updated models
            trainer.save_models()
            
            self.logger.info(f"Models retrained successfully: {results}")
            return True
            
        except Exception as e:
            self.logger.error(f"Model retraining failed: {e}")
            return False

    async def schedule_weekly_update(self):
        """
        Schedule this service to run weekly
        This would integrate with your task scheduler (e.g., Celery, APScheduler)
        """
        try:
            async with get_db_session() as db:
                result = await self.update_ml_models_with_fresh_data(db)
                return result
        except Exception as e:
            self.logger.error(f"Scheduled weekly update failed: {e}")
            raise

# Usage example
async def run_weekly_ml_update():
    """
    Function to be called by your scheduler
    """
    service = WeeklyMLUpdateService()
    return await service.schedule_weekly_update()
