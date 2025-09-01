"""
Training script for improving the ML timesheet parser
This script can be used to continuously improve the ML models with new data
"""

import json
import pandas as pd
from typing import List, Dict, Tuple
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib
from datetime import datetime
import os
import structlog

logger = structlog.get_logger("ml_timesheet_trainer")

class TimesheetMLTrainer:
    """Class for training and improving the ML timesheet parser"""
    
    def __init__(self, model_save_path: str = "models/"):
        self.model_save_path = model_save_path
        os.makedirs(model_save_path, exist_ok=True)
        
    def create_training_data_from_examples(self, examples: List[Dict]) -> Tuple[List[str], List[int]]:
        """
        Create training data from example timesheet texts and their labels
        
        Args:
            examples: List of dicts with 'text' and 'label' keys
        
        Returns:
            Tuple of (texts, labels)
        """
        texts = []
        labels = []
        
        for example in examples:
            text = example.get('text', '')
            label = example.get('label', 0)
            
            # Create multiple training samples from each text
            # Split into sentences and classify each
            sentences = text.split('\n')
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) > 10:  # Filter out very short sentences
                    texts.append(sentence)
                    
                    # Automatic labeling based on content
                    sentence_lower = sentence.lower()
                    
                    # Date-related sentences
                    if any(keyword in sentence_lower for keyword in ['date', 'period', 'week', 'ending', 'from', 'to']):
                        labels.append(1)  # Date
                    # Time-related sentences  
                    elif any(keyword in sentence_lower for keyword in ['time', 'am', 'pm', ':', 'start', 'end']):
                        labels.append(2)  # Time
                    # Hours-related sentences
                    elif any(keyword in sentence_lower for keyword in ['hours', 'hrs', 'worked', 'total']):
                        labels.append(3)  # Hours
                    # Name-related sentences
                    elif any(keyword in sentence_lower for keyword in ['worker', 'employee', 'name']):
                        labels.append(4)  # Name
                    else:
                        labels.append(0)  # Other
        
        return texts, labels
    
    def train_classification_models(self, training_data: List[Dict]):
        """
        Train classification models for different timesheet components
        
        Args:
            training_data: List of training examples
        """
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.ensemble import RandomForestClassifier
        
        logger.info("Creating training data...")
        texts, labels = self.create_training_data_from_examples(training_data)
        
        if len(texts) < 10:
            logger.warning("Not enough training data. Need at least 10 examples.")
            return
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.2, random_state=42
        )
        
        # Train TF-IDF vectorizer
        logger.info("Training TF-IDF vectorizer...")
        vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        X_train_vec = vectorizer.fit_transform(X_train)
        X_test_vec = vectorizer.transform(X_test)
        
        # Train classifiers
        models = {
            'logistic_regression': LogisticRegression(random_state=42),
            'random_forest': RandomForestClassifier(n_estimators=100, random_state=42)
        }
        
        for model_name, model in models.items():
            logger.info(f"Training {model_name}...")
            model.fit(X_train_vec, y_train)
            
            # Evaluate
            y_pred = model.predict(X_test_vec)
            accuracy = accuracy_score(y_test, y_pred)
            logger.info(f"{model_name} accuracy: {accuracy:.3f}")
            
            # Save model
            model_path = os.path.join(self.model_save_path, f"{model_name}.joblib")
            joblib.dump(model, model_path)
            logger.info(f"Saved {model_name} to {model_path}")
        
        # Save vectorizer
        vectorizer_path = os.path.join(self.model_save_path, "vectorizer.joblib")
        joblib.dump(vectorizer, vectorizer_path)
        logger.info(f"Saved vectorizer to {vectorizer_path}")
    
    def create_sample_training_data(self) -> List[Dict]:
        """Create sample training data for demonstration"""
        return [
            {
                'text': '''Worker: John Smith
                          Period: 01/15/2024 - 01/21/2024
                          Monday: 8:00 AM - 5:00 PM, 8.0 hours
                          Tuesday: 9:00 AM - 6:00 PM, 8.0 hours
                          Total: 40.0 hours''',
                'label': 'timesheet'
            },
            {
                'text': '''Employee: Sarah Johnson
                          Week ending: 03/22/2024
                          Regular hours: 37.5
                          Overtime: 2.5 hours''',
                'label': 'timesheet'
            },
            {
                'text': '''Time In: 8:30 AM
                          Time Out: 5:30 PM
                          Meal: 12:00 PM - 1:00 PM
                          Hours worked: 8.0''',
                'label': 'timesheet'
            },
            {
                'text': '''This is just a random document
                          with no timesheet information
                          about various topics''',
                'label': 'other'
            }
        ]
    
    def train_name_extraction_model(self, examples: List[Dict]):
        """
        Train a model specifically for name extraction
        
        Args:
            examples: List of examples with 'text' and 'extracted_name' keys
        """
        # This could be enhanced with a more sophisticated NER model
        # For now, we'll use pattern-based rules with ML validation
        pass
    
    def evaluate_parser_performance(self, test_cases: List[Dict]) -> Dict:
        """
        Evaluate the performance of the timesheet parser
        
        Args:
            test_cases: List of test cases with 'text' and expected outputs
        
        Returns:
            Dictionary with performance metrics
        """
        from app.services.hybrid_timesheet_parser import parse_timesheet_hybrid
        
        results = {
            'total_cases': len(test_cases),
            'successful_parses': 0,
            'name_accuracy': 0,
            'date_accuracy': 0,
            'hours_accuracy': 0
        }
        
        name_correct = 0
        date_correct = 0
        hours_correct = 0
        
        for test_case in test_cases:
            try:
                text = test_case['text']
                expected = test_case['expected']
                
                # Parse with hybrid method
                worker_name, start_date, end_date, entries = parse_timesheet_hybrid(text)
                
                results['successful_parses'] += 1
                
                # Check name accuracy
                if expected.get('worker_name') and worker_name != "Unknown":
                    if expected['worker_name'].lower() in worker_name.lower():
                        name_correct += 1
                
                # Check date accuracy
                if expected.get('start_date') and start_date:
                    if expected['start_date'] == start_date:
                        date_correct += 1
                
                # Check hours accuracy (within reasonable range)
                if expected.get('total_hours') and entries:
                    total_parsed_hours = sum(entry.get('hours', 0) for entry in entries)
                    expected_hours = expected['total_hours']
                    if abs(total_parsed_hours - expected_hours) <= 2.0:  # Within 2 hours
                        hours_correct += 1
                        
            except Exception as e:
                logger.error(f"Error parsing test case: {e}")
                continue
        
        # Calculate accuracy percentages
        if results['successful_parses'] > 0:
            results['name_accuracy'] = name_correct / results['successful_parses']
            results['date_accuracy'] = date_correct / results['successful_parses']
            results['hours_accuracy'] = hours_correct / results['successful_parses']
        
        return results
    
    def save_training_example(self, text: str, parsed_result: Dict, human_verified: Dict):
        """
        Save a training example for future model improvement
        
        Args:
            text: Original timesheet text
            parsed_result: Result from ML parser
            human_verified: Human-verified correct result
        """
        training_example = {
            'timestamp': datetime.now().isoformat(),
            'text': text,
            'ml_result': parsed_result,
            'verified_result': human_verified,
            'accuracy_score': self._calculate_accuracy(parsed_result, human_verified)
        }
        
        # Save to JSON file
        filename = f"training_example_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(self.model_save_path, "training_data", filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w') as f:
            json.dump(training_example, f, indent=2)
        
        logger.info(f"Saved training example to {filepath}")
    
    def _calculate_accuracy(self, ml_result: Dict, verified_result: Dict) -> float:
        """Calculate accuracy score between ML result and verified result"""
        score = 0.0
        total_fields = 0
        
        # Compare each field
        fields_to_compare = ['worker_name', 'start_date', 'end_date']
        
        for field in fields_to_compare:
            total_fields += 1
            if ml_result.get(field) == verified_result.get(field):
                score += 1.0
        
        # Compare entries (simplified)
        ml_entries = ml_result.get('entries', [])
        verified_entries = verified_result.get('entries', [])
        
        if ml_entries and verified_entries:
            total_fields += 1
            ml_total_hours = sum(entry.get('hours', 0) for entry in ml_entries)
            verified_total_hours = sum(entry.get('hours', 0) for entry in verified_entries)
            
            if abs(ml_total_hours - verified_total_hours) <= 1.0:  # Within 1 hour
                score += 1.0
        
        return score / total_fields if total_fields > 0 else 0.0

def main():
    """Main training function"""
    trainer = TimesheetMLTrainer()
    
    # Create and train with sample data
    logger.info("Creating sample training data...")
    sample_data = trainer.create_sample_training_data()
    
    logger.info("Training classification models...")
    trainer.train_classification_models(sample_data)
    
    # Create test cases for evaluation
    test_cases = [
        {
            'text': '''Worker: Alice Brown
                      Period: 02/01/2024 - 02/07/2024
                      Monday: 8.0 hours
                      Tuesday: 8.0 hours
                      Wednesday: 8.0 hours
                      Thursday: 8.0 hours
                      Friday: 8.0 hours''',
            'expected': {
                'worker_name': 'Alice Brown',
                'start_date': '2024-02-01',
                'total_hours': 40.0
            }
        }
    ]
    
    logger.info("Evaluating parser performance...")
    results = trainer.evaluate_parser_performance(test_cases)
    logger.info(f"Evaluation results: {results}")

if __name__ == "__main__":
    main()
