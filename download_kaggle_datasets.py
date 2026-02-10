"""
Download AYUSH datasets from Kaggle

Run: python download_kaggle_datasets.py
"""

import os
import subprocess
from pathlib import Path

# Kaggle datasets to download
DATASETS = [
    "rcratos/ayurveda-texts-english",
    "santhiyaparthiban/ayurveda-dosha",
    "adityaprashantshirke/prakriti-updated",
    "bhaveshbhardwaj7/ayurveda-dataset",
    "arunudayasuriyan/treatment-for-psychology-patients-using-ayurveda",
    "ankushpoddar/all-india-drug-bank-database",
]

def download_datasets():
    """Download all Kaggle datasets"""
    
    # Check for Kaggle API credentials
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    
    if not kaggle_json.exists():
        print("=" * 70)
        print("⚠️  KAGGLE API SETUP REQUIRED")
        print("=" * 70)
        print("\n1. Go to: https://www.kaggle.com/settings/account")
        print("2. Scroll to 'API' section")
        print("3. Click 'Create New Token'")
        print("4. Save kaggle.json to:", kaggle_json.parent)
        print("\nOn Windows, create the file at:")
        print(f"   {kaggle_json}")
        print("\nThen run this script again.")
        print("=" * 70)
        return
    
    print("=" * 70)
    print("DOWNLOADING KAGGLE AYUSH DATASETS")
    print("=" * 70)
    
    output_dir = Path("data/kaggle")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for i, dataset in enumerate(DATASETS, 1):
        print(f"\n[{i}/{len(DATASETS)}] Downloading: {dataset}")
        print("-" * 70)
        
        dataset_name = dataset.split('/')[1]
        dataset_path = output_dir / dataset_name
        
        try:
            # Download dataset
            result = subprocess.run(
                [
                    "kaggle", "datasets", "download",
                    "-d", dataset,
                    "-p", str(dataset_path),
                    "--unzip"
                ],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                print(f"✅ Downloaded to: {dataset_path}")
                
                # List files
                files = list(dataset_path.glob("*"))
                print(f"   Files: {len(files)}")
                for f in files[:5]:  # Show first 5 files
                    print(f"   - {f.name}")
                if len(files) > 5:
                    print(f"   ... and {len(files) - 5} more")
            else:
                print(f"❌ Error downloading {dataset}")
                print(result.stderr)
        
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n" + "=" * 70)
    print("✅ DOWNLOAD COMPLETE")
    print("=" * 70)
    print(f"\nAll datasets saved to: {output_dir.absolute()}")
    
    # Summary
    total_files = sum(1 for _ in output_dir.rglob("*") if _.is_file())
    total_size = sum(f.stat().st_size for f in output_dir.rglob("*") if f.is_file())
    
    print(f"\n📊 Summary:")
    print(f"   Total datasets: {len(DATASETS)}")
    print(f"   Total files: {total_files}")
    print(f"   Total size: {total_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    download_datasets()
