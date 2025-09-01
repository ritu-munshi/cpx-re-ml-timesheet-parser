#!/usr/bin/env python3
"""
Train ML models for timesheet parsing in Docker
Uses our comprehensive external data files training system
"""

import sys
import os
import argparse
from pathlib import Path

def main():
    """Main training function for Docker environment"""
    parser = argparse.ArgumentParser(description="Train ML models for timesheet parsing")
    parser.add_argument("--model-dir", default="ml_models", help="Directory to save models")
    parser.add_argument("--feedback-dir", default="ml_feedback", help="Directory for feedback data")
    parser.add_argument("--quiet", action="store_true", help="Reduce output verbosity")
    
    args = parser.parse_args()
    
    print("🐳 DOCKER ML TRAINING - COMPREHENSIVE SYSTEM")
    print("=" * 60)
    
    # Add root directory and current directory to path for external data imports
    current_dir = Path(__file__).parent
    root_dir = current_dir.parent
    sys.path.insert(0, str(root_dir))
    sys.path.insert(0, str(current_dir))
    
    # Ensure model directory exists
    os.makedirs(args.model_dir, exist_ok=True)
    
    try:
        # Import our comprehensive ML trainer
        from simple_ml_trainer_clean import SimpleMLTrainer
        print("✓ Using comprehensive ML trainer with external data")
        
        # Initialize trainer
        trainer = SimpleMLTrainer(model_dir=args.model_dir)
        
        # Train all models
        print(f"🤖 Training models in Docker environment...")
        print(f"📁 Model directory: {args.model_dir}")
        
        # Get training data
        training_data = trainer.get_training_data()
        total_samples = sum(len(data) for data in training_data.values())
        print(f"📊 Total training samples: {total_samples}")
        
        # Train all classifiers
        results = trainer.train_all_models()
        
        # Save models
        trainer.save_models()
        
        # Summary
        print("\n" + "=" * 60)
        print("✅ DOCKER TRAINING COMPLETE!")
        print("=" * 60)
        
        for classifier_name, result in results.items():
            if isinstance(result, dict) and 'accuracy' in result:
                print(f"{classifier_name}: {result['accuracy']:.3f} accuracy ({result['training_samples']} samples)")
            else:
                print(f"{classifier_name}: {result:.3f} accuracy")
        
        print(f"\n📁 Models saved to: {args.model_dir}/")
        print("🚀 Ready for production use!")
        
        return True
        
    except ImportError as e:
        print(f"❌ Could not import ML trainer: {e}")
        print("⚠ Make sure all external data files are present:")
        required_files = [
            "worker_names_data.py",
            "client_names_data.py", 
            "date_patterns_data.py",
            "time_patterns_data.py",
            "hours_patterns_data.py",
            "simple_ml_trainer_clean.py"
        ]
        
        for file in required_files:
            if os.path.exists(file):
                print(f"  ✓ {file}")
            else:
                print(f"  ❌ {file} - MISSING!")
        
        return False
        
    except Exception as e:
        print(f"❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
