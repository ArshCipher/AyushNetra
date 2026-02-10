"""
Explore Downloaded Kaggle AYUSH Datasets
Quick overview of what data we have and how to use it
"""

import pandas as pd
from pathlib import Path
import json

def explore_kaggle_datasets():
    """Explore all downloaded Kaggle AYUSH datasets"""
    
    print("=" * 80)
    print("KAGGLE AYUSH DATASETS EXPLORATION")
    print("=" * 80)
    print()
    
    kaggle_dir = Path('data/kaggle')
    
    if not kaggle_dir.exists():
        print("❌ Kaggle data directory not found!")
        print(f"   Expected: {kaggle_dir.absolute()}")
        return
    
    # List all datasets
    datasets = list(kaggle_dir.iterdir())
    
    print(f"Found {len(datasets)} datasets:")
    print()
    
    # ========================================================================
    # 1. Prakriti Dataset
    # ========================================================================
    print("[1/6] PRAKRITI DATASET")
    print("-" * 80)
    prakriti_file = kaggle_dir / 'prakriti-updated' / 'Updated_Prakriti_With_Features.csv'
    
    if prakriti_file.exists():
        df = pd.read_csv(prakriti_file)
        print(f"✅ File: {prakriti_file.name}")
        print(f"   Rows: {len(df):,}")
        print(f"   Columns: {len(df.columns)}")
        print(f"   Columns: {', '.join(df.columns[:10])}...")
        print()
        print("   Sample data:")
        print(df.head(3).to_string(index=False))
        print()
        print("   Use case: Prakriti classification for personalized treatment")
        print()
    else:
        print(f"❌ File not found: {prakriti_file}")
        print()
    
    # ========================================================================
    # 2. Dosha Dataset
    # ========================================================================
    print("[2/6] DOSHA DATASET")
    print("-" * 80)
    # This might be a notebook, need to check
    dosha_dir = kaggle_dir / 'ayurveda-dosha'
    if dosha_dir.exists():
        files = list(dosha_dir.glob('*'))
        print(f"✅ Directory: {dosha_dir.name}")
        print(f"   Files: {len(files)}")
        for f in files:
            print(f"   - {f.name}")
        print()
        print("   Use case: Dosha analysis and prediction")
        print()
    
    # ========================================================================
    # 3. Ayurveda Texts
    # ========================================================================
    print("[3/6] AYURVEDA TEXTS DATASET")
    print("-" * 80)
    texts_dir = kaggle_dir / 'ayurveda-texts-english'
    if texts_dir.exists():
        files = list(texts_dir.glob('*'))
        print(f"✅ Directory: {texts_dir.name}")
        print(f"   Files: {len(files)}")
        
        # Try to find CSV or text files
        for f in files[:5]:  # Show first 5 files
            if f.is_file():
                size = f.stat().st_size / (1024 * 1024)  # MB
                print(f"   - {f.name} ({size:.2f} MB)")
        
        print()
        print("   Use case: Training NER models, text corpus for AYUSH entities")
        print()
    
    # ========================================================================
    # 4. National Ayurveda Morbidity Codes
    # ========================================================================
    print("[4/6] NATIONAL AYURVEDA MORBIDITY CODES")
    print("-" * 80)
    morbidity_file = kaggle_dir / 'ayurveda-dataset' / 'NATIONAL AYURVEDA MORBIDITY CODES.csv'
    
    if morbidity_file.exists():
        df = pd.read_csv(morbidity_file)
        print(f"✅ File: {morbidity_file.name}")
        print(f"   Rows: {len(df):,}")
        print(f"   Columns: {', '.join(df.columns)}")
        print()
        print("   Sample data:")
        print(df.head(5).to_string(index=False))
        print()
        print("   Use case: Map ICD codes to AYUSH disease classifications")
        print()
    
    # ========================================================================
    # 5. Psychology Treatment Dataset
    # ========================================================================
    print("[5/6] PSYCHOLOGY + AYURVEDA TREATMENT DATASET")
    print("-" * 80)
    psych_file = kaggle_dir / 'treatment-for-psychology-patients-using-ayurveda' / 'ayurveda_psychology_wellness_dataset.csv'
    
    if psych_file.exists():
        df = pd.read_csv(psych_file)
        print(f"✅ File: {psych_file.name}")
        print(f"   Rows: {len(df):,}")
        print(f"   Columns: {', '.join(df.columns)}")
        print()
        print("   Sample data:")
        print(df.head(3).to_string(index=False))
        print()
        print("   Use case: Mental health + AYUSH treatment recommendations")
        print()
    
    # ========================================================================
    # 6. All India Drug Bank
    # ========================================================================
    print("[6/6] ALL INDIA DRUG BANK DATABASE")
    print("-" * 80)
    drug_file = kaggle_dir / 'all-india-drug-bank-database' / 'all_medicine databased.csv'
    
    if drug_file.exists():
        df = pd.read_csv(drug_file)
        print(f"✅ File: {drug_file.name}")
        print(f"   Rows: {len(df):,}")
        print(f"   Columns: {', '.join(df.columns)}")
        print()
        print("   Sample data:")
        print(df.head(3).to_string(index=False))
        print()
        print("   Use case: Drug interactions, AYUSH + allopathic cross-reference")
        print()
    
    # ========================================================================
    # Summary
    # ========================================================================
    print("=" * 80)
    print("📊 SUMMARY")
    print("=" * 80)
    print()
    
    total_files = 0
    total_size_mb = 0
    
    for dataset_dir in datasets:
        if dataset_dir.is_dir():
            files = list(dataset_dir.rglob('*'))
            for f in files:
                if f.is_file():
                    total_files += 1
                    total_size_mb += f.stat().st_size / (1024 * 1024)
    
    print(f"Total datasets: {len(datasets)}")
    print(f"Total files: {total_files:,}")
    print(f"Total size: {total_size_mb:.1f} MB")
    print()
    
    print("💡 NEXT STEPS:")
    print()
    print("1. Map Prakriti data to patient profiles")
    print("2. Extract AYUSH disease codes from morbidity dataset")
    print("3. Use drug database for safety checks")
    print("4. Combine with MIMIC-III for clinical validation")
    print()
    print("Run training pipeline:")
    print("  python train_all_models.py")
    print()

if __name__ == "__main__":
    explore_kaggle_datasets()
