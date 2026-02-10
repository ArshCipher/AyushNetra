"""
Download MIMIC-III Demo Dataset from Google BigQuery
NO CREDENTIALING REQUIRED - Publicly accessible demo with 100 patients

This script downloads key MIMIC-III tables for the competition:
- Patient demographics
- Hospital admissions
- Diagnoses
- Medications/prescriptions
- Laboratory results
"""

import os
from google.cloud import bigquery
from google.oauth2 import service_account
import pandas as pd
from pathlib import Path

# Tables to download
TABLES = {
    'patients': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.patients`
    """,
    
    'admissions': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.admissions`
    """,
    
    'diagnoses_icd': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.diagnoses_icd`
    """,
    
    'd_icd_diagnoses': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.d_icd_diagnoses`
    """,
    
    'prescriptions': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.prescriptions`
        LIMIT 10000
    """,
    
    'labevents': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.labevents`
        LIMIT 50000
    """,
    
    'd_labitems': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.d_labitems`
    """,
    
    'icustays': """
        SELECT *
        FROM `physionet-data.mimiciii_demo.icustays`
    """,
    
    'noteevents': """
        SELECT subject_id, hadm_id, chartdate, category, description, text
        FROM `physionet-data.mimiciii_demo.noteevents`
        WHERE category IN ('Discharge summary', 'Nursing', 'Physician ')
        LIMIT 1000
    """
}

def download_mimic_demo():
    """
    Download MIMIC-III Demo dataset from Google BigQuery.
    
    Two authentication methods:
    1. User authentication (easiest - uses your Google account)
    2. Service account (for automated scripts)
    """
    
    print("=" * 70)
    print("DOWNLOADING MIMIC-III DEMO DATASET FROM GOOGLE BIGQUERY")
    print("=" * 70)
    print()
    
    # Create output directory
    output_dir = Path('data/mimic-iii-demo')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # Try to create client with user authentication
        # This will use your Google Cloud credentials or prompt you to log in
        print("Authenticating with Google Cloud...")
        print("If browser opens, sign in with your Google account.")
        print()
        
        client = bigquery.Client()
        
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
        print()
        print("=" * 70)
        print("SETUP INSTRUCTIONS")
        print("=" * 70)
        print()
        print("Option 1: User Authentication (Easiest)")
        print("1. Install: pip install google-cloud-bigquery pandas db-dtypes")
        print("2. Run: gcloud auth application-default login")
        print("   (This will open browser for Google sign-in)")
        print()
        print("Option 2: Web UI (No code)")
        print("1. Go to: https://console.cloud.google.com/bigquery")
        print("2. Search for: physionet-data.mimiciii_demo")
        print("3. Run queries and export as CSV")
        print()
        print("Option 3: Service Account (Advanced)")
        print("1. Create project: https://console.cloud.google.com/")
        print("2. Create service account")
        print("3. Download JSON key")
        print("4. Set environment variable:")
        print("   $env:GOOGLE_APPLICATION_CREDENTIALS='path/to/key.json'")
        print()
        return False
    
    # Download each table
    total_tables = len(TABLES)
    successful = 0
    
    for i, (table_name, query) in enumerate(TABLES.items(), 1):
        print(f"[{i}/{total_tables}] Downloading: {table_name}")
        print("-" * 70)
        
        try:
            # Run query
            df = client.query(query).to_dataframe()
            
            # Save to CSV
            output_file = output_dir / f"{table_name}.csv"
            df.to_csv(output_file, index=False)
            
            print(f"✅ Downloaded: {len(df):,} rows")
            print(f"   Saved to: {output_file}")
            print()
            
            successful += 1
            
        except Exception as e:
            print(f"❌ Failed: {e}")
            print()
    
    # Summary
    print("=" * 70)
    if successful == total_tables:
        print("✅ DOWNLOAD COMPLETE")
    else:
        print(f"⚠️  PARTIAL DOWNLOAD ({successful}/{total_tables} tables)")
    print("=" * 70)
    print()
    print(f"All data saved to: {output_dir.absolute()}")
    print()
    
    # Dataset info
    if successful > 0:
        print("📊 MIMIC-III Demo Dataset Info:")
        print("   Patients: 100")
        print("   Tables: Clinical notes, diagnoses, medications, labs, ICU stays")
        print("   Use case: Healthcare AI research, treatment recommendations")
        print()
        print("Next steps:")
        print("1. Explore data: python scripts/explore_mimic_demo.py")
        print("2. Map diagnoses to AYUSH: python scripts/map_mimic_to_ayush.py")
        print("3. Train models: python train_all_models.py")
        print()
    
    return successful == total_tables

if __name__ == "__main__":
    # Check if BigQuery libraries are installed
    try:
        from google.cloud import bigquery
    except ImportError:
        print("❌ Required libraries not installed")
        print()
        print("Install with:")
        print("pip install google-cloud-bigquery pandas db-dtypes pyarrow")
        print()
        exit(1)
    
    success = download_mimic_demo()
    
    if not success:
        print("=" * 70)
        print("TROUBLESHOOTING")
        print("=" * 70)
        print()
        print("If authentication fails, try these options:")
        print()
        print("1. EASIEST: Web UI Download")
        print("   - Go to: https://console.cloud.google.com/bigquery")
        print("   - Search: physionet-data.mimiciii_demo")
        print("   - Click 'EXPORT' -> 'Export to CSV'")
        print()
        print("2. Command-line authentication:")
        print("   gcloud auth application-default login")
        print()
        print("3. Use alternative script:")
        print("   python download_mimic_demo_simple.py")
        print()
