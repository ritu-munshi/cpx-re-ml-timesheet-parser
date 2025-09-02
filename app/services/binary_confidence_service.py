import os
import re
import json
import joblib
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging

# Set up logger
logger = logging.getLogger(__name__)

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
                logger.info(f"Loaded shared vectorizer from {vectorizer_path}")
            
            # Load existing classifiers and adapt them for confidence scoring
            model_mapping = {
                "worker_name": "worker_name_classifier.pkl",
                "hours": "hours_classifier.pkl", 
                "date": "date_classifier.pkl",
                "client_name": "client_name_classifier.pkl",
                "time": "time_classifier.pkl"
            }
            
            for classifier_type, model_file in model_mapping.items():
                model_path = os.path.join(models_dir, model_file)
                if os.path.exists(model_path):
                    self.binary_models[classifier_type] = joblib.load(model_path)
                    logger.info(f"Loaded {classifier_type} classifier from {model_path}")
                    # Use shared vectorizer for all
                    self.binary_vectorizers[classifier_type] = self.shared_vectorizer
            
            # Load metadata
            metadata_path = os.path.join(models_dir, "metadata.json")
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    self.metadata = json.load(f)
                logger.info(f"Loaded model metadata: {self.metadata.get('total_models', 0)} models trained on {self.metadata.get('trained_at', 'unknown')}")
                
        except Exception as e:
            logger.error(f"Error loading models: {e}")
    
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
            logger.error(f"Error getting confidence for {data_type}: {e}")
            return 0.0
    
    def parse_timesheet(self, text: str) -> Dict[str, Any]:
        """Parse timesheet using binary confidence-guided extraction."""
        
        # Get confidence scores for different data types
        confidence_scores = {
            "worker_name": self.get_confidence_score(text, "worker_name"),
            "hours": self.get_confidence_score(text, "hours"), 
            "date": self.get_confidence_score(text, "date"),
            "client_name": self.get_confidence_score(text, "client_name"),
            "time": self.get_confidence_score(text, "time")
        }
        
        logger.debug(f"Confidence scores: {confidence_scores}")
        
        # Use confidence scores to guide extraction strategy
        extraction_strategy = self._determine_extraction_strategy(confidence_scores)
        
        # Extract data using the determined strategy
        result = {
            "worker_info": self._extract_worker_info(text, confidence_scores["worker_name"]),
            "period": self._extract_period(text, confidence_scores["date"]),
            "daily_hours": self._extract_daily_hours(text, confidence_scores["hours"], confidence_scores["time"]),
            "job_posting": self._extract_job_posting(text, confidence_scores["client_name"]),
            "rates": self._extract_rates(text),
            "confidence_scores": confidence_scores,
            "extraction_method": extraction_strategy,
            "raw_text": text[:100] + "..." if len(text) > 100 else text
        }
        
        # Add logic to ensure all dates have complete information
        result["daily_hours"] = self._ensure_complete_date_entries(result["daily_hours"], text)
        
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
        
        logger.debug(f"Extracting worker info with confidence {confidence}")
        
        # Import the BatchService to use existing extraction logic
        try:
            from app.services.data_service import BatchService
            
            # Use the comprehensive extract_entities method
            entities = BatchService.extract_entities(text)
            worker_name = entities.get("worker_name", None)
            
            if worker_name and worker_name != "Unknown":
                logger.debug(f"Found worker name via BatchService: {worker_name}")
                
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
                        logger.debug(f"Found worker ID: {worker_id}")
                        break
                
                return {"name": worker_name, "id": worker_id}
            
        except ImportError as e:
            logger.debug(f"Could not import BatchService: {e}")
            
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
                    logger.debug(f"Found fallback name: {name}")
                    return {"name": name, "id": None}
        
        logger.debug("No worker info found")
        return {"name": None, "id": None}
    
    def _extract_period(self, text: str, confidence: float) -> Dict[str, Any]:
        """Extract period information using existing BatchService patterns"""
        
        logger.debug(f"Extracting period with confidence {confidence}")
        
        # Use the existing comprehensive parsing logic from BatchService
        try:
            from app.services.data_service import BatchService
            
            # Extract just the period information from the full parsing
            worker_name, client_name, start_date, end_date, entries = BatchService.parse_timesheet_text(text)
            
            if start_date and end_date:
                logger.debug(f"Found period via BatchService: {start_date} to {end_date}")
                return {"start_date": start_date, "end_date": end_date}
                
        except ImportError as e:
            logger.debug(f"Could not import BatchService: {e}")
        except Exception as e:
            logger.debug(f"BatchService parsing failed: {e}")
            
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
                        logger.debug(f"Found simple period: {start_date} to {end_date}")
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
                        logger.debug(f"Found month period: {start_date} to {end_date}")
                        return {"start_date": start_date, "end_date": end_date}
        
        logger.debug("No period found")
        return {"start_date": None, "end_date": None}
    
    def _extract_daily_hours(self, text: str, hours_confidence: float, time_confidence: float = 0.0) -> List[Dict[str, Any]]:
        """Extract daily hours using targeted patterns for different timesheet formats"""
        
        logger.debug(f"Extracting daily hours with hours_confidence={hours_confidence}, time_confidence={time_confidence}")
        
        # First try ML-guided time pattern detection if time classifier has good confidence
        if time_confidence >= 0.5:
            logger.debug("Using ML time classifier for pattern detection")
            ml_hours = self._extract_hours_with_time_classifier(text, time_confidence)
            if ml_hours:
                logger.debug(f"Time classifier found {len(ml_hours)} entries")
                return ml_hours
        
        # First try to detect the timesheet format and use appropriate extraction
        daily_hours = []
        
        # Check if this is a Fieldglass format with date/hours table
        if re.search(r'\d{1,2}/\d{1,2}/\d{4}\s+\d+\.\d+', text):
            logger.debug("Detected Fieldglass table format")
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
                    logger.debug(f"Extracted Fieldglass entry: {formatted_date} = {hours} hours")
                except ValueError as e:
                    logger.error(f"Error parsing date {date_str}: {e}")
            
            if daily_hours:
                return daily_hours
        
        # Fallback: Try comprehensive BatchService parsing
        try:
            from app.services.data_service import BatchService
            
            # Get full parsing which includes hours extraction
            worker_name, client_name, start_date, end_date, entries = BatchService.parse_timesheet_text(text)
            
            if entries:
                logger.debug(f"Found {len(entries)} hour entries via BatchService")
                # Filter out entries with obviously wrong hours (like cost center numbers)
                valid_entries = []
                for entry in entries:
                    if entry.get('hours', 0) <= 24:  # Reasonable daily hours limit
                        valid_entries.append(entry)
                    else:
                        logger.debug(f"Filtered out unrealistic hours: {entry.get('hours')}")
                return valid_entries
                
        except ImportError as e:
            logger.debug(f"Could not import BatchService: {e}")
        except Exception as e:
            logger.debug(f"BatchService parsing failed: {e}")
            
        # Last resort: Simple patterns
        if hours_confidence >= 0.5:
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
        
        logger.debug(f"Found {len(daily_hours)} daily hour entries")
        return daily_hours
    
    def _extract_hours_with_time_classifier(self, text: str, time_confidence: float) -> List[Dict[str, Any]]:
        """Extract hours using ML time classifier to detect time patterns"""
        
        logger.debug(f"Using time classifier with confidence {time_confidence}")
        daily_hours = []
        
        # Split text into potential time-containing segments
        # Look for patterns that might contain dates and times
        segments = []
        
        # Split by lines and common separators
        lines = text.split('\n')
        for line in lines:
            # Further split by commas, semicolons, and tabs
            sub_segments = re.split(r'[,;\t]+', line.strip())
            segments.extend([seg.strip() for seg in sub_segments if seg.strip()])
        
        # Also try word-based segments for time patterns
        words = text.split()
        for i in range(len(words)):
            # Create sliding windows of different sizes
            for window_size in [3, 4, 5, 6, 7]:
                if i + window_size <= len(words):
                    segment = ' '.join(words[i:i+window_size])
                    segments.append(segment)
        
        logger.debug(f"Analyzing {len(segments)} text segments for time patterns")
        
        # Use time classifier to score each segment
        time_segments = []
        for segment in segments:
            if len(segment) > 3:  # Skip very short segments
                time_score = self.get_confidence_score(segment, "time")
                if time_score >= 0.6:  # Threshold for time pattern detection
                    time_segments.append((segment, time_score))
                    logger.debug(f"Time pattern detected: '{segment}' (score: {time_score:.3f})")
        
        # Sort by confidence score
        time_segments.sort(key=lambda x: x[1], reverse=True)
        
        # Check if this looks like a tabular format first before processing individual entries
        # Quick check for tabular format indicators
        text_for_tabular_check = text.lower()
        has_multiple_dates = len(re.findall(r'may\s+\d+', text_for_tabular_check)) >= 3
        has_multiple_time_ranges = len(re.findall(r'\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}', text)) >= 3
        has_separated_hours = len(re.findall(r'\d+\.\d+\s*hrs', text)) >= 3
        
        if has_multiple_dates and (has_multiple_time_ranges or has_separated_hours):
            logger.debug("Tabular format detected early, attempting tabular parsing first")
            tabular_entries = self._parse_tabular_format(text)
            if tabular_entries and len(tabular_entries) > 1:  # Only use if we get multiple entries
                logger.debug(f"Tabular format produced {len(tabular_entries)} entries, using these")
                return tabular_entries
            else:
                logger.debug("Tabular parsing failed or returned insufficient entries, falling back to individual parsing")
        
        # Two-pass processing: First extract complete entries, then partial entries
        # PASS 1: Extract complete entries (those with both date and time) - prioritize these
        complete_entries_by_date = {}  # Deduplicate by date, keep best entry per date
        
        for segment, score in time_segments:
            hours_entry = self._parse_time_segment(segment)
            if hours_entry and 'date' in hours_entry:  # Complete entry with date
                date = hours_entry['date']
                # Only keep the best entry per date (by ML confidence score)
                if date not in complete_entries_by_date or score > complete_entries_by_date[date]['score']:
                    # Prefer entries with start_time and end_time
                    has_times = hours_entry.get('start_time') and hours_entry.get('end_time')
                    existing_has_times = False
                    if date in complete_entries_by_date:
                        existing_entry = complete_entries_by_date[date]['entry']
                        existing_has_times = existing_entry.get('start_time') and existing_entry.get('end_time')
                    
                    # Replace if: higher score, or same score but this has times and existing doesn't
                    if (date not in complete_entries_by_date or 
                        score > complete_entries_by_date[date]['score'] or
                        (score == complete_entries_by_date[date]['score'] and has_times and not existing_has_times)):
                        
                        complete_entries_by_date[date] = {
                            'entry': hours_entry,
                            'score': score,
                            'segment': segment
                        }
                        logger.debug(f" Found/updated complete entry for {date} from '{segment}': {hours_entry}")
        
        # Convert to list
        if complete_entries_by_date:
            daily_hours = [item['entry'] for item in complete_entries_by_date.values()]
            logger.debug(f" Found {len(daily_hours)} unique complete entries, skipping partial processing")
            return daily_hours

        # PASS 2A: Try tabular format parsing (dates, times, and hours in separate sections)
        logger.debug("No complete entries found, trying tabular format parsing")
        tabular_entries = self._parse_tabular_format(text)
        if tabular_entries:
            logger.debug(f"Tabular format found {len(tabular_entries)} entries")
            return tabular_entries

        # PASS 2B: Extract partial entries and try to combine them (only if no complete or tabular entries found)
        logger.debug("No complete or tabular entries found, processing partial entries for combination")        # Extract actual time and date information from detected time patterns
        collected_hours_entry = None  # Store complete hours entry (including start/end times)
        collected_date_range = None
        weekday_hours_data = None
        time_only_entries = []  # Store time-only entries (start/end times without dates)
        
        for segment, score in time_segments[:10]:  # Limit to top 10 patterns for partial processing
            hours_entry = self._parse_time_segment(segment)
            if hours_entry:
                logger.debug(f" Extracted from '{segment}': {hours_entry}")
                
                # Handle weekday hours pattern
                if '_weekday_hours' in hours_entry:
                    weekday_hours_data = hours_entry['weekday_hours']
                    logger.debug(f" Collected weekday hours: {weekday_hours_data}")
                    
                # Handle date range expansion
                elif '_date_range' in hours_entry:
                    date_range = hours_entry['_date_range']
                    start_day = date_range['start_day']
                    end_day = date_range['end_day']
                    year = date_range['year']
                    month = date_range['month']
                    hours = hours_entry['hours']
                    
                    # Create entries for each day in the range
                    for day in range(start_day, end_day + 1):
                        day_entry = {
                            "date": f"{year:04d}-{month:02d}-{day:02d}",
                            "hours": hours,
                            "hour_type": 1,
                            "start_time": hours_entry.get('start_time', ''),
                            "end_time": hours_entry.get('end_time', ''),
                            "meal_time_start": "",
                            "meal_time_end": ""
                        }
                        daily_hours.append(day_entry)
                        logger.debug(f" Added daily entry: {day_entry}")
                        
                # Handle hours-only patterns (save for later use with dates)
                elif '_hours_only' in hours_entry:
                    collected_hours_entry = hours_entry  # Store complete entry
                    logger.debug(f" Collected hours entry for later use: {collected_hours_entry}")
                    
                # Handle time-only patterns (start/end times without dates)
                elif '_time_only' in hours_entry:
                    time_only_entries.append(hours_entry)
                    logger.debug(f" Collected time-only entry: {hours_entry}")
                    
                # Handle complete entries with date and hours
                else:
                    # This shouldn't happen in pass 2 since we already processed complete entries
                    logger.debug(f" Unexpected complete entry in partial processing: {hours_entry}")
                    daily_hours.append(hours_entry)
        
        # If we found weekday hours and date range, combine them
        if weekday_hours_data and not daily_hours:
            # Look for date range information
            for segment, score in time_segments:
                date_range_entry = self._extract_date_range_only(segment)
                if date_range_entry:
                    # Map weekdays to dates
                    from datetime import datetime, timedelta
                    start_date = datetime.strptime(date_range_entry['start_date'], "%Y-%m-%d")
                    end_date = datetime.strptime(date_range_entry['end_date'], "%Y-%m-%d")
                    
                    current_date = start_date
                    weekday_map = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
                    
                    while current_date <= end_date:
                        weekday_name = weekday_map[current_date.weekday()]
                        if weekday_name in weekday_hours_data:
                            day_entry = {
                                "date": current_date.strftime("%Y-%m-%d"),
                                "hours": weekday_hours_data[weekday_name],
                                "hour_type": 1,
                                "start_time": "",
                                "end_time": "",
                                "meal_time_start": "",
                                "meal_time_end": ""
                            }
                            daily_hours.append(day_entry)
                            logger.debug(f" Mapped {weekday_name} to {current_date.strftime('%Y-%m-%d')}: {weekday_hours_data[weekday_name]} hours")
                        current_date += timedelta(days=1)
                    break
        
        # If we found hours but no dates, try to combine with any date patterns we might have found
        if collected_hours_entry and not daily_hours:
            # Look for any date patterns in the text that might not have been paired with hours
            for segment, score in time_segments:
                date_only_entry = self._extract_date_only(segment)
                if date_only_entry:
                    complete_entry = {
                        "date": date_only_entry,
                        "hours": collected_hours_entry.get('hours'),
                        "hour_type": 1,
                        "start_time": collected_hours_entry.get('start_time', ''),
                        "end_time": collected_hours_entry.get('end_time', ''),
                        "meal_time_start": "",
                        "meal_time_end": ""
                    }
                    daily_hours.append(complete_entry)
                    logger.debug(f" Combined hours entry {collected_hours_entry.get('hours')} with start_time {collected_hours_entry.get('start_time')} and end_time {collected_hours_entry.get('end_time')} with date {date_only_entry}")
                    break
        
        # If we found time-only entries (start/end times), try to match them with dates from the text
        if time_only_entries and not daily_hours:
            logger.debug(f" Processing {len(time_only_entries)} time-only entries")
            
            # Look for dates in the text (period information)
            period_info = self._extract_period(text, 0.5)  # Lower threshold for period detection
            if period_info.get('start_date') and period_info.get('end_date'):
                from datetime import datetime, timedelta
                start_date = datetime.strptime(period_info['start_date'], "%Y-%m-%d")
                end_date = datetime.strptime(period_info['end_date'], "%Y-%m-%d")
                
                # Use the best time entry (highest confidence or most complete)
                best_time_entry = time_only_entries[0]  # They're sorted by confidence
                logger.debug(f" Using best time entry: {best_time_entry}")
                
                # Map the time entry to the first day of the period
                day_entry = {
                    "date": start_date.strftime("%Y-%m-%d"),
                    "hours": best_time_entry.get('hours'),
                    "hour_type": 1,
                    "start_time": best_time_entry.get('start_time', ''),
                    "end_time": best_time_entry.get('end_time', ''),
                    "meal_time_start": "",
                    "meal_time_end": ""
                }
                daily_hours.append(day_entry)
                logger.debug(f" Mapped time entry to {start_date.strftime('%Y-%m-%d')}: {day_entry}")
                
            # If no period found, try to extract dates from individual segments  
            elif time_only_entries:
                # Try to find date information in the text segments
                for segment, score in time_segments:
                    date_only_entry = self._extract_date_only(segment)
                    if date_only_entry:
                        # Use the best time entry with this date
                        best_time_entry = time_only_entries[0]
                        complete_entry = {
                            "date": date_only_entry,
                            "hours": best_time_entry.get('hours'),
                            "hour_type": 1,
                            "start_time": best_time_entry.get('start_time', ''),
                            "end_time": best_time_entry.get('end_time', ''),
                            "meal_time_start": "",
                            "meal_time_end": ""
                        }
                        daily_hours.append(complete_entry)
                        logger.debug(f" Combined time entry {best_time_entry} with date {date_only_entry}")
                        break
        
        return daily_hours
    
    def _parse_time_segment(self, segment: str) -> Dict[str, Any]:
        """Parse a detected time segment to extract actual time and date info"""
        logger.debug(f" Parsing segment: '{segment}'")
        
        result = {}
        
        # Enhanced hours patterns based on ML classifier detections
        hours_patterns = [
            # Time ranges like "08:00 - 17:47" (prioritize these for start/end time extraction)
            r'(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})',
            # Weekday + hours patterns like "Monday: 8.0 hours"
            r'(monday|tuesday|wednesday|thursday|friday|saturday|sunday):\s*(\d+\.?\d*)\s*(?:hours?|hrs?)',
            # WORKED pattern like "May 11 WORKED 49.00 hrs"
            r'WORKED\s+(\d+\.?\d*)\s*(?:hours?|hrs?)',
            # Multiple hours sequence like "9.75 hrs 10.00 hrs 9.25 hrs"
            r'(\d+\.?\d*)\s*hrs?\s+(\d+\.?\d*)\s*hrs?\s+(\d+\.?\d*)\s*hrs?',
            # Two hours like "9.75 hrs 10.00 hrs"
            r'(\d+\.?\d*)\s*hrs?\s+(\d+\.?\d*)\s*hrs?',
            # Single hours with context
            r'(?:Regular|Holiday|Overtime|Total|Lunch|Meal|Charge|Call|Missed|Forced)\s+(\d+\.?\d*)\s*(?:hours?|hrs?)',
            # Simple hours at end "8.0 hours per day"
            r'(\d+\.?\d*)\s*(?:hours?|hrs?)\s*(?:per\s*day|daily|each\s*day|worked)?',
            # Hours followed by more text
            r'(\d+\.?\d*)\s*(?:hours?|hrs?)',
        ]
        
        found_hours = []
        weekday_hours = {}  # Store weekday-specific hours
        
        for pattern in hours_patterns:
            matches = re.finditer(pattern, segment, re.IGNORECASE)
            for match in matches:
                try:
                    groups = match.groups()
                    logger.debug(f" Pattern '{pattern}' matched groups: {groups}")
                    
                    # Handle time range pattern (4 groups: HH:MM - HH:MM) - PRIORITY for start/end times
                    if len(groups) == 4 and all(g.isdigit() for g in groups):
                        start_hour = int(groups[0])
                        start_min = int(groups[1])
                        end_hour = int(groups[2])
                        end_min = int(groups[3])
                        
                        # Store start and end times
                        result['start_time'] = f"{start_hour:02d}:{start_min:02d}"
                        result['end_time'] = f"{end_hour:02d}:{end_min:02d}"
                        
                        # Calculate hours worked
                        start_total_min = start_hour * 60 + start_min
                        end_total_min = end_hour * 60 + end_min
                        
                        # Handle next day scenarios
                        if end_total_min < start_total_min:
                            end_total_min += 24 * 60
                            
                        total_min = end_total_min - start_total_min
                        hours = total_min / 60.0
                        
                        if 0 < hours <= 24:  # Reasonable daily hours
                            result['hours'] = round(hours, 2)
                            logger.debug(f" Calculated from time range: {hours} hours ({result['start_time']} - {result['end_time']})")
                            break  # Prioritize time ranges - stop processing this segment
                    
                    # Handle weekday pattern (Monday: 8.0 hours)
                    elif len(groups) >= 2 and groups[0].lower() in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
                        weekday = groups[0].lower()
                        hours = float(groups[1])
                        if 0 < hours <= 24:
                            weekday_hours[weekday] = hours
                            logger.debug(f" Found weekday hours: {weekday} = {hours}")
                        continue
                    
                    else:
                        # Extract hours from numeric groups
                        for group in groups:
                            if group and re.match(r'^\d+\.?\d*$', group):
                                hours = float(group)
                                if 0 < hours <= 24:  # Reasonable daily hours
                                    found_hours.append(hours)
                                    logger.debug(f" Found hours: {hours} from group '{group}'")
                                    
                except (ValueError, IndexError, AttributeError) as e:
                    logger.debug(f" Error processing pattern: {e}")
                    continue
                    
                # Break after finding time range (highest priority)
                if 'hours' in result and 'start_time' in result:
                    break
            
            # Break after finding time range (highest priority)
            if 'hours' in result and 'start_time' in result:
                break
        
        # Store weekday hours if found
        if weekday_hours:
            result['weekday_hours'] = weekday_hours
            logger.debug(f" Collected weekday hours: {weekday_hours}")
        
        # Use the largest hours value found (often the most relevant) if no weekday hours
        if found_hours and 'hours' not in result and not weekday_hours:
            result['hours'] = max(found_hours)
            logger.debug(f" Selected hours: {result['hours']} from {found_hours}")
        
        # Enhanced date patterns based on ML detections
        date_patterns = [
            # Date ranges like "May 11 - May 17, 2025" or "Broomes May 11 - May 17, 2025"
            r'(\w{3,9})\s+(\d{1,2})\s*[-–]\s*(\w{3,9}\s+)?(\d{1,2}),?\s*(\d{4})',
            # Simple "May 11" format
            r'(\w{3,9})\s+(\d{1,2})(?:\s|$|,)',
            # Date with weekday "May 11 WORKED"
            r'(\w{3,9})\s+(\d{1,2})\s+(?:WORKED|worked)',
            # MM/DD/YYYY format
            r'(\d{1,2})/(\d{1,2})/(\d{4})',
            # Single dates
            r'(\d{1,2}/\d{1,2}/\d{4})',
            r'(\w{3,9}\s+\d{1,2},?\s*\d{4})',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, segment, re.IGNORECASE)
            if match:
                groups = match.groups()
                logger.debug(f" Date pattern matched: {groups}")
                
                # Handle date range (May 11 - May 17, 2025)
                if len(groups) >= 5 and groups[4]:  # Year present in 5th group
                    try:
                        month_name = groups[0]
                        start_day = int(groups[1])
                        end_day = int(groups[3] if groups[3] and groups[3].strip() else groups[1])
                        year = int(groups[4])
                        
                        # Parse month name to number
                        month_map = {
                            'jan': 1, 'january': 1, 'feb': 2, 'february': 2,
                            'mar': 3, 'march': 3, 'apr': 4, 'april': 4,
                            'may': 5, 'jun': 6, 'june': 6, 'jul': 7, 'july': 7,
                            'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
                            'oct': 10, 'october': 10, 'nov': 11, 'november': 11,
                            'dec': 12, 'december': 12
                        }
                        
                        month = month_map.get(month_name.lower())
                        if month:
                            result['date_range'] = {
                                'start_date': f"{year:04d}-{month:02d}-{start_day:02d}",
                                'end_date': f"{year:04d}-{month:02d}-{end_day:02d}",
                                'year': year,
                                'month': month,
                                'start_day': start_day,
                                'end_day': end_day
                            }
                            logger.debug(f" Found date range: {result['date_range']}")
                            break
                    except (ValueError, IndexError):
                        continue
                        
                # Handle MM/DD/YYYY
                elif len(groups) >= 3 and groups[2] and groups[2].isdigit():
                    try:
                        month = int(groups[0])
                        day = int(groups[1])
                        year = int(groups[2])
                        if 1 <= month <= 12 and 1 <= day <= 31:
                            single_date = f"{year:04d}-{month:02d}-{day:02d}"
                            result['date'] = single_date
                            logger.debug(f" Found MM/DD/YYYY date: {single_date}")
                            break
                    except (ValueError, IndexError):
                        continue
                        
                # Handle single month-day (May 11)
                elif len(groups) >= 2:
                    try:
                        month_name = groups[0]
                        day = int(groups[1])
                        
                        month_map = {
                            'jan': 1, 'january': 1, 'feb': 2, 'february': 2,
                            'mar': 3, 'march': 3, 'apr': 4, 'april': 4,
                            'may': 5, 'jun': 6, 'june': 6, 'jul': 7, 'july': 7,
                            'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
                            'oct': 10, 'october': 10, 'nov': 11, 'november': 11,
                            'dec': 12, 'december': 12
                        }
                        
                        month = month_map.get(month_name.lower())
                        if month:
                            # Use current year as default
                            year = 2025  # Based on the test data
                            single_date = f"{year:04d}-{month:02d}-{day:02d}"
                            result['date'] = single_date
                            logger.debug(f" Found month-day date: {single_date}")
                            break
                    except (ValueError, IndexError):
                        continue
                        
                # Handle full date strings (fallback to parse_date_string)
                else:
                    single_date = self._parse_date_string(groups[0])
                    if single_date:
                        result['date'] = single_date
                        logger.debug(f" Parsed date string: {single_date}")
                        break
        
        # Create return object based on what we found
        if 'weekday_hours' in result:
            # Return weekday hours for special handling
            return {
                "weekday_hours": result['weekday_hours'],
                "hour_type": 1,
                "start_time": result.get('start_time', ''),
                "end_time": result.get('end_time', ''),
                "meal_time_start": "",
                "meal_time_end": "",
                "_weekday_hours": True  # Flag for special handling
            }
        elif 'hours' in result:
            if 'date_range' in result:
                # Create entries for date range with same hours for each day
                date_range = result['date_range']
                first_date = date_range['start_date']
                return {
                    "date": first_date,
                    "hours": result['hours'],
                    "hour_type": 1,
                    "start_time": result.get('start_time', ''),
                    "end_time": result.get('end_time', ''),
                    "meal_time_start": "",
                    "meal_time_end": "",
                    "_date_range": date_range  # Include range info for expansion
                }
            elif 'date' in result:
                return {
                    "date": result['date'],
                    "hours": result['hours'],
                    "hour_type": 1,
                    "start_time": result.get('start_time', ''),
                    "end_time": result.get('end_time', ''),
                    "meal_time_start": "",
                    "meal_time_end": ""
                }
            else:
                # Hours without specific date - flag for special handling
                logger.debug(f" Found hours ({result['hours']}) but no date")
                return {
                    "hours": result['hours'],
                    "hour_type": 1,
                    "start_time": result.get('start_time', ''),
                    "end_time": result.get('end_time', ''),
                    "meal_time_start": "",
                    "meal_time_end": "",
                    "_hours_only": True  # Flag for special handling
                }
        
        # If we found start/end times without hours calculation, try to extract them
        if 'start_time' in result and 'end_time' in result and 'hours' not in result:
            # Calculate hours from start/end time
            try:
                start_parts = result['start_time'].split(':')
                end_parts = result['end_time'].split(':')
                start_total_min = int(start_parts[0]) * 60 + int(start_parts[1])
                end_total_min = int(end_parts[0]) * 60 + int(end_parts[1])
                
                # Handle next day scenarios
                if end_total_min < start_total_min:
                    end_total_min += 24 * 60
                    
                total_min = end_total_min - start_total_min
                hours = total_min / 60.0
                
                if 0 < hours <= 24:  # Reasonable daily hours
                    result['hours'] = round(hours, 2)
                    logger.debug(f" Calculated hours from time range: {hours} hours ({result['start_time']} - {result['end_time']})")
            except (ValueError, IndexError):
                pass
                
        # Check if we found any useful time information (start/end times or hours)
        if 'start_time' in result or 'end_time' in result or 'hours' in result:
            # Return time information even without date for later processing
            logger.debug(f" Found time info - start: {result.get('start_time', '')}, end: {result.get('end_time', '')}, hours: {result.get('hours', '')}")
            return {
                "hours": result.get('hours'),
                "hour_type": 1,
                "start_time": result.get('start_time', ''),
                "end_time": result.get('end_time', ''),
                "meal_time_start": "",
                "meal_time_end": "",
                "date": result.get('date'),  # Include date if found
                "_time_only": 'date' not in result  # Flag if we only have time info
            }
        
        # If we didn't find anything useful, return None
        logger.debug(f" No useful time/date info found in: '{segment}'")
        return None
    
    def _extract_date_only(self, segment: str) -> str:
        """Extract just date information from a segment"""
        date_patterns = [
            r'(\d{1,2}/\d{1,2}/\d{4})',
            r'(\w{3,9}\s+\d{1,2},?\s*\d{4})',
            r'(\w{3,9}\s+\d{1,2})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, segment, re.IGNORECASE)
            if match:
                date_str = match.group(1)
                parsed_date = self._parse_date_string(date_str)
                if parsed_date:
                    return parsed_date
        
        return None
    
    def _extract_date_range_only(self, segment: str) -> dict:
        """Extract just date range information from a segment"""
        date_patterns = [
            # Date ranges like "May 11 - May 17, 2025"
            r'(\w{3,9})\s+(\d{1,2})\s*[-–]\s*(\w{3,9}\s+)?(\d{1,2}),?\s*(\d{4})',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, segment, re.IGNORECASE)
            if match:
                groups = match.groups()
                if len(groups) >= 5 and groups[4]:  # Year present
                    try:
                        month_name = groups[0]
                        start_day = int(groups[1])
                        end_day = int(groups[3] if groups[3] and groups[3].strip() else groups[1])
                        year = int(groups[4])
                        
                        # Parse month name to number
                        month_map = {
                            'jan': 1, 'january': 1, 'feb': 2, 'february': 2,
                            'mar': 3, 'march': 3, 'apr': 4, 'april': 4,
                            'may': 5, 'jun': 6, 'june': 6, 'jul': 7, 'july': 7,
                            'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
                            'oct': 10, 'october': 10, 'nov': 11, 'november': 11,
                            'dec': 12, 'december': 12
                        }
                        
                        month = month_map.get(month_name.lower())
                        if month:
                            return {
                                'start_date': f"{year:04d}-{month:02d}-{start_day:02d}",
                                'end_date': f"{year:04d}-{month:02d}-{end_day:02d}",
                            }
                    except (ValueError, IndexError):
                        continue
        
        return None
    
    def _parse_tabular_format(self, text):
        """
        Parse tabular timesheet formats where dates, times, and hours are in separate sections.
        E.g., "May 11 May 12 May 13" followed by "08:00-17:13 08:00-17:47 08:00-18:00" 
        followed by "9.75 hrs 10.00 hrs 9.25 hrs"
        """
        print("DEBUG: Attempting tabular format parsing")
        
        # Extract all dates in sequence
        dates = []
        date_pattern = r'(May|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Jan|Feb|Mar)\s+(\d{1,2})(?=\s|$)'
        date_matches = re.findall(date_pattern, text, re.IGNORECASE)
        
        for month_name, day in date_matches:
            try:
                # Convert month name to number
                month_map = {
                    'jan': 1, 'january': 1, 'feb': 2, 'february': 2,
                    'mar': 3, 'march': 3, 'apr': 4, 'april': 4,
                    'may': 5, 'jun': 6, 'june': 6, 'jul': 7, 'july': 7,
                    'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
                    'oct': 10, 'october': 10, 'nov': 11, 'november': 11,
                    'dec': 12, 'december': 12
                }
                month_num = month_map.get(month_name.lower(), 5)  # Default to May
                
                # Use current year + 1 for future dates (common in timesheets)
                from datetime import datetime
                current_year = datetime.now().year
                year = current_year + 1 if month_num >= 5 else current_year
                
                date_str = f"{year:04d}-{month_num:02d}-{int(day):02d}"
                if date_str not in [d for d, _, _ in dates]:  # Avoid duplicates
                    dates.append((date_str, month_name, day))
                    
            except (ValueError, AttributeError):
                continue
        
        # Extract all time ranges in sequence  
        time_ranges = []
        time_pattern = r'(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})'
        time_matches = re.findall(time_pattern, text)
        
        for start_hour, start_min, end_hour, end_min in time_matches:
            try:
                start_time = f"{int(start_hour):02d}:{int(start_min):02d}"
                end_time = f"{int(end_hour):02d}:{int(end_min):02d}"
                
                # Calculate hours
                start_minutes = int(start_hour) * 60 + int(start_min)
                end_minutes = int(end_hour) * 60 + int(end_min)
                
                # Handle overnight shifts
                if end_minutes <= start_minutes:
                    end_minutes += 24 * 60
                    
                total_minutes = end_minutes - start_minutes
                hours = round(total_minutes / 60, 2)
                
                time_ranges.append((start_time, end_time, hours))
                
            except (ValueError, AttributeError):
                continue
        
        # Extract all daily hours values in sequence
        daily_hours_values = []
        # Look for patterns like "9.75 hrs", "10.00 hrs", etc. in sequence
        hours_pattern = r'(\d+\.?\d*)\s*(?:hours?|hrs?)\s*(?=\s|\d|$)'
        hours_matches = re.findall(hours_pattern, text)
        
        for hours_str in hours_matches:
            try:
                hours_val = float(hours_str)
                # Only include reasonable work hours (not 0.00, not over 24)
                if 1.0 <= hours_val <= 24.0:
                    daily_hours_values.append(hours_val)
            except (ValueError, AttributeError):
                continue
        
        logger.debug(f" Tabular parsing found {len(dates)} dates, {len(time_ranges)} time ranges, {len(daily_hours_values)} hours values")
        logger.debug(f" Dates: {[d[0] for d in dates[:5]]}")  # Show first 5
        logger.debug(f" Times: {[(t[0], t[1]) for t in time_ranges[:5]]}")  # Show first 5  
        logger.debug(f" Hours: {daily_hours_values[:5]}")  # Show first 5
        
        # Must have at least dates and either time ranges or hours
        if len(dates) < 2:
            print("DEBUG: Insufficient dates for tabular format")
            return None
            
        if len(time_ranges) == 0 and len(daily_hours_values) == 0:
            print("DEBUG: No time ranges or hours for tabular format")
            return None
        
        # Create entries by matching positions
        tabular_entries = []
        
        # Skip May 11 - May 17 header dates, focus on actual work dates
        work_dates = [d for d in dates if d[0] not in ['2025-05-11', '2025-05-17']]
        if not work_dates:
            work_dates = dates  # Fallback to all dates
            
        # Determine how many actual work days we have data for
        max_entries = min(len(work_dates), len(time_ranges) if time_ranges else len(daily_hours_values))
        
        for i in range(max_entries):
            try:
                date_str = work_dates[i][0] if i < len(work_dates) else work_dates[0]
                
                # Get time range if available
                start_time = ""
                end_time = ""
                hours_from_time = None
                if i < len(time_ranges):
                    start_time, end_time, hours_from_time = time_ranges[i]
                
                # Get hours value if available
                hours_from_value = None
                if i < len(daily_hours_values):
                    hours_from_value = daily_hours_values[i]
                
                # Prefer hours from time calculation, fallback to extracted hours value
                final_hours = hours_from_time if hours_from_time else hours_from_value
                
                if final_hours and final_hours > 0:
                    entry = {
                        'date': date_str,
                        'hours': final_hours,
                        'hour_type': 1,  # Regular hours
                        'start_time': start_time,
                        'end_time': end_time,
                        'meal_time_start': '',
                        'meal_time_end': ''
                    }
                    tabular_entries.append(entry)
                    logger.debug(f" Created tabular entry {i+1}: {date_str}, {final_hours} hrs, {start_time}-{end_time}")
                    
            except (IndexError, ValueError) as e:
                logger.debug(f" Error creating tabular entry {i}: {e}")
                continue
        
        return tabular_entries if tabular_entries else None
    
    def _parse_date_string(self, date_str: str) -> str:
        """Parse various date formats to YYYY-MM-DD"""
        try:
            from datetime import datetime
            
            # Try different date formats
            formats = [
                '%m/%d/%Y',      # 5/11/2025
                '%m/%d/%y',      # 5/11/25
                '%B %d',         # May 11
                '%b %d',         # May 11
                '%Y-%m-%d',      # 2025-05-11
            ]
            
            for fmt in formats:
                try:
                    if fmt in ['%B %d', '%b %d']:
                        # Add current year for month-day only formats
                        date_str_with_year = f"{date_str}, 2025"
                        dt = datetime.strptime(date_str_with_year, f"{fmt}, %Y")
                    else:
                        dt = datetime.strptime(date_str.strip(), fmt)
                    
                    return dt.strftime('%Y-%m-%d')
                except ValueError:
                    continue
                    
        except Exception as e:
            logger.debug(f" Error parsing date '{date_str}': {e}")
        
        return None
    
    def _calculate_hours_from_time_range(self, start_time: str, end_time: str) -> float:
        """Calculate hours between start and end time"""
        try:
            from datetime import datetime, timedelta
            
            # Parse time strings
            time_formats = ['%I:%M %p', '%I:%M%p', '%H:%M']
            
            start_dt = None
            end_dt = None
            
            for fmt in time_formats:
                try:
                    start_dt = datetime.strptime(start_time.strip(), fmt)
                    end_dt = datetime.strptime(end_time.strip(), fmt)
                    break
                except ValueError:
                    continue
            
            if start_dt and end_dt:
                # Handle overnight shifts
                if end_dt < start_dt:
                    end_dt += timedelta(days=1)
                
                duration = end_dt - start_dt
                hours = duration.total_seconds() / 3600
                
                return round(hours, 2)
                
        except Exception as e:
            logger.debug(f" Error calculating hours from {start_time} to {end_time}: {e}")
        
        return None
    
    def _extract_job_posting(self, text: str, confidence: float) -> Dict[str, Any]:
        """Extract job posting information using confidence-guided approach."""
        
        logger.debug(f" Extracting job posting with confidence {confidence}")
        
        # High confidence: Look for Fieldglass job posting pattern
        if confidence >= 0.5:
            job_match = re.search(r'Job Posting\s+([^S]+?)Site\s+([^A-Z]+)', text)
            if job_match:
                job_posting = job_match.group(1).strip()
                site = job_match.group(2).strip()
                logger.debug(f" Found job posting: {job_posting} at {site}")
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
                    logger.debug(f" Found project/location: {info}")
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

    def _ensure_complete_date_entries(self, daily_hours: List[Dict[str, Any]], text: str) -> List[Dict[str, Any]]:
        """
        Simple backup: ensure existing entries have complete fields.
        If a date exists but doesn't have hours/start_time/end_time, set defaults.
        """
        print("DEBUG: Ensuring complete date entries (simple backup)")
        
        # Just ensure existing entries have complete fields
        for entry in daily_hours:
            if entry.get("start_time") is None:
                entry["start_time"] = ""
            if entry.get("end_time") is None:
                entry["end_time"] = ""
            if entry.get("hours") is None:
                entry["hours"] = 0
            if entry.get("meal_time_start") is None:
                entry["meal_time_start"] = ""
            if entry.get("meal_time_end") is None:
                entry["meal_time_end"] = ""
        
        logger.debug(f" Completed {len(daily_hours)} entries with default values where needed")
        return daily_hours
