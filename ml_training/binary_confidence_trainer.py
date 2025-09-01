#!/usr/bin/env python3
"""
Binary Confidence ML Trainer
Trains binary classifiers to determine if text contains specific types of information
"""

import os
import sys
import joblib
import json
from datetime import datetime
from typing import Dict, List, Tuple, Any
from pathlib import Path

# ML imports
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

# Add app directory to path
sys.path.append('/app')

# Import training data
from data.worker_names_data import get_worker_name_training_data
from data.hours_patterns_data import get_hours_training_data
from data.date_patterns_data import get_date_training_data
from data.client_names_data import get_client_training_data

class BinaryConfidenceTrainer:
    """Binary classifier trainer for confidence scoring"""
    
    def __init__(self):
        self.models_dir = Path("/app/ml_models")
        self.models_dir.mkdir(exist_ok=True)
        
        # Simple binary classifiers - much faster training
        self.classifier_params = {
            'max_iter': 1000,
            'random_state': 42
        }
        
        # Simple vectorizer params
        self.vectorizer_params = {
            'max_features': 5000,
            'ngram_range': (1, 2),
            'stop_words': 'english'
        }
    
    def prepare_binary_training_data(self, data_type: str) -> Tuple[List[str], List[int]]:
        """
        Prepare binary classification data (1=contains info, 0=doesn't contain info)
        """
        print(f"🔄 Preparing {data_type} binary training data...")
        
        texts = []
        labels = []
        
        if data_type == "worker_name":
            # Get positive examples
            training_data = get_worker_name_training_data()
            for text, label in training_data:
                texts.append(text)
                labels.append(label)  # Already 1 or 0
                
        elif data_type == "hours":
            # Get positive examples
            training_data = get_hours_training_data()
            for text, label in training_data:
                texts.append(text)
                labels.append(label)  # Already 1 or 0
                
        elif data_type == "date":
            # Get positive examples
            training_data = get_date_training_data()
            for text, label in training_data:
                texts.append(text)
                labels.append(label)  # Already 1 or 0
                
        elif data_type == "client_name":
            # Get positive examples
            training_data = get_client_training_data()
            for text, label in training_data:
                texts.append(text)
                labels.append(label)  # Already 1 or 0
        
        print(f"✓ Prepared {len(texts)} samples for {data_type}")
        print(f"  - Positive samples: {sum(labels)}")
        print(f"  - Negative samples: {len(labels) - sum(labels)}")
        
        return texts, labels
    
    def train_binary_classifier(self, data_type: str) -> Tuple[Any, Any, float]:
        """Train a binary classifier for a specific data type"""
        
        # Get training data
        texts, labels = self.prepare_binary_training_data(data_type)
        
        if len(texts) < 10:
            print(f"❌ Insufficient training data for {data_type}")
            return None, None, 0.0
        
        # Create vectorizer
        vectorizer = TfidfVectorizer(**self.vectorizer_params)
        
        # Vectorize texts
        X = vectorizer.fit_transform(texts)
        y = labels
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Train classifier
        classifier = LogisticRegression(**self.classifier_params)
        classifier.fit(X_train, y_train)
        
        # Evaluate
        y_pred = classifier.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        print(f"✓ {data_type} Binary Classifier accuracy: {accuracy:.3f}")
        
        return classifier, vectorizer, accuracy
    
    def train_all(self) -> bool:
        """Train all binary classifiers"""
        
        print("🤖 Starting Binary Confidence ML training...")
        
        models = {}
        vectorizers = {}
        accuracies = {}
        
        # Train each classifier
        classifier_types = ["worker_name", "hours", "date", "client_name"]
        
        for classifier_type in classifier_types:
            print(f"\n🔄 Training {classifier_type} Binary Classifier...")
            
            try:
                model, vectorizer, accuracy = self.train_binary_classifier(classifier_type)
                
                if model is not None:
                    models[classifier_type] = model
                    vectorizers[classifier_type] = vectorizer
                    accuracies[classifier_type] = accuracy
                    
                    # Save model
                    model_path = self.models_dir / f"{classifier_type}_binary_classifier.pkl"
                    joblib.dump(model, model_path)
                    
                    # Save vectorizer
                    vectorizer_path = self.models_dir / f"{classifier_type}_binary_vectorizer.pkl"
                    joblib.dump(vectorizer, vectorizer_path)
                    
                    print(f"✓ Saved {classifier_type} binary model and vectorizer")
                    
            except Exception as e:
                print(f"❌ Failed to train {classifier_type}: {e}")
                continue
        
        # Save metadata
        metadata = {
            'model_type': 'binary_confidence',
            'trained_at': datetime.now().isoformat(),
            'classifiers': list(models.keys()),
            'accuracies': accuracies,
            'total_models': len(models)
        }
        
        metadata_path = self.models_dir / "binary_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"\n🎉 Binary ML training completed!")
        print(f"✓ Trained {len(models)} binary classifiers")
        print(f"✓ Average accuracy: {sum(accuracies.values()) / len(accuracies):.3f}")
        print(f"✓ Models saved to: {self.models_dir}")
        
        return len(models) > 0

def main():
    """Main training function"""
    try:
        trainer = BinaryConfidenceTrainer()
        success = trainer.train_all()
        
        if success:
            print("\n✅ Binary ML training completed successfully!")
            return 0
        else:
            print("\n❌ Binary ML training failed!")
            return 1
            
    except Exception as e:
        print(f"\n💥 Training error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())
