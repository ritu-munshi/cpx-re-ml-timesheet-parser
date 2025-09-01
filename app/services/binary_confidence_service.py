import os
import re
import json
import joblib
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging

class BinaryConfidencePredictionService:
    """Binary ML confidence-guided timesheet parsing service."""
    
    def __init__(self):
        self.binary_models = {}
        self.binary_vectorizers = {}
        self.shared_vectorizer = None
        self.metadata = {}
        self._load_binary_models()
    
    def _load_binary_models(self):
        """Load existing models and use them for confidence scoring."""
        models_dir = "ml_models"
        
        try:
            # Load shared vectorizer (existing)
            vectorizer_path = os.path.join(models_dir, "vectorizer.pkl")
            if os.path.exists(vectorizer_path):
                self.shared_vectorizer = joblib.load(vectorizer_path)
                print(f"✓ Loaded shared vectorizer from {vectorizer_path}")
            
            # Load existing classifiers and adapt them for confidence scoring
            model_mapping = {
                "worker_name": "worker_name_classifier.pkl",
                "hours": "hours_classifier.pkl", 
                "date": "date_classifier.pkl",
                "client_name": "client_name_classifier.pkl"
            }
            
            for classifier_type, model_file in model_mapping.items():
                model_path = os.path.join(models_dir, model_file)
                if os.path.exists(model_path):
                    self.binary_models[classifier_type] = joblib.load(model_path)
                    print(f"✓ Loaded {classifier_type} classifier from {model_path}")
                    # Use shared vectorizer for all
                    self.binary_vectorizers[classifier_type] = self.shared_vectorizer
            
            # Load metadata
            metadata_path = os.path.join(models_dir, "metadata.json")
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    self.metadata = json.load(f)
                print(f"✓ Loaded model metadata: {self.metadata.get('total_models', 0)} models trained on {self.metadata.get('trained_at', 'unknown')}")
                
        except Exception as e:
            print(f"❌ Error loading models: {e}")
    
    def get_confidence_score(self, text: str, data_type: str) -> float:
        """Get confidence score using existing models differently."""
        if data_type not in self.binary_models or data_type not in self.binary_vectorizers:
            return 0.0
        
        try:
            # Vectorize the text
            vectorizer = self.binary_vectorizers[data_type]
            X = vectorizer.transform([text])
            
            # Get decision function or probability from model
            model = self.binary_models[data_type]
            
            # Try to get probability scores
            if hasattr(model, 'predict_proba'):
                proba = model.predict_proba(X)
                # For multiclass, get max probability as confidence
                confidence = float(np.max(proba[0]))
            elif hasattr(model, 'decision_function'):
                decision = model.decision_function(X)
                # Convert decision function to probability-like score
                confidence = float(1.0 / (1.0 + np.exp(-decision[0])))
            else:
                # Fallback: just return 0.5 if model exists
                confidence = 0.5
                
            # Ensure confidence is between 0 and 1
            confidence = max(0.0, min(1.0, confidence))
            return confidence
            
        except Exception as e:
            print(f"❌ Error getting confidence for {data_type}: {e}")
            return 0.0
    
    def parse_timesheet(self, text: str) -> Dict[str, Any]:
        """Parse timesheet using binary confidence-guided extraction."""
        
        # Get confidence scores for different data types
        confidence_scores = {
            "worker_name": self.get_confidence_score(text, "worker_name"),
            "hours": self.get_confidence_score(text, "hours"), 
            "date": self.get_confidence_score(text, "date"),
            "client_name": self.get_confidence_score(text, "client_name")
        }
        
        print(f"DEBUG: Confidence scores: {confidence_scores}")
        
        # Use confidence scores to guide extraction strategy
        extraction_strategy = self._determine_extraction_strategy(confidence_scores)
        
        # Extract data using the determined strategy
        result = {
            "worker_info": self._extract_worker_info(text, confidence_scores["worker_name"]),
            "period": self._extract_period(text, confidence_scores["date"]),
            "daily_hours": self._extract_daily_hours(text, confidence_scores["hours"]),
            "job_posting": self._extract_job_posting(text, confidence_scores["client_name"]),
            "rates": self._extract_rates(text),
            "confidence_scores": confidence_scores,
            "extraction_method": extraction_strategy,
            "raw_text": text[:100] + "..." if len(text) > 100 else text
        }
        
        # Calculate total hours
        total_hours = sum([float(day.get("hours", 0)) for day in result["daily_hours"]])
        result["total_hours"] = total_hours
        
        return result
    
    def _determine_extraction_strategy(self, confidence_scores: Dict[str, float]) -> str:
        """Determine extraction strategy based on confidence scores."""
        avg_confidence = sum(confidence_scores.values()) / len(confidence_scores)
        
        if avg_confidence >= 0.7:
            return "high_confidence_ml_guided"
        elif avg_confidence >= 0.4:
            return "medium_confidence_ml_guided"
        else:
            return "low_confidence_fallback"
    
    def _extract_worker_info(self, text: str, confidence: float) -> Dict[str, Any]:
        """Extract worker information using existing BatchService patterns"""
        
        print(f"DEBUG: Extracting worker info with confidence {confidence}")
        
        # Import the BatchService to use existing extraction logic
        try:
            from app.services.data_service import BatchService
            
            # Use the comprehensive extract_entities method
            entities = BatchService.extract_entities(text)
            worker_name = entities.get("worker_name", None)
            
            if worker_name and worker_name != "Unknown":
                print(f"DEBUG: Found worker name via BatchService: {worker_name}")
                
                # Try to extract ID if available
                worker_id = None
                # Look for ID patterns after finding the name
                id_patterns = [
                    rf'{re.escape(worker_name)}\s*\(([^)]+)\)',
                    r'(?:Employee|Worker)\s*ID[:\s]*([A-Z0-9]+)',
                    r'ID[:\s]*([A-Z0-9]+)'
                ]
                
                for pattern in id_patterns:
                    id_match = re.search(pattern, text, re.IGNORECASE)
                    if id_match:
                        worker_id = id_match.group(1)
                        print(f"DEBUG: Found worker ID: {worker_id}")
                        break
                
                return {"name": worker_name, "id": worker_id}
            
        except ImportError as e:
            print(f"DEBUG: Could not import BatchService: {e}")
            
        # Fallback to simple patterns if BatchService fails
        if confidence >= 0.5:
            simple_patterns = [
                r'^([A-Z][a-z]+\s+[A-Z][a-z]+)\s+timesheet',
                r'Worker[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
                r'Employee[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
                r'Name[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)'
            ]
            
            for pattern in simple_patterns:
                match = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)
                if match:
                    name = match.group(1)
                    print(f"DEBUG: Found fallback name: {name}")
                    return {"name": name, "id": None}
        
        print("DEBUG: No worker info found")
        return {"name": None, "id": None}
    
    def _extract_period(self, text: str, confidence: float) -> Dict[str, Any]:
        """Extract period information using existing BatchService patterns"""
        
        print(f"DEBUG: Extracting period with confidence {confidence}")
        
        # Use the existing comprehensive parsing logic from BatchService
        try:
            from app.services.data_service import BatchService
            
            # Extract just the period information from the full parsing
            worker_name, client_name, start_date, end_date, entries = BatchService.parse_timesheet_text(text)
            
            if start_date and end_date:
                print(f"DEBUG: Found period via BatchService: {start_date} to {end_date}")
                return {"start_date": start_date, "end_date": end_date}
                
        except ImportError as e:
            print(f"DEBUG: Could not import BatchService: {e}")
        except Exception as e:
            print(f"DEBUG: BatchService parsing failed: {e}")
            
        # Fallback to simple patterns if BatchService fails
        if confidence >= 0.5:
            # Simple date range patterns
            simple_patterns = [
                r'Period\s+(\d{4}-\d{2}-\d{2})\s+to\s+(\d{4}-\d{2}-\d{2})',
                r'(Jul|Jun|Aug|Sep|Oct|Nov|Dec|Jan|Feb|Mar|Apr|May)\s+(\d{1,2})\s*-\s*(Jul|Jun|Aug|Sep|Oct|Nov|Dec|Jan|Feb|Mar|Apr|May)\s+(\d{1,2}),\s*(\d{4})',
                r'(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})'
            ]
            
            for pattern in simple_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    if len(match.groups()) == 2:
                        start_date = match.group(1)
                        end_date = match.group(2)
                        print(f"DEBUG: Found simple period: {start_date} to {end_date}")
                        return {"start_date": start_date, "end_date": end_date}
                    elif len(match.groups()) == 5:  # Month format
                        start_month, start_day, end_month, end_day, year = match.groups()
                        month_map = {
                            'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
                            'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
                            'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
                        }
                        start_date = f"{year}-{month_map.get(start_month, '07')}-{start_day.zfill(2)}"
                        end_date = f"{year}-{month_map.get(end_month, '07')}-{end_day.zfill(2)}"
                        print(f"DEBUG: Found month period: {start_date} to {end_date}")
                        return {"start_date": start_date, "end_date": end_date}
        
        print("DEBUG: No period found")
        return {"start_date": None, "end_date": None}
    
    def _extract_daily_hours(self, text: str, confidence: float) -> List[Dict[str, Any]]:
        """Extract daily hours using targeted patterns for different timesheet formats"""
        
        print(f"DEBUG: Extracting daily hours with confidence {confidence}")
        
        # First try to detect the timesheet format and use appropriate extraction
        daily_hours = []
        
        # Check if this is a Fieldglass format with date/hours table
        if re.search(r'\d{1,2}/\d{1,2}/\d{4}\s+\d+\.\d+', text):
            print("DEBUG: Detected Fieldglass table format")
            # Extract from table format: "7/14/2025 4.50 7:30 AM 12:00 PM..."
            table_pattern = r'(\d{1,2}/\d{1,2}/\d{4})\s+(\d+\.\d+)'
            matches = re.finditer(table_pattern, text)
            
            for match in matches:
                date_str = match.group(1)
                hours = float(match.group(2))
                
                # Convert date format from M/D/YYYY to YYYY-MM-DD
                try:
                    from datetime import datetime
                    date_obj = datetime.strptime(date_str, '%m/%d/%Y')
                    formatted_date = date_obj.strftime('%Y-%m-%d')
                    
                    daily_hours.append({
                        "date": formatted_date,
                        "hours": hours,
                        "hour_type": 1,
                        "start_time": "",
                        "end_time": "",
                        "meal_time_start": "",
                        "meal_time_end": ""
                    })
                    print(f"DEBUG: Extracted Fieldglass entry: {formatted_date} = {hours} hours")
                except ValueError as e:
                    print(f"DEBUG: Error parsing date {date_str}: {e}")
            
            if daily_hours:
                return daily_hours
        
        # Fallback: Try comprehensive BatchService parsing
        try:
            from app.services.data_service import BatchService
            
            # Get full parsing which includes hours extraction
            worker_name, client_name, start_date, end_date, entries = BatchService.parse_timesheet_text(text)
            
            if entries:
                print(f"DEBUG: Found {len(entries)} hour entries via BatchService")
                # Filter out entries with obviously wrong hours (like cost center numbers)
                valid_entries = []
                for entry in entries:
                    if entry.get('hours', 0) <= 24:  # Reasonable daily hours limit
                        valid_entries.append(entry)
                    else:
                        print(f"DEBUG: Filtered out unrealistic hours: {entry.get('hours')}")
                return valid_entries
                
        except ImportError as e:
            print(f"DEBUG: Could not import BatchService: {e}")
        except Exception as e:
            print(f"DEBUG: BatchService parsing failed: {e}")
            
        # Last resort: Simple patterns
        if confidence >= 0.5:
            simple_patterns = [
                r'(Mon|Tue|Wed|Thu|Fri)\s+(\d{1,2})\s+Jul:\s*(\d+\.?\d*)',
                r'(\d{1,2}-\d{1,2})\s+\w{3}\s+(\d+\.\d{2})'
            ]
            
            for pattern in simple_patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    if len(match.groups()) == 3:
                        day = match.group(1)
                        date_num = match.group(2)
                        hours = float(match.group(3))
                        
                        # Construct date (assuming July 2025)
                        date_str = f"2025-07-{date_num.zfill(2)}"
                        
                        daily_hours.append({
                            "date": date_str,
                            "hours": hours,
                            "hour_type": 1,
                            "start_time": "",
                            "end_time": "",
                            "meal_time_start": "",
                            "meal_time_end": ""
                        })
        
        print(f"DEBUG: Found {len(daily_hours)} daily hour entries")
        return daily_hours
    
    def _extract_job_posting(self, text: str, confidence: float) -> Dict[str, Any]:
        """Extract job posting information using confidence-guided approach."""
        
        print(f"DEBUG: Extracting job posting with confidence {confidence}")
        
        # High confidence: Look for Fieldglass job posting pattern
        if confidence >= 0.5:
            job_match = re.search(r'Job Posting\s+([^S]+?)Site\s+([^A-Z]+)', text)
            if job_match:
                job_posting = job_match.group(1).strip()
                site = job_match.group(2).strip()
                print(f"DEBUG: Found job posting: {job_posting} at {site}")
                return {"job_posting": job_posting, "site": site}
        
        # Medium confidence: Try other patterns
        if confidence >= 0.3:
            patterns = [
                r'Project:\s*([^\n]+)',
                r'Assignment:\s*([^\n]+)',
                r'Location:\s*([^\n]+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    info = match.group(1).strip()
                    print(f"DEBUG: Found project/location: {info}")
                    return {"job_posting": info, "site": None}
        
        print("DEBUG: No job posting found")
        return {"job_posting": None, "site": None}
    
    def _extract_rates(self, text: str) -> Dict[str, Any]:
        """Extract pay and bill rates."""
        
        rates = {"pay_rate": None, "bill_rate": None}
        
        # Look for pay rate
        pay_match = re.search(r'Pay Rate.*?(\d+\.\d+)', text, re.IGNORECASE)
        if pay_match:
            rates["pay_rate"] = float(pay_match.group(1))
        
        # Look for bill rate
        bill_match = re.search(r'Bill Rate.*?(\d+\.\d+)', text, re.IGNORECASE)
        if bill_match:
            rates["bill_rate"] = float(bill_match.group(1))
        
        return rates
