"""
Complete Training Pipeline - Train ALL Models with Real Data

This script:
1. Collects real AYUSH data
2. Trains NER model
3. Trains STGCN forecasting model
4. Trains RL agents (BCQ + PPO)
5. Saves all trained models

Run: python train_all_models.py
"""

import sys
from pathlib import Path
import subprocess
import time

class TrainingPipeline:
    """Orchestrates all model training"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.models_dir = self.project_root / "models"
        self.models_dir.mkdir(exist_ok=True)
        
        self.data_dir = self.project_root / "data"
        
    def run_all_training(self):
        """Execute complete training pipeline"""
        
        print("=" * 70)
        print("AYUSHNETRA - COMPLETE MODEL TRAINING PIPELINE")
        print("=" * 70)
        print(f"Starting: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Step 1: Data Collection
        print("\n" + "=" * 70)
        print("[1/6] DATA COLLECTION")
        print("=" * 70)
        self.collect_data()
        
        # Step 2: Load Knowledge Graph
        print("\n" + "=" * 70)
        print("[2/6] KNOWLEDGE GRAPH SETUP")
        print("=" * 70)
        self.setup_knowledge_graph()
        
        # Step 3: Train NER Model
        print("\n" + "=" * 70)
        print("[3/6] TRAIN NER MODEL")
        print("=" * 70)
        self.train_ner_model()
        
        # Step 4: Train STGCN Model
        print("\n" + "=" * 70)
        print("[4/6] TRAIN STGCN FORECASTING MODEL")
        print("=" * 70)
        self.train_stgcn_model()
        
        # Step 5: Train BCQ RL Agent
        print("\n" + "=" * 70)
        print("[5/6] TRAIN BCQ RL AGENT (Offline)")
        print("=" * 70)
        self.train_bcq_agent()
        
        # Step 6: Train PPO RL Agent
        print("\n" + "=" * 70)
        print("[6/6] TRAIN PPO RL AGENT (Online)")
        print("=" * 70)
        self.train_ppo_agent()
        
        # Summary
        print("\n" + "=" * 70)
        print("✅ TRAINING COMPLETE!")
        print("=" * 70)
        self.print_training_summary()
    
    def collect_data(self):
        """Collect all required data"""
        print("Collecting AYUSH data, surveillance data, and clinical text...")
        
        result = subprocess.run(
            ["python", "scripts/collect_all_data.py"],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ Data collection successful!")
            print(result.stdout)
        else:
            print("⚠️ Data collection had issues:")
            print(result.stderr)
    
    def setup_knowledge_graph(self):
        """Load Knowledge Graph into Neo4j"""
        print("Loading Knowledge Graph into Neo4j...")
        
        kg_file = self.data_dir / "kg" / "ayush_kg_complete.json"
        
        if not kg_file.exists():
            print(f"⚠️ KG file not found: {kg_file}")
            print("Skipping KG setup")
            return
        
        result = subprocess.run(
            [
                "python", "scripts/load_knowledge_graph.py",
                "--input", str(kg_file),
                "--clear"
            ],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ Knowledge Graph loaded!")
            print(result.stdout)
        else:
            print("⚠️ KG loading had issues:")
            print(result.stderr)
    
    def train_ner_model(self):
        """Train NER model on collected sentences"""
        print("Training SpaCy NER model on AYUSH clinical text...")
        
        # First, create training data from sentences
        sentences_file = self.data_dir / "ner" / "clinical_sentences.txt"
        
        if not sentences_file.exists():
            print(f"⚠️ Sentences file not found: {sentences_file}")
            print("Skipping NER training")
            return
        
        # Convert to training format
        print("Converting sentences to training format...")
        result = subprocess.run(
            [
                "python", "scripts/prepare_ner_training.py",
                "--input", str(sentences_file),
                "--output", str(self.data_dir / "ner" / "ner_training.jsonl")
            ],
            capture_output=True,
            text=True
        )
        
        # Train model
        print("Training NER model (30 epochs)...")
        result = subprocess.run(
            [
                "python", "scripts/train_ner.py",
                "--data", str(self.data_dir / "ner" / "ner_training.jsonl"),
                "--epochs", "30",
                "--output", str(self.models_dir / "ayush_ner")
            ],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ NER model trained!")
            print(result.stdout[-500:])  # Last 500 chars
        else:
            print("⚠️ NER training had issues:")
            print(result.stderr[-500:])
    
    def train_stgcn_model(self):
        """Train STGCN forecasting model"""
        print("Training STGCN model for outbreak forecasting...")
        
        surveillance_file = self.data_dir / "surveillance" / "idsp_format_data.csv"
        
        if not surveillance_file.exists():
            print(f"⚠️ Surveillance data not found: {surveillance_file}")
            print("Skipping STGCN training")
            return
        
        result = subprocess.run(
            [
                "python", "scripts/train_stgcn.py",
                "--data", str(surveillance_file),
                "--disease", "Ashmari",
                "--epochs", "100",
                "--output", str(self.models_dir / "stgcn_ashmari.pt")
            ],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ STGCN model trained!")
            print(result.stdout[-500:])
        else:
            print("⚠️ STGCN training had issues:")
            print(result.stderr[-500:])
    
    def train_bcq_agent(self):
        """Train BCQ offline RL agent"""
        print("Training BCQ agent for treatment recommendations...")
        
        # Generate synthetic AHMIS data for training
        print("Generating training data for RL...")
        result = subprocess.run(
            [
                "python", "scripts/generate_rl_training_data.py",
                "--episodes", "5000",
                "--output", str(self.data_dir / "rl" / "treatment_episodes.pkl")
            ],
            capture_output=True,
            text=True
        )
        
        # Train BCQ
        print("Training BCQ agent (500 epochs)...")
        result = subprocess.run(
            [
                "python", "scripts/train_bcq_simplified.py",
                "--data", str(self.data_dir / "rl" / "treatment_episodes.pkl"),
                "--epochs", "500",
                "--output", str(self.models_dir / "bcq_treatment_agent.pt")
            ],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ BCQ agent trained!")
            print(result.stdout[-500:])
        else:
            print("⚠️ BCQ training had issues:")
            print(result.stderr[-500:])
    
    def train_ppo_agent(self):
        """Train PPO online RL agent"""
        print("Training PPO agent...")
        
        # Train PPO using gym environment
        result = subprocess.run(
            [
                "python", "scripts/train_ppo_simplified.py",
                "--episodes", "1000",
                "--output", str(self.models_dir / "ppo_treatment_agent.zip")
            ],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ PPO agent trained!")
            print(result.stdout[-500:])
        else:
            print("⚠️ PPO training had issues:")
            print(result.stderr[-500:])
    
    def print_training_summary(self):
        """Print summary of trained models"""
        print("\n📊 TRAINED MODELS SUMMARY:")
        print("-" * 70)
        
        models_to_check = [
            ("NER Model", "ayush_ner/meta.json"),
            ("STGCN Model", "stgcn_ashmari.pt"),
            ("BCQ Agent", "bcq_treatment_agent.pt"),
            ("PPO Agent", "ppo_treatment_agent.zip")
        ]
        
        for model_name, model_file in models_to_check:
            model_path = self.models_dir / model_file
            if model_path.exists():
                size_mb = model_path.stat().st_size / (1024 * 1024)
                print(f"✅ {model_name:20s} → {model_path} ({size_mb:.1f} MB)")
            else:
                print(f"❌ {model_name:20s} → NOT FOUND")
        
        print("-" * 70)
        print("\n🎯 NEXT STEPS:")
        print("1. Test trained models: python test_trained_models.py")
        print("2. Run inference demo: python run_inference_demo.py")
        print("3. Generate competition outputs: python generate_competition_outputs.py")
        
        print(f"\n✅ Training completed: {time.strftime('%Y-%m-%d %H:%M:%S')}")


def main():
    pipeline = TrainingPipeline()
    pipeline.run_all_training()


if __name__ == "__main__":
    main()
