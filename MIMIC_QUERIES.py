"""
Simple MIMIC-III Demo Access via Web Browser
NO authentication needed - just copy SQL queries and run in BigQuery web UI

This file contains SQL queries you can run directly at:
https://console.cloud.google.com/bigquery?p=physionet-data&d=mimiciii_demo

INSTRUCTIONS:
1. Open: https://console.cloud.google.com/bigquery
2. Sign in with Google account (free)
3. Copy a query below
4. Click "COMPOSE NEW QUERY"
5. Paste query
6. Click "RUN"
7. Click "EXPORT" -> "Export to CSV" -> Save to data/mimic-iii-demo/
"""

# ============================================================================
# QUERY 1: Patient Demographics (100 patients)
# ============================================================================
PATIENTS_QUERY = """
SELECT *
FROM `physionet-data.mimiciii_demo.patients`
"""
# Save as: data/mimic-iii-demo/patients.csv
# Expected rows: ~100

# ============================================================================
# QUERY 2: Hospital Admissions
# ============================================================================
ADMISSIONS_QUERY = """
SELECT 
    subject_id,
    hadm_id,
    admittime,
    dischtime,
    deathtime,
    admission_type,
    admission_location,
    discharge_location,
    insurance,
    language,
    religion,
    marital_status,
    ethnicity,
    diagnosis
FROM `physionet-data.mimiciii_demo.admissions`
ORDER BY admittime
"""
# Save as: data/mimic-iii-demo/admissions.csv
# Expected rows: ~120

# ============================================================================
# QUERY 3: Diagnoses (ICD-9 codes)
# ============================================================================
DIAGNOSES_QUERY = """
SELECT 
    d.subject_id,
    d.hadm_id,
    d.icd9_code,
    icd.short_title,
    icd.long_title
FROM `physionet-data.mimiciii_demo.diagnoses_icd` d
JOIN `physionet-data.mimiciii_demo.d_icd_diagnoses` icd
    ON d.icd9_code = icd.icd9_code
ORDER BY d.subject_id, d.seq_num
"""
# Save as: data/mimic-iii-demo/diagnoses.csv
# Expected rows: ~500-1000

# ============================================================================
# QUERY 4: Medications/Prescriptions
# ============================================================================
PRESCRIPTIONS_QUERY = """
SELECT 
    subject_id,
    hadm_id,
    startdate,
    enddate,
    drug_type,
    drug,
    drug_name_poe,
    drug_name_generic,
    formulary_drug_cd,
    route,
    dose_val_rx,
    dose_unit_rx
FROM `physionet-data.mimiciii_demo.prescriptions`
WHERE drug IS NOT NULL
ORDER BY subject_id, startdate
LIMIT 10000
"""
# Save as: data/mimic-iii-demo/prescriptions.csv
# Expected rows: ~10,000

# ============================================================================
# QUERY 5: Laboratory Results
# ============================================================================
LABEVENTS_QUERY = """
SELECT 
    l.subject_id,
    l.hadm_id,
    l.charttime,
    l.itemid,
    i.label as test_name,
    i.fluid,
    i.category,
    l.value,
    l.valuenum,
    l.valueuom as unit
FROM `physionet-data.mimiciii_demo.labevents` l
JOIN `physionet-data.mimiciii_demo.d_labitems` i
    ON l.itemid = i.itemid
WHERE l.valuenum IS NOT NULL
ORDER BY l.subject_id, l.charttime
LIMIT 50000
"""
# Save as: data/mimic-iii-demo/labevents.csv
# Expected rows: ~50,000

# ============================================================================
# QUERY 6: ICU Stays
# ============================================================================
ICUSTAYS_QUERY = """
SELECT 
    subject_id,
    hadm_id,
    icustay_id,
    first_careunit,
    last_careunit,
    first_wardid,
    last_wardid,
    intime,
    outtime,
    los as length_of_stay_days
FROM `physionet-data.mimiciii_demo.icustays`
ORDER BY subject_id, intime
"""
# Save as: data/mimic-iii-demo/icustays.csv
# Expected rows: ~100-150

# ============================================================================
# QUERY 7: Clinical Notes (Discharge Summaries)
# ============================================================================
NOTES_DISCHARGE_QUERY = """
SELECT 
    subject_id,
    hadm_id,
    chartdate,
    category,
    description,
    text
FROM `physionet-data.mimiciii_demo.noteevents`
WHERE category = 'Discharge summary'
ORDER BY subject_id, chartdate
"""
# Save as: data/mimic-iii-demo/discharge_notes.csv
# Expected rows: ~100

