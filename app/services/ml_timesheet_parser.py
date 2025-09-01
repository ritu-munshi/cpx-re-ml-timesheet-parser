"""
ML-based timesheet parser to replace complex regex patterns
Uses various ML approaches: NER, clustering, classification, and pattern recognition
"""

import re
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans, DBSCAN
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import joblib
import spacy
from dateutil import parser as date_parser
import structlog
import sys
import os

# Add root directory to path for production ML extractor import
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from production_ml_extractor import ProductionMLExtractor

logger = structlog.get_logger("app.services.ml_timesheet_parser")

@dataclass
class TimesheetData:
    """Structured timesheet data"""
    worker_name: str
    client_name: str
    start_date: str
    end_date: str
    entries: List[Dict]
    confidence_score: float = 0.0

@dataclass
class ExtractedEntity:
    """Entity extracted from text"""
    text: str
    label: str
    confidence: float
    start_pos: int
    end_pos: int

class MLTimesheetParser:
    """ML-based timesheet parser using multiple techniques"""
    
    def __init__(self):
        self.nlp = None
        self.vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.date_classifier = LogisticRegression()
        self.time_classifier = LogisticRegression()
        self.hours_classifier = RandomForestClassifier(n_estimators=100)
        self.name_classifier = LogisticRegression()  # Add name classifier for Vision API
        self.name_extractor = None
        self.trained = False
        
        # Initialize production ML extractor
        self.production_ml_extractor = None
        try:
            logger.info("🤖 Initializing Production ML Extractor...")
            self.production_ml_extractor = ProductionMLExtractor(model_dir="ml_models")
            if self.production_ml_extractor.is_loaded:
                logger.info("✅ Production ML Extractor loaded successfully")
            else:
                logger.warning("⚠ Production ML Extractor failed to load models")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Production ML Extractor: {e}")
            self.production_ml_extractor = None
        
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize ML models and load spaCy"""
        try:
            self.nlp = spacy.load("en_core_web_sm")
            logger.info("Loaded spaCy model successfully")
        except OSError:
            logger.warning("spaCy model not found, using basic tokenization")
            self.nlp = None
        
        # Try to load pre-trained models
        self._load_pretrained_models()
        
        # Initialize with basic training data if no pre-trained models
        if not self.trained:
            self._setup_basic_training_data()
    
    def _load_pretrained_models(self):
        """Load pre-trained models from disk if available"""
        import os
        model_dir = "ml_models"
        
        if not os.path.exists(model_dir):
            logger.info("No pre-trained models directory found")
            return
        
        try:
            import joblib
            
            # Load vectorizer
            vectorizer_path = os.path.join(model_dir, 'vectorizer.pkl')
            if os.path.exists(vectorizer_path):
                self.vectorizer = joblib.load(vectorizer_path)
                logger.info("Loaded pre-trained vectorizer")
            
            # Load classifiers
            model_files = {
                'date_classifier': 'date_classifier.pkl',
                'time_classifier': 'time_classifier.pkl', 
                'hours_classifier': 'hours_classifier.pkl',
                'name_classifier': 'name_classifier.pkl'
            }
            
            loaded_count = 0
            for attr_name, filename in model_files.items():
                model_path = os.path.join(model_dir, filename)
                if os.path.exists(model_path):
                    setattr(self, attr_name, joblib.load(model_path))
                    loaded_count += 1
            
            if loaded_count > 0:
                self.trained = True
                logger.info(f"Loaded {loaded_count} pre-trained models")
                
                # Load metadata if available
                metadata_path = os.path.join(model_dir, 'metadata.json')
                if os.path.exists(metadata_path):
                    import json
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                    logger.info(f"Models trained on: {metadata.get('training_date', 'unknown')}")
            
        except Exception as e:
            logger.warning(f"Failed to load pre-trained models: {e}")
            logger.info("Will use basic training data instead")
    
    def _setup_basic_training_data(self):
        """Setup basic training data for classifiers with Vision API patterns"""
        # Enhanced patterns including Vision API format
        date_patterns = [
            # Standard formats
            ("05/01/2024", 1), ("May 1, 2024", 1), ("2024-05-01", 1),
            ("week ending 05/07/2024", 1), ("period: 05/01 - 05/07", 1),
            # Vision API formats
            ("Period\n2025-07-14 to 2025-07-20", 1),
            ("Period\n2025-08-04 to 2025-08-08", 1),
            ("2025-07-14 to 2025-07-20", 1),
            ("Period 2025-07-14 to 2025-07-20", 1),
            # Non-date patterns
            ("random text", 0), ("worker name", 0), ("8.5 hours", 0),
            ("Time In: 7:00 AM", 0), ("Branch, Jordan", 0)
        ]
        
        time_patterns = [
            # Standard formats
            ("8:00 AM", 1), ("08:00", 1), ("8:30 PM", 1), ("20:30", 1),
            ("start: 9:00", 1), ("end: 17:00", 1), ("meal: 12:00-13:00", 1),
            # Vision API labeled formats
            ("Time In: 7:00 AM", 1), ("Time Out: 3:30 PM", 1),
            ("Meal Start: 12:00 PM", 1), ("Meal End: 12:30 PM", 1),
            ("Time In: 8:15 AM", 1), ("Time Out: 4:45 PM", 1),
            ("Meal Start: 11:30 AM", 1), ("Meal End: 12:15 PM", 1),
            # Non-time patterns
            ("worker name", 0), ("May 15", 0), ("8.5 hours", 0),
            ("Period", 0), ("Branch, Jordan", 0)
        ]
        
        hours_patterns = [
            # Standard formats
            ("8.5 hrs", 1), ("8 hours", 1), ("total: 40.0", 1),
            ("worked 8.25 hours", 1), ("overtime: 2.5", 1),
            # Vision API formats
            ("Hours: 8.00", 1), ("Hours: 8.25", 1), ("Hours: 7.5", 1),
            ("Hours: 0.00", 1), ("Hours: 4.75", 1),
            # Non-hours patterns
            ("worker name", 0), ("May 15", 0), ("8:00 AM", 0),
            ("Time In:", 0), ("Period", 0)
        ]
        
        # Name patterns for worker identification
        name_patterns = [
            # Vision API worker formats
            ("Worker\nBranch, Jordan", 1), ("Worker\nSmith, John", 1),
            ("Worker\nJohnson, Mary", 1), ("Worker\nDavis, Robert", 1),
            ("Branch, Jordan(ALUSWK00003935)", 1), ("Smith, John(EMP12345)", 1),
            # Standard name formats
            ("John Smith", 1), ("Mary Johnson", 1), ("Robert Davis", 1),
            ("employee: Jane Doe", 1), ("worker: Mike Wilson", 1),
            # Non-name patterns
            ("Time In:", 0), ("Hours:", 0), ("Period", 0),
            ("Monday", 0), ("8.00", 0), ("2025-07-14", 0)
        ]
        
        # Train enhanced classifiers with Vision API awareness
        try:
            if date_patterns:
                texts, labels = zip(*date_patterns)
                X = self.vectorizer.fit_transform(texts)
                self.date_classifier.fit(X, labels)
                logger.info(f"Trained date classifier with {len(date_patterns)} patterns")
                
            if time_patterns:
                texts, labels = zip(*time_patterns)
                X_time = self.vectorizer.transform(texts)
                self.time_classifier.fit(X_time, labels)
                logger.info(f"Trained time classifier with {len(time_patterns)} patterns")
                
            if hours_patterns:
                texts, labels = zip(*hours_patterns)
                X_hours = self.vectorizer.transform(texts)
                self.hours_classifier.fit(X_hours, labels)
                logger.info(f"Trained hours classifier with {len(hours_patterns)} patterns")
                
            # Add name classifier
            if name_patterns:
                texts, labels = zip(*name_patterns)
                self.name_classifier = LogisticRegression()
                X_names = self.vectorizer.transform(texts)
                self.name_classifier.fit(X_names, labels)
                logger.info(f"Trained name classifier with {len(name_patterns)} patterns")
                
        except Exception as e:
            logger.error(f"Error training classifiers: {e}")
        
        self.trained = True

    def parse_timesheet_ml(self, text: str) -> TimesheetData:
        """Main ML-based parsing method"""
        try:
            logger.info(f"🚀 Starting ML timesheet parsing...")
            
            # Try production ML extractor first if available
            if self.production_ml_extractor and self.production_ml_extractor.is_loaded:
                logger.info(f"🎯 Using Production ML Extractor for parsing...")
                
                # Split text into lines for production ML extractor
                text_lines = [line.strip() for line in text.split('\n') if line.strip()]
                logger.info(f"📝 Processing {len(text_lines)} text lines with Production ML")
                
                # Use production ML extractor
                ml_results = self.production_ml_extractor.extract_from_vision_text(text_lines)
                
                # Convert production ML results to TimesheetData format
                worker_name = ""
                client_name = ""
                entries = []
                
                if ml_results.get('worker_names'):
                    worker_name = ml_results['worker_names'][0]['text']
                    logger.info(f"✅ Production ML extracted worker: '{worker_name}' (conf: {ml_results['worker_names'][0]['confidence']:.3f})")
                
                if ml_results.get('client_names'):
                    client_name = ml_results['client_names'][0]['text']
                    logger.info(f"✅ Production ML extracted client: '{client_name}' (conf: {ml_results['client_names'][0]['confidence']:.3f})")
                
                # Extract dates for date range
                start_date = ""
                end_date = ""
                if ml_results.get('dates'):
                    dates = [item['text'] for item in ml_results['dates']]
                    if dates:
                        start_date = dates[0]
                        end_date = dates[-1] if len(dates) > 1 else dates[0]
                        logger.info(f"✅ Production ML extracted date range: {start_date} to {end_date}")
                
                # Build entries from ML results
                if ml_results.get('times') or ml_results.get('hours'):
                    entry = {
                        'date': start_date,
                        'times': [item['text'] for item in ml_results.get('times', [])],
                        'hours': [item['text'] for item in ml_results.get('hours', [])],
                        'confidence': ml_results.get('confidence_scores', {}).get('total_items_found', 0) / 10.0  # Normalize to 0-1
                    }
                    entries.append(entry)
                    logger.info(f"✅ Production ML created entry with {len(entry['times'])} times and {len(entry['hours'])} hours")
                
                # Calculate overall confidence from ML results
                confidence = ml_results.get('confidence_scores', {}).get('total_items_found', 0) / 20.0  # Normalize to 0-1
                confidence = min(confidence, 1.0)  # Cap at 1.0
                
                logger.info(f"🎯 Production ML parsing complete - confidence: {confidence:.3f}")
                
                return TimesheetData(
                    worker_name=worker_name,
                    client_name=client_name,
                    start_date=start_date,
                    end_date=end_date,
                    entries=entries,
                    confidence_score=confidence
                )
            else:
                logger.warning(f"⚠ Production ML Extractor not available, falling back to legacy ML parsing")
            
            # Fallback to legacy ML parsing if production ML not available
            # Preprocess text
            cleaned_text = self._preprocess_text(text)
            
            # Extract entities using multiple ML approaches
            entities = self._extract_entities_ml(cleaned_text)
            
            # Use clustering to group related information
            clustered_data = self._cluster_timesheet_data(entities, cleaned_text)
            
            # Extract specific timesheet components
            worker_name = self._extract_worker_name_ml(entities, cleaned_text)
            client_name = self._extract_client_name_ml(entities, cleaned_text)
            date_range = self._extract_date_range_ml(entities, cleaned_text)
            entries = self._extract_time_entries_ml(entities, cleaned_text, date_range)
            
            # Calculate confidence score
            confidence = self._calculate_confidence_score(entities, clustered_data)
            
            logger.info(f"🔄 Legacy ML parsing complete - confidence: {confidence:.3f}")
            
            return TimesheetData(
                worker_name=worker_name,
                client_name=client_name,
                start_date=date_range.get('start_date', ''),
                end_date=date_range.get('end_date', ''),
                entries=entries,
                confidence_score=confidence
            )
            
        except Exception as e:
            logger.error(f"❌ Error in ML parsing: {e}")
            return TimesheetData("Unknown", "Unknown", "", "", [], 0.0)
    
    def _preprocess_text(self, text: str) -> str:
        """Clean and normalize text for better ML processing"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Normalize common timesheet terms
        text = re.sub(r'\btime[\s\-_]*in\b', 'time_in', text, flags=re.IGNORECASE)
        text = re.sub(r'\btime[\s\-_]*out\b', 'time_out', text, flags=re.IGNORECASE)
        text = re.sub(r'\bhours?\s*worked\b', 'hours_worked', text, flags=re.IGNORECASE)
        return text.strip()
    
    def _extract_entities_ml(self, text: str) -> List[ExtractedEntity]:
        """Extract entities using spaCy NER and custom classifiers"""
        entities = []
        
        # Use spaCy if available
        if self.nlp:
            doc = self.nlp(text)
            for ent in doc.ents:
                entities.append(ExtractedEntity(
                    text=ent.text,
                    label=ent.label_,
                    confidence=1.0,  # spaCy doesn't provide confidence directly
                    start_pos=ent.start_char,
                    end_pos=ent.end_char
                ))
        
        # Add custom ML-based entity extraction
        entities.extend(self._classify_text_segments(text))
        
        return entities
    
    def _classify_text_segments(self, text: str) -> List[ExtractedEntity]:
        """Classify text segments using trained classifiers"""
        entities = []
        
        if not self.trained:
            return entities
        
        # Split text into segments
        segments = re.split(r'[.!?\n]+', text)
        
        for i, segment in enumerate(segments):
            if not segment.strip():
                continue
                
            try:
                # Vectorize segment
                X = self.vectorizer.transform([segment])
                
                # Classify as date
                if self.date_classifier.predict_proba(X)[0][1] > 0.7:
                    entities.append(ExtractedEntity(
                        text=segment.strip(),
                        label="DATE_SEGMENT",
                        confidence=self.date_classifier.predict_proba(X)[0][1],
                        start_pos=0,
                        end_pos=len(segment)
                    ))
                
                # Classify as time
                if self.time_classifier.predict_proba(X)[0][1] > 0.7:
                    entities.append(ExtractedEntity(
                        text=segment.strip(),
                        label="TIME_SEGMENT",
                        confidence=self.time_classifier.predict_proba(X)[0][1],
                        start_pos=0,
                        end_pos=len(segment)
                    ))
                
                # Classify as hours
                if self.hours_classifier.predict_proba(X)[0][1] > 0.7:
                    entities.append(ExtractedEntity(
                        text=segment.strip(),
                        label="HOURS_SEGMENT",
                        confidence=max(self.hours_classifier.predict_proba(X)[0]),
                        start_pos=0,
                        end_pos=len(segment)
                    ))
                    
            except Exception as e:
                logger.debug(f"Error classifying segment '{segment}': {e}")
                continue
        
        return entities
    
    def _cluster_timesheet_data(self, entities: List[ExtractedEntity], text: str) -> Dict:
        """Use clustering to group related timesheet information"""
        if not entities:
            return {}
        
        try:
            # Create feature matrix from entities
            features = []
            entity_texts = []
            
            for entity in entities:
                # Simple features: length, position, label type
                feature_vector = [
                    len(entity.text),
                    entity.start_pos / len(text) if len(text) > 0 else 0,
                    1 if entity.label in ['PERSON', 'ORG'] else 0,
                    1 if entity.label in ['DATE', 'TIME'] else 0,
                    1 if 'SEGMENT' in entity.label else 0,
                    entity.confidence
                ]
                features.append(feature_vector)
                entity_texts.append(entity.text)
            
            if len(features) < 2:
                return {"clusters": [], "labels": []}
            
            # Apply K-means clustering
            n_clusters = min(5, len(features))
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            cluster_labels = kmeans.fit_predict(features)
            
            # Group entities by cluster
            clusters = {}
            for i, label in enumerate(cluster_labels):
                if label not in clusters:
                    clusters[label] = []
                clusters[label].append(entities[i])
            
            return {"clusters": clusters, "labels": cluster_labels}
            
        except Exception as e:
            logger.error(f"Error in clustering: {e}")
            return {}
    
    def _extract_worker_name_ml(self, entities: List[ExtractedEntity], text: str) -> str:
        """Extract worker name using ML-first approach with regex fallback"""
        
        # STEP 1: Try ML classification first
        ml_name = self._extract_name_using_ml_classifier(text)
        if ml_name and ml_name != "Unknown":
            logger.info(f"✅ ML extracted name: {ml_name}")
            return ml_name
        
        # STEP 2: Look for PERSON entities from spaCy
        person_entities = [e for e in entities if e.label == 'PERSON']
        
        if person_entities:
            # Score person entities based on context
            best_name = ""
            best_score = 0
            
            for entity in person_entities:
                score = self._score_name_entity(entity, text)
                if score > best_score:
                    best_score = score
                    best_name = entity.text
            
            if best_score > 0.5:
                logger.info(f"✅ spaCy extracted name: {best_name}")
                return self._clean_name(best_name)
        
        # STEP 3: Fallback to Vision API patterns (LAST RESORT)
        logger.info("🔄 Falling back to regex patterns for name extraction")
        vision_api_name = self._extract_vision_api_worker_name(text)
        if vision_api_name and vision_api_name != "Unknown":
            logger.info(f"✅ Regex extracted name: {vision_api_name}")
            return vision_api_name
        
        # STEP 4: Final fallback to pattern-based extraction
        return self._extract_name_patterns_ml(text)
    
    def _extract_name_using_ml_classifier(self, text: str) -> str:
        """Extract worker name using trained ML classifier first"""
        if not self.trained:
            return "Unknown"
        
        try:
            # Split text into segments for classification
            segments = re.split(r'[.!?\n]+', text)
            name_candidates = []
            
            for segment in segments:
                if not segment.strip() or len(segment.strip()) < 5:
                    continue
                
                try:
                    # Vectorize the segment
                    X = self.vectorizer.transform([segment])
                    
                    # Get name classification probability
                    name_prob = self.name_classifier.predict_proba(X)[0][1]
                    
                    # High confidence threshold for names
                    if name_prob > 0.8:
                        # Extract potential names from the segment
                        potential_names = self._extract_names_from_segment(segment.strip())
                        for name in potential_names:
                            if self._is_valid_worker_name(name, text):
                                name_candidates.append((name, name_prob))
                                logger.info(f"🤖 ML found name candidate: '{name}' (confidence: {name_prob:.2f})")
                
                except Exception as e:
                    logger.debug(f"Error classifying segment '{segment}': {e}")
                    continue
            
            # Return highest confidence name
            if name_candidates:
                name_candidates.sort(key=lambda x: x[1], reverse=True)
                best_name = name_candidates[0][0]
                logger.info(f"🎯 ML selected best name: '{best_name}'")
                return best_name
            
        except Exception as e:
            logger.error(f"ML name extraction failed: {e}")
        
        return "Unknown"
    
    def _extract_names_from_segment(self, segment: str) -> List[str]:
        """Extract potential names from a text segment"""
        names = []
        
        # Look for capitalized word patterns that could be names
        name_patterns = [
            r'\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b',  # First Last
            r'\b([A-Z][a-z]+,\s*[A-Z][a-z]+)\b',  # Last, First
            r'(?:for|worker|employee|name:?)\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',  # After keywords
        ]
        
        for pattern in name_patterns:
            matches = re.findall(pattern, segment, re.IGNORECASE)
            for match in matches:
                # Clean the name
                if isinstance(match, tuple):
                    name = ' '.join(match).strip()
                else:
                    name = match.strip()
                
                # Convert "Last, First" to "First Last"
                if ',' in name:
                    parts = [p.strip() for p in name.split(',')]
                    if len(parts) == 2:
                        name = f"{parts[1]} {parts[0]}"
                
                names.append(name)
        
        return names
    
    def _score_name_entity(self, entity: ExtractedEntity, text: str) -> float:
        """Score a name entity based on context"""
        score = entity.confidence
        
        # Get context around the entity
        start = max(0, entity.start_pos - 50)
        end = min(len(text), entity.end_pos + 50)
        context = text[start:end].lower()
        
        # Boost score for timesheet-related context
        timesheet_keywords = ['worker', 'employee', 'timesheet', 'name', 'submitted by']
        for keyword in timesheet_keywords:
            if keyword in context:
                score += 0.2
        
        # Reduce score for organization-like context
        org_keywords = ['company', 'hospital', 'clinic', 'facility', 'department']
        for keyword in org_keywords:
            if keyword in context:
                score -= 0.3
        
        return max(0, min(1, score))
    
    def _extract_vision_api_worker_name(self, text: str) -> str:
        """Extract worker name from Vision API format"""
        logger.info("🔍 DEBUG: _extract_vision_api_worker_name called with enhanced patterns")
        logger.info(f"🔍 DEBUG: Text sample (first 200 chars): {repr(text[:200])}")
        
        # Enhanced patterns for different Vision API formats (priority order)
        patterns = [
            # Pattern 1: "To Timecar\nAlexis Broomes" format - handle both actual newlines and literal \n
            r'To\s+Timecar[\s\\n]*([A-Z][a-z]+\s+[A-Z][a-z]+)',  # After "To Timecar" with flexible spacing
            r'To\s+Timecar\s*\n\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',  # After "To Timecar" with newline
            r'To\s+Timecar\\n([A-Z][a-z]+\s+[A-Z][a-z]+)',  # Literal \n in text
            
            # Pattern 2: "Worker\nBranch, Jordan(ID)" format
            r'Worker\s*\n([A-Z][a-z]+,\s*[A-Z][a-z]+)(?:\([^)]*\))?',  # Last, First(ID)
            r'Worker\s*\n([A-Z][a-z]+\s+[A-Z][a-z]+)',  # First Last
            r'Worker[\s:]*([A-Z][a-z]+,\s*[A-Z][a-z]+)(?:\([^)]*\))?',  # Inline format
            r'Worker[\s:]*([A-Z][a-z]+\s+[A-Z][a-z]+)',  # Inline format
            
            # Pattern 3: "Name timesheet for" format (Angelee Kumars style)
            r'^([A-Z][a-z]+\s+[A-Z][a-z]+)\s+timesheet\s+for',  # "Angelee Kumars timesheet for"
            
            # Pattern 4: "Name: Last, First" format (Time Card Report style - Mwema format)
            r'Name:\s*([A-Z][a-z]+,\s*[A-Z][a-z]+)',  # "Name: Mwema, Muzhapabi"
            
            # Pattern 5: Medefis format "Timecard for First Last" (end of document)
            r'Timecard\s+for\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',  # "Timecard for Muzhapabi Mwema"
            
            # Pattern 6: AMN Flex/ShiftWise format "First Last" before date/time
            r'^([A-Z][a-z]+\s+[A-Z][a-z]+)\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)',  # "Jaziba Khan Tue AM"
            
            # Pattern 7: Direct name extraction (look for full names near start of text, before date)
            r'^(?:.*?\n)?([A-Z][a-z]+\s+[A-Z][a-z]+)(?=\s*\n(?:May|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec))',  # Name before date
        ]
        
        for i, pattern in enumerate(patterns):
            logger.info(f"🔍 DEBUG: Testing pattern {i+1}: {pattern}")
            
            # For patterns 1-3, also try with literal \n replacement
            test_text = text
            if i < 3:  # First 3 patterns are for "To Timecar" format
                test_text = text.replace('\\n', '\n')  # Convert literal \n to actual newlines
                logger.info(f"🔍 DEBUG: Testing with converted newlines: {repr(test_text[:100])}")
            elif i == 7:  # Pattern 3: "Name timesheet for" format - test on original text
                test_text = text  # Use original text for this pattern
            
            match = re.search(pattern, test_text, re.IGNORECASE | re.MULTILINE)
            if match:
                name = match.group(1).strip()
                logger.info(f"🎯 DEBUG: Found match for pattern {i+1}: '{name}'")
                # Clean up parentheses and ID codes
                name = re.sub(r'\([^)]*\)', '', name).strip()
                
                # Enhanced validation - check position in text and context
                if self._is_valid_worker_name(name, text):
                    # Convert "Last, First" to "First Last"
                    if ',' in name:
                        parts = [p.strip() for p in name.split(',')]
                        if len(parts) == 2:
                            name = f"{parts[1]} {parts[0]}"
                    
                    # Special handling for "To Timecar" pattern - highest confidence
                    if i == 0:  # "To Timecar" pattern
                        logger.info(f"✅ DEBUG: Extracted Vision API worker name (To Timecar pattern): {name}")
                        return name
                    
                    logger.info(f"✅ DEBUG: Extracted Vision API worker name: {name} (pattern {i+1})")
                    return name
                else:
                    logger.info(f"❌ DEBUG: Name '{name}' failed validation")
            else:
                logger.info(f"❌ DEBUG: No match for pattern {i+1}")
        
        logger.info("❌ DEBUG: No valid worker name found, returning Unknown")
        return "Unknown"
    
    def _is_valid_worker_name(self, name: str, text: str) -> bool:
        """Validate if extracted name is a real worker name"""
        # Must have at least 2 parts (first and last name)
        name_parts = name.split()
        if len(name_parts) < 2:
            return False
        
        # Each part must be at least 2 characters
        if any(len(part) < 2 for part in name_parts):
            return False
        
        # Avoid common false positives (especially partial day names)
        false_positives = [
            'sau dy', 'mon day', 'tue day', 'wed day', 'thu day', 'fri day', 'sat day', 'sun day',
            'sau urday', 'sun day', 'executive assistant', 'call back', 'call ban', 'on call'
        ]
        if name.lower() in false_positives:
            return False
        
        # Avoid incomplete names or day name fragments
        day_fragments = ['sau', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
        if any(part.lower() in day_fragments for part in name_parts):
            return False
        
        # Check name position in text - prefer names that appear early (To Timecar pattern)
        name_position = text.find(name)
        
        # Special case: If this name appears after "To Timecar", it's highly likely correct
        to_timecar_pos = text.find("To Timecar")
        if to_timecar_pos >= 0 and name_position > to_timecar_pos and name_position < to_timecar_pos + 50:
            return True
        
        # For other patterns, be more strict about position
        if name_position > len(text) * 0.3:  # If name appears after 30% of document, be suspicious
            # Check if it's in a day names or schedule context
            context_start = max(0, name_position - 50)
            context_end = min(len(text), name_position + 50)
            context = text[context_start:context_end].lower()
            
            # Reject if in day names or schedule context
            day_indicators = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday']
            schedule_indicators = ['worked', 'hrs', 'regular', 'lunch', 'break', 'call', 'charge']
            
            if any(day in context for day in day_indicators):
                return False
            
            if any(indicator in context for indicator in schedule_indicators):
                return False
        
        return True
    
    def _extract_name_patterns_ml(self, text: str) -> str:
        """Extract name using ML-enhanced pattern matching"""
        # Use simple patterns but with ML validation
        name_patterns = [
            r'worker[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
            r'employee[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
            r'name[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                candidate_name = match.group(1)
                if self._validate_name_ml(candidate_name):
                    return self._clean_name(candidate_name)
        
        return "Unknown"
    
    def _validate_name_ml(self, name: str) -> bool:
        """Validate if text is likely a person name using ML"""
        # Simple heuristics that could be replaced with a trained classifier
        if len(name.split()) < 2:
            return False
        
        # Check if it contains common non-name indicators
        non_name_words = ['time', 'card', 'sheet', 'total', 'hours', 'date']
        if any(word.lower() in name.lower() for word in non_name_words):
            return False
        
        return True
    
    def _clean_name(self, name: str) -> str:
        """Clean and normalize extracted name"""
        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', name.strip())
        
        # Handle "Last, First" format
        if ',' in cleaned:
            parts = cleaned.split(',')
            if len(parts) == 2:
                return f"{parts[1].strip()} {parts[0].strip()}"
        
        return cleaned
    
    def _extract_client_name_ml(self, entities: List[ExtractedEntity], text: str) -> str:
        """Extract client name using ML approaches"""
        # Look for ORG entities
        org_entities = [e for e in entities if e.label == 'ORG']
        
        if org_entities:
            best_client = ""
            best_score = 0
            
            for entity in org_entities:
                score = self._score_client_entity(entity, text)
                if score > best_score:
                    best_score = score
                    best_client = entity.text
            
            if best_score > 0.4:
                return best_client
        
        return "Unknown"
    
    def _score_client_entity(self, entity: ExtractedEntity, text: str) -> float:
        """Score a client entity based on context"""
        score = entity.confidence
        
        # Get context
        start = max(0, entity.start_pos - 50)
        end = min(len(text), entity.end_pos + 50)
        context = text[start:end].lower()
        
        # Boost for client-related context
        client_keywords = ['client', 'facility', 'hospital', 'location', 'site']
        for keyword in client_keywords:
            if keyword in context:
                score += 0.3
        
        return max(0, min(1, score))
    
    def _extract_date_range_ml(self, entities: List[ExtractedEntity], text: str) -> Dict[str, str]:
        """Extract date range using ML-first approach with regex fallback"""
        
        # STEP 0: Handle Medefis format first - extract actual work dates
        if "Timecard" in text and "Medefis" in text.upper():
            logger.info("🔍 Detecting Medefis format - extracting actual work dates")
            
            # Extract all individual dates from Medefis format
            medefis_dates = re.findall(r'(\d{1,2}/\d{1,2}/\d{4})', text)
            parsed_dates = []
            
            for date_str in medefis_dates:
                try:
                    date_obj = datetime.strptime(date_str, "%m/%d/%Y")
                    parsed_dates.append(date_obj)
                except:
                    continue
            
            if parsed_dates:
                parsed_dates.sort()
                start_date = parsed_dates[0].strftime('%Y-%m-%d')
                end_date = parsed_dates[-1].strftime('%Y-%m-%d')
                
                logger.info(f"✅ Medefis date range: {start_date} to {end_date} ({len(parsed_dates)} work days)")
                return {
                    'start_date': start_date,
                    'end_date': end_date
                }
        
        # STEP 1: Try ML classification first
        ml_date_range = self._extract_date_range_using_ml(entities, text)
        if ml_date_range.get('start_date') and ml_date_range.get('end_date'):
            logger.info(f"✅ ML extracted date range: {ml_date_range['start_date']} to {ml_date_range['end_date']}")
            return ml_date_range
        
        # STEP 2: Fallback to Vision API patterns
        logger.info("🔄 Falling back to regex patterns for date extraction")
        
        # CRITICAL: Handle Vision API date format first
        # Look for patterns like "Jul 14 - Jul 20, 2025" or "timesheet for Jul 14 - Jul 20, 2025"
        vision_date_pattern = r'(?:timesheet for\s+)?([A-Za-z]{3})\s+(\d{1,2})\s*[-–]\s*([A-Za-z]{3})\s+(\d{1,2}),?\s+(\d{4})'
        vision_match = re.search(vision_date_pattern, text, re.IGNORECASE)
        
        if vision_match:
            start_month = vision_match.group(1)
            start_day = vision_match.group(2)
            end_month = vision_match.group(3)
            end_day = vision_match.group(4)
            year = vision_match.group(5)
            
            # Convert month names to numbers
            month_map = {
                'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04',
                'may': '05', 'jun': '06', 'jul': '07', 'aug': '08',
                'sep': '09', 'oct': '10', 'nov': '11', 'dec': '12'
            }
            
            start_month_num = month_map.get(start_month.lower(), '01')
            end_month_num = month_map.get(end_month.lower(), '01')
            
            start_date = f"{year}-{start_month_num}-{start_day.zfill(2)}"
            end_date = f"{year}-{end_month_num}-{end_day.zfill(2)}"
            
            logger.info(f"Vision API date range found: {start_date} to {end_date}")
            return {
                'start_date': start_date,
                'end_date': end_date
            }
        
        # Mobile Time Card format: "May 4 - May 17 ( Current )"
        mobile_date_pattern = r'([A-Za-z]{3})\s+(\d{1,2})\s*[-–]\s*([A-Za-z]{3})\s+(\d{1,2})\s*\(\s*Current\s*\)'
        mobile_match = re.search(mobile_date_pattern, text, re.IGNORECASE)
        
        if mobile_match:
            start_month = mobile_match.group(1)
            start_day = mobile_match.group(2)
            end_month = mobile_match.group(3)
            end_day = mobile_match.group(4)
            
            # Convert month names to numbers
            month_map = {
                'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04',
                'may': '05', 'jun': '06', 'jul': '07', 'aug': '08',
                'sep': '09', 'oct': '10', 'nov': '11', 'dec': '12'
            }
            
            start_month_num = month_map.get(start_month.lower(), '01')
            end_month_num = month_map.get(end_month.lower(), '01')
            
            # Assume current year (enhanced logic could detect year from context)
            current_year = str(datetime.now().year)
            
            start_date = f"{current_year}-{start_month_num}-{start_day.zfill(2)}"
            end_date = f"{current_year}-{end_month_num}-{end_day.zfill(2)}"
            
            # Handle year boundaries (e.g., Dec to Jan)
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                end_dt = datetime.strptime(end_date, '%Y-%m-%d')
                
                if end_dt < start_dt:
                    # End date is in next year
                    next_year = str(datetime.now().year + 1)
                    end_date = f"{next_year}-{end_month_num}-{end_day.zfill(2)}"
            except:
                pass
            
            logger.info(f"Mobile Time Card date range found: {start_date} to {end_date}")
            return {
                'start_date': start_date,
                'end_date': end_date
            }
        
        # Secondary pattern: "7/14/2025 - 7/20/2025" format
        numeric_date_pattern = r'(\d{1,2}/\d{1,2}/\d{4})\s*[-–]\s*(\d{1,2}/\d{1,2}/\d{4})'
        numeric_match = re.search(numeric_date_pattern, text)
        
        if numeric_match:
            try:
                start_date_obj = datetime.strptime(numeric_match.group(1), "%m/%d/%Y")
                end_date_obj = datetime.strptime(numeric_match.group(2), "%m/%d/%Y")
                return {
                    'start_date': start_date_obj.strftime('%Y-%m-%d'),
                    'end_date': end_date_obj.strftime('%Y-%m-%d')
                }
            except:
                pass
        
        # Final fallback - try to extract from the actual Vision API table
        # Look for individual dates in 7/14/2025 format
        all_dates = re.findall(r'(\d{1,2}/\d{1,2}/\d{4})', text)
        if len(all_dates) >= 2:
            try:
                date_objects = [datetime.strptime(d, "%m/%d/%Y") for d in all_dates[:2]]
                date_objects.sort()
                return {
                    'start_date': date_objects[0].strftime('%Y-%m-%d'),
                    'end_date': date_objects[-1].strftime('%Y-%m-%d')
                }
            except:
                pass
        
        # Last resort fallback to current week (only if nothing else works)
        logger.warning("No date range found in Vision API text, using current week as fallback")
        today = datetime.now()
        monday = today - timedelta(days=today.weekday())
        friday = monday + timedelta(days=4)
        
        return {
            'start_date': monday.strftime('%Y-%m-%d'),
            'end_date': friday.strftime('%Y-%m-%d')
        }
    
    def _extract_date_range_using_ml(self, entities: List[ExtractedEntity], text: str) -> Dict[str, str]:
        """Extract date range using ML classifiers first"""
        if not self.trained:
            return {}
        
        try:
            # Get ML-classified date segments
            date_segments = []
            segments = re.split(r'[.!?\n]+', text)
            
            for segment in segments:
                if not segment.strip():
                    continue
                
                try:
                    X = self.vectorizer.transform([segment])
                    date_prob = self.date_classifier.predict_proba(X)[0][1]
                    
                    if date_prob > 0.7:
                        date_segments.append((segment.strip(), date_prob))
                        
                except Exception:
                    continue
            
            # Try to parse dates from ML entities and high-confidence segments
            parsed_dates = []
            
            # From ML entities
            date_entities = [e for e in entities if e.label in ['DATE', 'DATE_SEGMENT']]
            for entity in date_entities:
                try:
                    parsed_date = date_parser.parse(entity.text, fuzzy=True)
                    if parsed_date.tzinfo is not None:
                        parsed_date = parsed_date.replace(tzinfo=None)
                    parsed_dates.append(parsed_date)
                except:
                    continue
            
            # From ML-classified segments
            for segment, prob in date_segments:
                # Try to extract dates from segment
                date_patterns = [
                    r'(\d{1,2}/\d{1,2}/\d{4})',
                    r'([A-Za-z]{3})\s+(\d{1,2})\s*[-–]\s*([A-Za-z]{3})\s+(\d{1,2})',
                    r'(\d{4}-\d{2}-\d{2})',
                ]
                
                for pattern in date_patterns:
                    matches = re.findall(pattern, segment)
                    for match in matches:
                        try:
                            if isinstance(match, tuple) and len(match) == 4:
                                # Month day - month day format
                                continue  # Handle separately
                            elif isinstance(match, str):
                                if '/' in match:
                                    parsed_date = datetime.strptime(match, "%m/%d/%Y")
                                elif '-' in match:
                                    parsed_date = datetime.strptime(match, "%Y-%m-%d")
                                else:
                                    continue
                                parsed_dates.append(parsed_date)
                        except:
                            continue
            
            if len(parsed_dates) >= 2:
                parsed_dates.sort()
                logger.info(f"🤖 ML extracted {len(parsed_dates)} dates")
                return {
                    'start_date': parsed_dates[0].strftime('%Y-%m-%d'),
                    'end_date': parsed_dates[-1].strftime('%Y-%m-%d')
                }
            elif len(parsed_dates) == 1:
                # Assume it's a week ending date
                end_date = parsed_dates[0]
                start_date = end_date - timedelta(days=6)
                return {
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d')
                }
                
        except Exception as e:
            logger.error(f"ML date extraction failed: {e}")
        
        return {}
    
    def _extract_time_entries_ml(self, entities: List[ExtractedEntity], text: str, date_range: Dict) -> List[Dict]:
        """Extract time entries using ML-first approach with Vision API fallback"""
        entries = []
        
        if not date_range.get('start_date') or not date_range.get('end_date'):
            return entries
        
        try:
            start_date = datetime.strptime(date_range['start_date'], '%Y-%m-%d')
            end_date = datetime.strptime(date_range['end_date'], '%Y-%m-%d')
            
            # Generate date range
            current_date = start_date
            date_list = []
            while current_date <= end_date:
                date_list.append(current_date.strftime('%Y-%m-%d'))
                current_date += timedelta(days=1)
            
            # STEP 1: Try ML-based time extraction first
            ml_entries = self._extract_time_entries_using_ml(text, date_list, entities)
            if ml_entries and any(entry['hours'] > 0 for entry in ml_entries):
                logger.info(f"✅ ML extracted time entries for {len(ml_entries)} dates")
                return ml_entries
            
            # STEP 2: Fallback to Vision API specific extraction
            logger.info("🔄 Falling back to Vision API patterns for time extraction")
            vision_api_entries = self._extract_vision_api_time_entries(text, date_list)
            if vision_api_entries:
                logger.info(f"✅ Vision API extracted {len(vision_api_entries)} entries")
                return vision_api_entries
            
            # STEP 3: Final fallback to standard ML extraction
            hours_dict = self._extract_hours_ml(entities, text, date_list)
            times_dict = self._extract_times_ml(entities, text, date_list)
            
            # Combine into entries
            for date_str in date_list:
                entry = {
                    "date": date_str,
                    "hours": hours_dict.get(date_str, 0.0),
                    "hour_type": 1,  # Default to regular
                    "start_time": times_dict.get(date_str, {}).get('start', ''),
                    "end_time": times_dict.get(date_str, {}).get('end', ''),
                    "meal_time_start": times_dict.get(date_str, {}).get('meal_start', ''),
                    "meal_time_end": times_dict.get(date_str, {}).get('meal_end', '')
                }
                entries.append(entry)
            
        except Exception as e:
            logger.error(f"Error extracting time entries: {e}")
        
        return entries
    
    def _extract_time_entries_using_ml(self, text: str, date_list: List[str], entities: List[ExtractedEntity]) -> List[Dict]:
        """Extract time entries using ML classifiers first"""
        if not self.trained:
            return []
        
        try:
            # Find segments classified as time or hours by ML
            time_segments = []
            hours_segments = []
            date_segments = []
            
            segments = re.split(r'[.!?\n]+', text)
            
            for segment in segments:
                if not segment.strip():
                    continue
                
                try:
                    X = self.vectorizer.transform([segment])
                    
                    time_prob = self.time_classifier.predict_proba(X)[0][1]
                    hours_prob = max(self.hours_classifier.predict_proba(X)[0])
                    date_prob = self.date_classifier.predict_proba(X)[0][1]
                    
                    if time_prob > 0.7:
                        time_segments.append((segment.strip(), time_prob))
                    if hours_prob > 0.7:
                        hours_segments.append((segment.strip(), hours_prob))
                    if date_prob > 0.7:
                        date_segments.append((segment.strip(), date_prob))
                        
                except Exception as e:
                    continue
            
            logger.info(f"🤖 ML found {len(time_segments)} time segments, {len(hours_segments)} hours segments, {len(date_segments)} date segments")
            
            # If we have good ML classification results, try to extract structured data
            if time_segments and hours_segments:
                return self._build_entries_from_ml_segments(time_segments, hours_segments, date_segments, date_list)
            
        except Exception as e:
            logger.error(f"ML time extraction failed: {e}")
        
        return []
    
    def _build_entries_from_ml_segments(self, time_segments: List[Tuple], hours_segments: List[Tuple], 
                                       date_segments: List[Tuple], date_list: List[str]) -> List[Dict]:
        """Build time entries from ML-classified segments"""
        entries = []
        
        # Extract times and hours from segments
        extracted_times = []
        extracted_hours = []
        
        for segment, prob in time_segments:
            times = re.findall(r'(\d{1,2}:\d{2}\s*[AP]M)', segment, re.IGNORECASE)
            times.extend(re.findall(r'(\d{1,2}:\d{2})', segment))
            extracted_times.extend(times)
        
        for segment, prob in hours_segments:
            hours = re.findall(r'(\d+\.?\d*)', segment)
            for h in hours:
                try:
                    hour_val = float(h)
                    if 0 < hour_val <= 24:  # Valid daily hours
                        extracted_hours.append(hour_val)
                except:
                    continue
        
        logger.info(f"🤖 ML extracted times: {extracted_times[:5]}, hours: {extracted_hours[:5]}")
        
        # Create entries for each date
        for i, date_str in enumerate(date_list):
            start_time = ""
            end_time = ""
            hours = 0.0
            
            # Assign times if available
            if len(extracted_times) >= 2:
                if i * 2 < len(extracted_times):
                    start_time = self._convert_to_24h_format(extracted_times[i * 2])
                if i * 2 + 1 < len(extracted_times):
                    end_time = self._convert_to_24h_format(extracted_times[i * 2 + 1])
            
            # Assign hours if available
            if i < len(extracted_hours):
                hours = extracted_hours[i]
            
            entry = {
                "date": date_str,
                "hours": hours,
                "hour_type": 1,
                "start_time": start_time,
                "end_time": end_time,
                "meal_time_start": "",
                "meal_time_end": ""
            }
            entries.append(entry)
        
        return entries
    
    def _extract_vision_api_time_entries(self, text: str, date_list: List[str]) -> List[Dict]:
        """Enhanced Vision API time extraction with multiple tabular structure parsing"""
        entries = []
        
        # CRITICAL: Parse different Vision API tabular structures
        
        # Format 1: Matthew Sneeds - Date	Hours	Time In	Time	Break Project	Cost Center	Pay Code	Out
        #          7/14/2025	4.50	7:30 AM	12:00	0 2516561...	947.168...	Regular Time	PM
        
        # Format 2: Angelee Kumars - Date Hours Project Cost Center Pay Code
        #          7/14/2025 8.00 No Project IVDR Project - 750 Regular Time
        
        # Format 3: Time Card Report (Mwema) - Clocking Summary with In/Out times
        #          Tuesday, May 6, 2025...In 08:00...Out 14:00
        
        # Step 1: Try Time Card Report format first (clocking system)
        timecard_entries = self._extract_timecard_format(text, date_list)
        if timecard_entries:
            logger.info(f"Using Time Card Report format - Processed {len(timecard_entries)} daily entries")
            return timecard_entries
        
        # Step 2: Try AMN Flex/ShiftWise format 
        amn_entries = self._extract_amn_flex_format(text, date_list)
        if amn_entries:
            logger.info(f"Using AMN Flex/ShiftWise format - Processed {len(amn_entries)} daily entries")
            return amn_entries
        
        # Step 4: Try Mobile Time Card format (In/Out with day abbreviations)
        mobile_entries = self._extract_mobile_timecard_format(text, date_list)
        if mobile_entries:
            logger.info(f"Using Mobile Time Card format - Processed {len(mobile_entries)} daily entries")
            return mobile_entries
        
        # Step 5: Try Medefis format (Daily timecard with break times)
        medefis_entries = self._extract_medefis_format(text, date_list)
        if medefis_entries:
            logger.info(f"Using Medefis format - Processed {len(medefis_entries)} daily entries")
            return medefis_entries
        
        # Step 6: Try Angelee Kumars format (simpler structure)
        angelee_entries = self._extract_angelee_format(text, date_list)
        if angelee_entries:
            logger.info(f"Using Angelee Kumars format - Processed {len(angelee_entries)} daily entries")
            return angelee_entries
        
        # Step 7: Try Matthew Sneeds format (complex with times)
        matthew_entries = self._extract_matthew_format(text, date_list)
        if matthew_entries:
            logger.info(f"Using Matthew Sneeds format - Processed {len(matthew_entries)} daily entries")
            return matthew_entries
        
        # Step 8: Fallback extraction for other formats (Alexis Broomes time-range style)
        fallback_entries = self._extract_fallback_format(text, date_list)
        if fallback_entries:
            logger.info(f"Using fallback format - Processed {len(fallback_entries)} daily entries")
            return fallback_entries
        
        logger.warning("No Vision API format matched, returning empty entries")
        return entries
    
    def _extract_angelee_format(self, text: str, date_list: List[str]) -> List[Dict]:
        """Extract Angelee Kumars format: Date Hours Project Cost Center Pay Code"""
        entries = []
        
        # Pattern for Angelee format: Date, Hours, then other fields
        # 7/14/2025    8.00    No Project    IVDR Project - 750    Regular Time
        angelee_pattern = r'(\d{1,2}/\d{1,2}/\d{4})\s+(\d+\.\d{2})\s+(?:No\s+Project|[^0-9]+)\s+[^\n]*(?:Regular\s+Time|Overtime)'
        
        for match in re.finditer(angelee_pattern, text):
            date_str = match.group(1)  # 7/14/2025
            hours = float(match.group(2))  # 8.00
            
            # Convert date to YYYY-MM-DD format
            try:
                date_obj = datetime.strptime(date_str, "%m/%d/%Y")
                formatted_date = date_obj.strftime("%Y-%m-%d")
            except:
                continue
            
            # Create entry - Angelee format doesn't have explicit times, use standard work hours
            entry = {
                "date": formatted_date,
                "hours": hours,
                "hour_type": 1,  # Regular
                "start_time": "08:00:00" if hours > 0 else "",  # Standard start time
                "end_time": self._calculate_end_time("08:00:00", hours) if hours > 0 else "",
                "meal_time_start": "",
                "meal_time_end": ""
            }
            entries.append(entry)
        
        # Fill in missing dates with 0 hours
        existing_dates = {entry["date"] for entry in entries}
        for date_str in date_list:
            if date_str not in existing_dates:
                entry = {
                    "date": date_str,
                    "hours": 0.0,
                    "hour_type": 1,
                    "start_time": "",
                    "end_time": "",
                    "meal_time_start": "",
                    "meal_time_end": ""
                }
                entries.append(entry)
        
        # Sort by date
        entries.sort(key=lambda x: x["date"])
        
        return entries if len(entries) > 0 else []
    
    def _calculate_end_time(self, start_time: str, hours: float) -> str:
        """Calculate end time given start time and hours worked"""
        try:
            start_dt = datetime.strptime(start_time, "%H:%M:%S")
            end_dt = start_dt + timedelta(hours=hours)
            return end_dt.strftime("%H:%M:%S")
        except:
            return ""
    
    def _extract_matthew_format(self, text: str, date_list: List[str]) -> List[Dict]:
        """Extract Matthew Sneeds format with explicit times"""
        entries = []
        daily_entries = {}
        
        # Find each date row and extract its complete timesheet data
        date_pattern = r'(\d{1,2}/\d{1,2}/\d{4})\s+(\d+\.\d{2})\s+(\d{1,2}:\d{2}\s*[AP]M)\s+(\d{1,2}:\d{2})\s+.*?([AP]M)'
        
        for match in re.finditer(date_pattern, text):
            date_str = match.group(1)  # 7/14/2025
            hours = float(match.group(2))  # 4.50
            time_in = match.group(3)  # 7:30 AM
            time_out_partial = match.group(4)  # 12:00
            time_out_period = match.group(5)  # PM
            
            # Reconstruct full time out
            time_out = f"{time_out_partial} {time_out_period}"
            
            # Convert date to YYYY-MM-DD format
            try:
                date_obj = datetime.strptime(date_str, "%m/%d/%Y")
                formatted_date = date_obj.strftime("%Y-%m-%d")
            except:
                formatted_date = date_str
            
            # Initialize or update daily entry
            if formatted_date not in daily_entries:
                daily_entries[formatted_date] = {
                    "date": formatted_date,
                    "total_hours": 0.0,
                    "segments": [],
                    "hour_type": 1
                }
            
            # Add this time segment
            daily_entries[formatted_date]["segments"].append({
                "hours": hours,
                "time_in": time_in,
                "time_out": time_out
            })
            daily_entries[formatted_date]["total_hours"] += hours
        
        # Convert to final entry format
        for date_key, day_data in daily_entries.items():
            if day_data["segments"]:
                # Use first segment for start time, last segment for end time
                first_segment = day_data["segments"][0]
                last_segment = day_data["segments"][-1]
                
                # Check for meal breaks (gaps between segments)
                meal_start = ""
                meal_end = ""
                if len(day_data["segments"]) > 1:
                    # Meal break is between first segment end and second segment start
                    meal_start = first_segment["time_out"]
                    meal_end = day_data["segments"][1]["time_in"]
                
                entry = {
                    "date": date_key,
                    "hours": day_data["total_hours"],
                    "hour_type": day_data["hour_type"],
                    "start_time": self._convert_to_24h_format(first_segment["time_in"]),
                    "end_time": self._convert_to_24h_format(last_segment["time_out"]),
                    "meal_time_start": self._convert_to_24h_format(meal_start) if meal_start else "",
                    "meal_time_end": self._convert_to_24h_format(meal_end) if meal_end else ""
                }
                entries.append(entry)
        
        return entries if len(entries) > 0 else []
    
    def _extract_timecard_format(self, text: str, date_list: List[str]) -> List[Dict]:
        """Extract Time Card Report format: Clocking Summary with In/Out times"""
        entries = []
        
        # Check if this is a Time Card Report format
        if "Time Card Report" not in text or "Clocking Summary" not in text:
            return []
        
        # Pattern for Time Card format with In/Out times - more flexible
        # Handle various formats in the clocking system
        timecard_patterns = [
            # Standard clear format: Tuesday, May 6, 2025...In 08:00...Out 14:00
            r'(\w+day,\s*\w+\s+\d+,\s+\d{4}).*?In\s+(\d{2}:\d{2}).*?Out\s+(\d{2}:\d{2})',
            # Messy format where times appear in different order
            r'(\w+day,\s*\w+\s+\d+,\s+\d{4})[^0-9]*?(\d{2}:\d{2})[^0-9]*?In[^0-9]*?(\d{2}:\d{2})[^0-9]*?Out',
            # Format where In appears before first time
            r'(\w+day,\s*\w+\s+\d+,\s+\d{4})[^0-9]*?In[^0-9]*?(\d{2}:\d{2})[^0-9]*?Out[^0-9]*?(\d{2}:\d{2})',
        ]
        
        daily_entries = {}
        
        for pattern in timecard_patterns:
            matches = list(re.finditer(pattern, text, re.DOTALL))
            
            for match in matches:
                date_str = match.group(1)  # "Tuesday, May 6, 2025"
                time1 = match.group(2)     # First time found
                time2 = match.group(3)     # Second time found
                
                # Parse date string to get actual date
                try:
                    date_obj = datetime.strptime(date_str, "%A, %B %d, %Y")
                    formatted_date = date_obj.strftime("%Y-%m-%d")
                except:
                    try:
                        date_obj = datetime.strptime(date_str, "%A, %b %d, %Y")
                        formatted_date = date_obj.strftime("%Y-%m-%d")
                    except:
                        continue  # Skip if we can't parse the date
                
                # Skip if we already processed this date
                if formatted_date in daily_entries:
                    continue
                
                # Determine which time is In and which is Out
                # Generally, earlier time is In, later time is Out (unless overnight)
                in_time = time1
                out_time = time2
                
                # Convert times to minutes for comparison
                try:
                    time1_minutes = int(time1.split(':')[0]) * 60 + int(time1.split(':')[1])
                    time2_minutes = int(time2.split(':')[0]) * 60 + int(time2.split(':')[1])
                    
                    # If time2 is much earlier than time1, it might be next day
                    if time2_minutes < time1_minutes and (time1_minutes - time2_minutes) > 720:  # More than 12 hours diff
                        # This looks like an overnight shift: In later time, Out earlier time next day
                        in_time = time1
                        out_time = time2
                    elif time1_minutes < time2_minutes:
                        # Normal day shift: In earlier time, Out later time
                        in_time = time1
                        out_time = time2
                    else:
                        # Overnight shift: In later time, Out earlier time next day
                        in_time = time1
                        out_time = time2
                        
                except:
                    pass  # Keep original assignment if parsing fails
                
                # Calculate hours worked
                try:
                    in_hour, in_min = map(int, in_time.split(':'))
                    out_hour, out_min = map(int, out_time.split(':'))
                    
                    in_minutes = in_hour * 60 + in_min
                    out_minutes = out_hour * 60 + out_min
                    
                    # If out time is earlier than in time, it's an overnight shift
                    if out_minutes <= in_minutes:
                        # Add 24 hours (1440 minutes) to out time
                        out_minutes += 1440
                    
                    total_minutes = out_minutes - in_minutes
                    hours_worked = total_minutes / 60.0
                    
                    # Subtract standard meal break (30 minutes) if shift is over 6 hours
                    if hours_worked > 6:
                        hours_worked -= 0.5
                    
                    # Ensure reasonable bounds (0.5 to 24 hours)
                    hours_worked = max(0.5, min(24.0, hours_worked))
                    
                except:
                    hours_worked = 8.0  # Default to 8 hours if calculation fails
                
                # Create entry
                entry = {
                    "date": formatted_date,
                    "hours": round(hours_worked, 2),
                    "hour_type": 1,  # Regular time
                    "start_time": in_time,
                    "end_time": out_time,
                    "meal_time_start": "",  # Clocking system doesn't specify meal times
                    "meal_time_end": ""
                }
                
                daily_entries[formatted_date] = entry
        
        # Fill in missing days from date_list with 0 hours
        for date_str in date_list:
            if date_str not in daily_entries:
                entry = {
                    "date": date_str,
                    "hours": 0.0,
                    "hour_type": 1,
                    "start_time": "",
                    "end_time": "",
                    "meal_time_start": "",
                    "meal_time_end": ""
                }
                daily_entries[date_str] = entry
        
        # Convert to list sorted by date
        entries = [daily_entries[date] for date in sorted(daily_entries.keys())]
        
        return entries if len(entries) > 0 else []
    
    def _extract_amn_flex_format(self, text: str, date_list: List[str]) -> List[Dict]:
        """Extract timesheet data from AMN Flex/ShiftWise format
        
        Format example: "Jaziba Khan Tue AM 06/24/2025 1059-2325 11.95 None"
        """
        logger.info("🔍 Trying AMN Flex/ShiftWise format extraction")
        
        # AMN Flex pattern: Name Day Period Date TimeRange Hours
        pattern = r'([A-Z][a-z]+\s+[A-Z][a-z]+)\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(AM|PM)\s+(\d{2}/\d{2}/\d{4})\s+(\d{4})-(\d{4})\s+(\d+\.?\d*)\s+'
        
        matches = re.findall(pattern, text, re.IGNORECASE)
        logger.info(f"🔍 Found {len(matches)} AMN Flex entries")
        
        if not matches:
            return []
        
        entries = []
        
        for match in matches:
            name, day, period, date_str, start_time, end_time, hours = match
            
            try:
                # Parse date (MM/DD/YYYY format)
                date_obj = datetime.strptime(date_str, "%m/%d/%Y")
                formatted_date = date_obj.strftime("%Y-%m-%d")
                
                # Convert 4-digit times to HH:MM format
                # e.g., "1059" -> "10:59", "2325" -> "23:25"
                start_formatted = f"{start_time[:2]}:{start_time[2:]}"
                end_formatted = f"{end_time[:2]}:{end_time[2:]}"
                
                # Validate time format
                if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', start_formatted):
                    logger.warning(f"Invalid start time format: {start_formatted}")
                    continue
                    
                if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', end_formatted):
                    logger.warning(f"Invalid end time format: {end_formatted}")
                    continue
                
                # Parse hours
                hours_worked = float(hours)
                
                # Create entry
                entry = {
                    "date": formatted_date,
                    "hours": round(hours_worked, 2),
                    "hour_type": 1,  # Regular time
                    "start_time": start_formatted,
                    "end_time": end_formatted,
                    "meal_time_start": "",  # AMN Flex doesn't specify meal times
                    "meal_time_end": ""
                }
                
                entries.append(entry)
                logger.info(f"✅ AMN Flex entry: {formatted_date} {start_formatted}-{end_formatted} ({hours_worked}h)")
                
            except Exception as e:
                logger.error(f"❌ Error parsing AMN Flex entry {match}: {e}")
                continue
        
        return entries
    
    def _extract_mobile_timecard_format(self, text: str, date_list: List[str]) -> List[Dict]:
        """Extract Mobile Time Card format with day abbreviations and In/Out times
        
        Format example:
        Time Card
        May 4 - May 17 ( Current )
        In    Out
        Sat   10:00  20:00
        Sun   11:00  16:30
        Mon   07:52  16:29
        """
        logger.info("🔍 Trying Mobile Time Card format extraction")
        
        # Check if this looks like a mobile timecard
        if "Time Card" not in text or ("In" not in text and "Out" not in text):
            return []
        
        # Extract date range first to determine year
        date_range_pattern = r'([A-Za-z]{3})\s+(\d{1,2})\s*[-–]\s*([A-Za-z]{3})\s+(\d{1,2})'
        date_range_match = re.search(date_range_pattern, text)
        
        if not date_range_match:
            logger.info("❌ No date range found in mobile timecard")
            return []
        
        start_month = date_range_match.group(1)
        start_day = int(date_range_match.group(2))
        end_month = date_range_match.group(3)
        end_day = int(date_range_match.group(4))
        
        # Convert month names to numbers
        month_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
        }
        
        start_month_num = month_map.get(start_month.lower(), 1)
        end_month_num = month_map.get(end_month.lower(), 1)
        
        # Assume current year (could be enhanced to detect year from context)
        current_year = datetime.now().year
        
        # Create date range for the timecard period
        try:
            period_start = datetime(current_year, start_month_num, start_day)
            period_end = datetime(current_year, end_month_num, end_day)
            
            # If end date is before start date, it's likely next year
            if period_end < period_start:
                if start_month_num > 6:  # If start is in second half of year
                    period_end = datetime(current_year + 1, end_month_num, end_day)
                else:  # If start is in first half, end might be previous year
                    period_start = datetime(current_year - 1, start_month_num, start_day)
            
        except ValueError:
            logger.error(f"Invalid date range: {start_month} {start_day} - {end_month} {end_day}")
            return []
        
        logger.info(f"📅 Mobile timecard period: {period_start.strftime('%Y-%m-%d')} to {period_end.strftime('%Y-%m-%d')}")
        
        # Extract day entries: Day In_Time Out_Time
        day_pattern = r'(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(\d{1,2}:\d{2})\s+(\d{1,2}:\d{2})'
        day_matches = re.findall(day_pattern, text, re.IGNORECASE)
        
        logger.info(f"🔍 Found {len(day_matches)} day entries")
        
        if not day_matches:
            return []
        
        # Map day abbreviations to weekday numbers (Monday=0, Sunday=6)
        day_map = {
            'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6
        }
        
        entries = []
        
        # Generate all dates in the period
        current_date = period_start
        period_dates = []
        while current_date <= period_end:
            period_dates.append(current_date)
            current_date += timedelta(days=1)
        
        # Match day entries to actual dates
        for day_abbr, in_time, out_time in day_matches:
            day_num = day_map.get(day_abbr.lower())
            if day_num is None:
                continue
            
            # Find the date in our period that matches this day of week
            matching_date = None
            for date in period_dates:
                if date.weekday() == day_num:
                    matching_date = date
                    break
            
            if not matching_date:
                logger.warning(f"No matching date found for {day_abbr}")
                continue
            
            # Calculate hours worked
            try:
                in_hour, in_min = map(int, in_time.split(':'))
                out_hour, out_min = map(int, out_time.split(':'))
                
                in_minutes = in_hour * 60 + in_min
                out_minutes = out_hour * 60 + out_min
                
                # Handle overnight shifts
                if out_minutes <= in_minutes:
                    out_minutes += 1440  # Add 24 hours
                
                total_minutes = out_minutes - in_minutes
                hours_worked = total_minutes / 60.0
                
                # Subtract standard meal break if shift is over 6 hours
                if hours_worked > 6:
                    hours_worked -= 0.5
                
                hours_worked = max(0.5, min(24.0, hours_worked))
                
            except Exception as e:
                logger.error(f"Error calculating hours for {day_abbr}: {e}")
                hours_worked = 8.0
            
            entry = {
                "date": matching_date.strftime("%Y-%m-%d"),
                "hours": round(hours_worked, 2),
                "hour_type": 1,  # Regular time
                "start_time": f"{in_hour:02d}:{in_min:02d}:00",
                "end_time": f"{out_hour:02d}:{out_min:02d}:00",
                "meal_time_start": "",  # Mobile timecard doesn't specify meal times
                "meal_time_end": ""
            }
            
            entries.append(entry)
            logger.info(f"✅ Mobile entry: {day_abbr} {matching_date.strftime('%Y-%m-%d')} {in_time}-{out_time} ({hours_worked}h)")
        
        # Fill in missing dates from the period with 0 hours
        existing_dates = {entry["date"] for entry in entries}
        for date in period_dates:
            date_str = date.strftime("%Y-%m-%d")
            if date_str not in existing_dates:
                entry = {
                    "date": date_str,
                    "hours": 0.0,
                    "hour_type": 1,
                    "start_time": "",
                    "end_time": "",
                    "meal_time_start": "",
                    "meal_time_end": ""
                }
                entries.append(entry)
        
        # Sort by date
        entries.sort(key=lambda x: x["date"])
        
        return entries
    
    def _extract_medefis_format(self, text: str, date_list: List[str]) -> List[Dict]:
        """Extract Medefis timecard format with daily entries and break times
        
        Format example:
        Wednesday
        8/7/2024
        10:00 AM
        06:30 PM
        30
        8.00 | 8.00
        """
        logger.info("🔍 Trying Medefis timecard format extraction")
        
        # Check if this looks like a Medefis timecard
        if "Timecard" not in text or "Medefis" not in text.upper():
            logger.info("❌ Not a Medefis timecard format")
            return []
        
        entries = []
        
        # Pattern to match Medefis daily entries
        # Look for: Day_Name\nDate\nStart_Time\nEnd_Time\nBreak_Minutes\nHours
        medefis_pattern = r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s*\n(\d{1,2}/\d{1,2}/\d{4})\s*\n(\d{1,2}:\d{2}\s*[AP]M)\s*\n(\d{1,2}:\d{2}\s*[AP]M)(?:\s*\d*)?\s*\n(\d+)\s*\n(\d+\.\d{2})\s*\|\s*(\d+\.\d{2})'
        
        matches = re.findall(medefis_pattern, text, re.IGNORECASE | re.MULTILINE)
        logger.info(f"🔍 Found {len(matches)} Medefis daily entries")
        
        if not matches:
            logger.info("❌ No Medefis daily entries found")
            return []
        
        for match in matches:
            day_name, date_str, start_time, end_time, break_minutes, calc_hours, total_hours = match
            
            try:
                # Parse date (M/D/YYYY format)
                date_obj = datetime.strptime(date_str, "%m/%d/%Y")
                formatted_date = date_obj.strftime("%Y-%m-%d")
                
                # Convert 12-hour to 24-hour format
                start_24h = self._convert_to_24h_format(start_time)
                end_24h = self._convert_to_24h_format(end_time)
                
                # Use the total hours from Medefis (second number in "calc | total")
                hours_worked = float(total_hours)
                
                # Calculate meal times if break > 0
                meal_start = ""
                meal_end = ""
                if int(break_minutes) > 0:
                    # Assume meal break starts 4 hours after start time
                    try:
                        start_dt = datetime.strptime(start_24h, "%H:%M:%S")
                        meal_start_dt = start_dt + timedelta(hours=4)
                        meal_end_dt = meal_start_dt + timedelta(minutes=int(break_minutes))
                        meal_start = meal_start_dt.strftime("%H:%M:%S")
                        meal_end = meal_end_dt.strftime("%H:%M:%S")
                    except:
                        pass
                
                # Create entry
                entry = {
                    "date": formatted_date,
                    "hours": hours_worked,
                    "hour_type": 1,  # Regular time
                    "start_time": start_24h,
                    "end_time": end_24h,
                    "meal_time_start": meal_start,
                    "meal_time_end": meal_end
                }
                
                entries.append(entry)
                logger.info(f"✅ Medefis entry: {formatted_date} {start_time}-{end_time} ({hours_worked}h)")
                
            except Exception as e:
                logger.error(f"❌ Error parsing Medefis entry {match}: {e}")
                continue
        
        # Fill in missing dates from the original date_list with 0 hours
        existing_dates = {entry["date"] for entry in entries}
        for date_str in date_list:
            if date_str not in existing_dates:
                entry = {
                    "date": date_str,
                    "hours": 0.0,
                    "hour_type": 1,
                    "start_time": "",
                    "end_time": "",
                    "meal_time_start": "",
                    "meal_time_end": ""
                }
                entries.append(entry)
        
        # Sort by date
        entries.sort(key=lambda x: x["date"])
        
        return entries
        logger.info("🔍 Trying Medefis format extraction")
        
        # Check if this looks like a Medefis timecard
        if "Timecard" not in text or "MEDEFIS" not in text.upper():
            return []
        
        entries = []
        
        # Enhanced pattern for Medefis format - handle various line breaks and spacing
        # Matches: Day, Date, Time In, Time Out, Break Minutes, Hours
        medefis_patterns = [
            # Pattern 1: Each field on separate lines (most common)
            r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s*\n\s*(\d{1,2}/\d{1,2}/\d{4})\s*\n\s*(\d{1,2}:\d{2}\s*[AP]M)\s*\n\s*(\d{1,2}:\d{2}\s*[AP]M)\s*\n\s*(\d+)\s*\n\s*([\d.]+)\s*\|\s*([\d.]+)',
            
            # Pattern 2: Some fields on same line
            r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2}\s*[AP]M)\s+(\d{1,2}:\d{2}\s*[AP]M)\s+(\d+)\s+([\d.]+)\s*\|\s*([\d.]+)',
            
            # Pattern 3: Mixed spacing with optional extra characters
            r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s*[^\d]*(\d{1,2}/\d{1,2}/\d{4})\s*[^\d]*(\d{1,2}:\d{2}\s*[AP]M)\s*[^\d]*(\d{1,2}:\d{2}\s*[AP]M)[^\d]*(\d+)[^\d]*([\d.]+)\s*\|\s*([\d.]+)',
        ]
        
        all_matches = []
        for pattern in medefis_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            if matches:
                all_matches.extend(matches)
                logger.info(f"🔍 Found {len(matches)} Medefis entries with pattern")
        
        if not all_matches:
            logger.info("❌ No Medefis entries found")
            return []
        
        for match in all_matches:
            try:
                day, date_str, time_in, time_out, break_mins, calc_hours, total_hours = match
                
                # Parse date (MM/DD/YYYY format)
                date_obj = datetime.strptime(date_str, "%m/%d/%Y")
                formatted_date = date_obj.strftime("%Y-%m-%d")
                
                # Convert times to 24-hour format
                time_in_24h = self._convert_to_24h_format(time_in)
                time_out_24h = self._convert_to_24h_format(time_out)
                
                # Use the total hours from the timecard
                hours_worked = float(total_hours)
                
                # Calculate meal break times if break minutes provided
                meal_start = ""
                meal_end = ""
                if int(break_mins) > 0:
                    # Estimate meal break in middle of shift
                    try:
                        in_dt = datetime.strptime(time_in_24h, "%H:%M:%S")
                        out_dt = datetime.strptime(time_out_24h, "%H:%M:%S")
                        
                        # If overnight shift, adjust out time
                        if out_dt < in_dt:
                            out_dt += timedelta(days=1)
                        
                        # Calculate midpoint for meal break
                        shift_duration = out_dt - in_dt
                        meal_start_dt = in_dt + shift_duration / 2
                        meal_end_dt = meal_start_dt + timedelta(minutes=int(break_mins))
                        
                        meal_start = meal_start_dt.strftime("%H:%M:%S")
                        meal_end = meal_end_dt.strftime("%H:%M:%S")
                        
                    except:
                        pass  # Keep empty if calculation fails
                
                # Create entry
                entry = {
                    "date": formatted_date,
                    "hours": round(hours_worked, 2),
                    "hour_type": 1,  # Regular time
                    "start_time": time_in_24h,
                    "end_time": time_out_24h,
                    "meal_time_start": meal_start,
                    "meal_time_end": meal_end
                }
                
                entries.append(entry)
                logger.info(f"✅ Medefis entry: {day} {formatted_date} {time_in}-{time_out} ({hours_worked}h, {break_mins}min break)")
                
            except Exception as e:
                logger.error(f"❌ Error parsing Medefis entry {match}: {e}")
                continue
        
        # Remove duplicates (same date)
        seen_dates = set()
        unique_entries = []
        for entry in entries:
            if entry["date"] not in seen_dates:
                unique_entries.append(entry)
                seen_dates.add(entry["date"])
        
        return unique_entries if len(unique_entries) > 0 else []
    
    def _extract_fallback_format(self, text: str, date_list: List[str]) -> List[Dict]:
        """Fallback extraction for Alexis Broomes time-range format"""
        entries = []
        
        # Enhanced fallback for "08:00 - 17:13" format (Alexis Broomes style)
        time_range_pattern = r'(\d{2}:\d{2})\s*[-–]\s*(\d{2}:\d{2})'
        time_ranges = re.findall(time_range_pattern, text)
        
        # Extract all times and hours from text
        all_times = re.findall(r'(\d{1,2}:\d{2}\s*[AP]M)', text)
        all_hours = re.findall(r'(\d+\.\d{2})\s*hrs', text)
        
        # Filter hours to reasonable daily values
        valid_hours = [float(h) for h in all_hours if 0 < float(h) <= 24]
        
        # Create entries for each date in date_list
        for i, date_str in enumerate(date_list):
            # Use time ranges if available, otherwise fall back to AM/PM times
            if i < len(time_ranges):
                time_in = f"{time_ranges[i][0]}:00"  # Convert to 24h format with seconds
                time_out = f"{time_ranges[i][1]}:00"
                hours = valid_hours[i] if i < len(valid_hours) else 0.0
            else:
                # Fallback to AM/PM pattern matching
                time_in = all_times[i*2] if i*2 < len(all_times) else ""
                time_out = all_times[i*2+1] if i*2+1 < len(all_times) else ""
                hours = valid_hours[i] if i < len(valid_hours) else 0.0
                
                # Convert AM/PM to 24h format
                time_in = self._convert_to_24h_format(time_in) if time_in else ""
                time_out = self._convert_to_24h_format(time_out) if time_out else ""
            
            entry = {
                "date": date_str,
                "hours": hours,
                "hour_type": 1,
                "start_time": time_in,
                "end_time": time_out,
                "meal_time_start": "",
                "meal_time_end": ""
            }
            entries.append(entry)
        
        return entries
    
    def _convert_to_24h_format(self, time_str: str) -> str:
        """Convert time string from 12-hour to 24-hour format"""
        try:
            if not time_str:
                return ""
            
            # Clean up the time string
            time_str = time_str.strip().replace(" ", "")
            
            # Parse 12-hour format
            time_obj = datetime.strptime(time_str, "%I:%M%p")
            return time_obj.strftime("%H:%M:%S")
        except:
            return ""
    
    def _extract_hours_ml(self, entities: List[ExtractedEntity], text: str, date_list: List[str]) -> Dict[str, float]:
        """Extract hours using ML classification"""
        hours_dict = {}
        
        # Look for HOURS_SEGMENT entities
        hours_entities = [e for e in entities if e.label == 'HOURS_SEGMENT']
        
        for entity in hours_entities:
            # Extract numeric values from the segment
            numbers = re.findall(r'\d+\.?\d*', entity.text)
            if numbers:
                try:
                    hours_value = float(numbers[0])
                    if 0 < hours_value <= 24:  # Reasonable hours range
                        # Try to associate with a date
                        associated_date = self._associate_with_date(entity, text, date_list)
                        if associated_date:
                            hours_dict[associated_date] = hours_value
                except ValueError:
                    continue
        
        return hours_dict
    
    def _extract_times_ml(self, entities: List[ExtractedEntity], text: str, date_list: List[str]) -> Dict[str, Dict[str, str]]:
        """Extract times using ML classification"""
        times_dict = {}
        
        # Look for TIME_SEGMENT entities
        time_entities = [e for e in entities if e.label == 'TIME_SEGMENT']
        
        for entity in time_entities:
            # Extract time patterns
            time_patterns = re.findall(r'\d{1,2}:\d{2}(?:\s*[AP]M)?', entity.text, re.IGNORECASE)
            if time_patterns:
                # Try to classify time type (start, end, meal)
                time_type = self._classify_time_type(entity.text)
                associated_date = self._associate_with_date(entity, text, date_list)
                
                if associated_date:
                    if associated_date not in times_dict:
                        times_dict[associated_date] = {}
                    
                    parsed_time = self._parse_time_format(time_patterns[0])
                    if parsed_time:
                        times_dict[associated_date][time_type] = parsed_time
        
        return times_dict
    
    def _classify_time_type(self, text: str) -> str:
        """Classify time as start, end, or meal"""
        text_lower = text.lower()
        
        if any(keyword in text_lower for keyword in ['start', 'in', 'begin']):
            return 'start'
        elif any(keyword in text_lower for keyword in ['end', 'out', 'finish']):
            return 'end'
        elif any(keyword in text_lower for keyword in ['meal', 'lunch', 'break']):
            return 'meal_start'
        
        return 'start'  # Default
    
    def _associate_with_date(self, entity: ExtractedEntity, text: str, date_list: List[str]) -> Optional[str]:
        """Associate an entity with a date from the date list"""
        # Simple heuristic: find the closest date mention
        entity_pos = entity.start_pos
        
        # Look for date patterns near the entity
        for date_str in date_list:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            day_name = date_obj.strftime('%a').lower()
            
            # Check if day name appears near the entity
            start_search = max(0, entity_pos - 100)
            end_search = min(len(text), entity_pos + 100)
            context = text[start_search:end_search].lower()
            
            if day_name in context:
                return date_str
        
        # Fallback: return first date in list
        return date_list[0] if date_list else None
    
    def _parse_time_format(self, time_str: str) -> str:
        """Parse time string to standard format"""
        try:
            # Handle various time formats
            if re.search(r'\d{1,2}:\d{2}\s*[AP]M', time_str, re.IGNORECASE):
                parsed = datetime.strptime(time_str.upper().replace(' ', ''), '%I:%M%p')
            else:
                parsed = datetime.strptime(time_str, '%H:%M')
            
            return parsed.strftime('%H:%M:%S')
        except ValueError:
            return ""
    
    def _calculate_confidence_score(self, entities: List[ExtractedEntity], clustered_data: Dict) -> float:
        """Calculate overall confidence score for the parsing"""
        if not entities:
            return 0.0
        
        # Base score from entity confidences
        entity_scores = [e.confidence for e in entities if e.confidence > 0]
        base_score = np.mean(entity_scores) if entity_scores else 0.0
        
        # Boost for having multiple types of entities
        entity_types = set(e.label for e in entities)
        type_diversity_bonus = min(0.3, len(entity_types) * 0.1)
        
        # Boost for successful clustering
        clustering_bonus = 0.2 if clustered_data.get('clusters') else 0.0
        
        total_score = base_score + type_diversity_bonus + clustering_bonus
        return min(1.0, total_score)

# Integration function to replace the regex-heavy parsing
def parse_timesheet_ml(text: str) -> Tuple[str, str, str, List[Dict]]:
    """ML-based timesheet parsing to replace regex-heavy approach"""
    parser = MLTimesheetParser()
    result = parser.parse_timesheet_ml(text)
    
    logger.info(f"ML parsing confidence: {result.confidence_score:.2f}")
    
    return (
        result.worker_name,
        result.start_date,
        result.end_date,
        result.entries
    )