# ============================================================================
# QUERY 8: Clinical Notes (Physician Notes)
# ============================================================================
NOTES_PHYSICIAN_QUERY = """
SELECT 
    subject_id,
    hadm_id,
    chartdate,
    category,
    description,
    text
FROM `physionet-data.mimiciii_demo.noteevents`
WHERE category = 'Physician '
LIMIT 500
"""
# Save as: data/mimic-iii-demo/physician_notes.csv
# Expected rows: ~500

# ============================================================================
# QUERY 9: Procedures (ICD-9)
# ============================================================================
PROCEDURES_QUERY = """
SELECT 
    p.subject_id,
    p.hadm_id,
    p.icd9_code,
    icd.short_title,
    icd.long_title
FROM `physionet-data.mimiciii_demo.procedures_icd` p
JOIN `physionet-data.mimiciii_demo.d_icd_procedures` icd
    ON p.icd9_code = icd.icd9_code
ORDER BY p.subject_id
"""
# Save as: data/mimic-iii-demo/procedures.csv
# Expected rows: ~300-500

# ============================================================================
# QUERY 10: Patient Summary (For Quick Overview)
# ============================================================================
SUMMARY_QUERY = """
SELECT 
    p.subject_id,
    p.gender,
    p.dob,
    p.dod,
    EXTRACT(YEAR FROM a.admittime) - EXTRACT(YEAR FROM p.dob) as age_at_admission,
    a.admission_type,
    a.diagnosis,
    i.first_careunit,
    i.los as icu_los_days,
    COUNT(DISTINCT d.icd9_code) as num_diagnoses,
    COUNT(DISTINCT pr.icd9_code) as num_procedures
FROM `physionet-data.mimiciii_demo.patients` p
LEFT JOIN `physionet-data.mimiciii_demo.admissions` a
    ON p.subject_id = a.subject_id
LEFT JOIN `physionet-data.mimiciii_demo.icustays` i
    ON a.hadm_id = i.hadm_id
LEFT JOIN `physionet-data.mimiciii_demo.diagnoses_icd` d
    ON a.hadm_id = d.hadm_id
LEFT JOIN `physionet-data.mimiciii_demo.procedures_icd` pr
    ON a.hadm_id = pr.hadm_id
GROUP BY 
    p.subject_id, p.gender, p.dob, p.dod, 
    a.admittime, a.admission_type, a.diagnosis,
    i.first_careunit, i.los
ORDER BY p.subject_id
"""
# Save as: data/mimic-iii-demo/patient_summary.csv
# Expected rows: ~100-150

# ============================================================================
# STEP-BY-STEP INSTRUCTIONS
# ============================================================================

"""
HOW TO USE:

1. Open BigQuery Console:
   https://console.cloud.google.com/bigquery

2. Sign in with Google account (free, no credit card needed)

3. For each query above:
   a. Click "COMPOSE NEW QUERY" button (top left)
   b. Copy the SQL query
   c. Paste into query editor
   d. Click "RUN" button
   e. Wait for results (usually 5-30 seconds)
   f. Click "EXPORT" dropdown
   g. Select "Export to CSV (local file)"
   h. Save to: C:\Users\arshd\OneDrive\Documents\AyushNetra\data\mimic-iii-demo\
   i. Use the filename specified in comments

4. Expected total download time: 10-20 minutes

5. Expected total data size: ~50-100 MB

6. You'll have real MIMIC-III data for:
   - 100 ICU patients
   - ~500-1000 diagnoses
   - ~10,000 medication orders
   - ~50,000 lab results
   - ~100 discharge summaries

7. Use this data with your AYUSH system to demonstrate:
   - Clinical data integration
   - Diagnosis mapping to AYUSH conditions
   - Treatment recommendation validation
   - FHIR conversion

ALTERNATIVE METHOD (If you want to automate):
Run: python download_mimic_demo.py
(Requires Google Cloud authentication setup)

WHY THIS WORKS:
- MIMIC-III demo is PUBLIC (no credentialing needed)
- Contains REAL patient data (de-identified)
- Industry standard dataset (used in research)
- Perfect for competition demonstration
"""

# ============================================================================
# SAVE THIS FILE
# ============================================================================
# Save as: MIMIC_QUERIES.py
# Or just read queries from here and copy-paste into BigQuery web UI
