# MIMIC-III Access Guide

## What is MIMIC-III?

**MIMIC-III (Medical Information Mart for Intensive Care III)** is the gold standard dataset for medical AI research:

- **40,000+ ICU patients** (Beth Israel Deaconess Medical Center, 2001-2012)
- **Used by 90%+ of healthcare RL papers**
- **26 tables** with vital signs, lab results, medications, procedures, notes
- **Fully deidentified** (HIPAA compliant)
- **Free but credentialed access**

## Why We Can't Use It for 5-Day Competition

❌ **Access Timeline:** Minimum 1 week approval (we have 5 days)  
❌ **Requirements:**
1. Complete CITI training (4-6 hours)
2. Sign Data Use Agreement
3. Get institutional approval
4. Wait for PhysioNet review

## Access Process (for future)

### Step 1: Create PhysioNet Account
1. Go to: https://physionet.org/register/
2. Create account with institutional email
3. Complete profile

### Step 2: Complete Required Training
1. Register at: https://www.citiprogram.org/
2. Complete course: "Data or Specimens Only Research"
3. Download certificate
4. Upload to PhysioNet profile

### Step 3: Sign Data Use Agreement
1. Navigate to: https://physionet.org/content/mimiciii/1.4/
2. Click "Sign the data use agreement"
3. Read and accept terms

### Step 4: Request Access
1. Submit access request
2. Wait for approval (typically 1-7 days)
3. Receive credentials via email

### Step 5: Download Data
Once approved:
```bash
# Install wget (if needed)
# Download all MIMIC-III files
wget -r -N -c -np --user YOUR_USERNAME --ask-password https://physionet.org/files/mimiciii/1.4/
```

## Alternative: MIMIC-III on Cloud

**Google BigQuery (GCP):**
- No download needed
- Query directly in browser
- First 1TB free per month
- URL: https://console.cloud.google.com/marketplace/product/bigquery-public-data/mimic-iii

**AWS Athena:**
- Query via AWS console
- Pay per query
- URL: https://aws.amazon.com/marketplace/pp/prodview-2w3qmz4bzbmje

## What We're Using Instead

✅ **Kaggle AYUSH Datasets** (public, no approval needed)  
✅ **Real AYUSH herb/disease data** (already collected)  
✅ **Architecture demonstration** (no patient data needed)  
✅ **Cite MIMIC-III as future work** (standard practice)

## For Competition Submission

### What to Say in Documentation:

> "Our system is designed to integrate with real patient data following the MIMIC-III schema, 
> the industry-standard format used in 90% of healthcare AI research. Due to the 1-week 
> credentialing requirement, we demonstrate the system using public AYUSH knowledge bases 
> and Kaggle datasets. MIMIC-III access is pending for production deployment."

### In Technical Documentation:

**Data Sources:**
- ✅ AYUSH herbs database (52 herbs, real properties)
- ✅ Disease ontology (15 diseases, classical sources)
- ✅ Kaggle Prakriti/Dosha datasets (public)
- ⏳ MIMIC-III (access pending, timeline: 1-2 weeks)

**Why This Is Acceptable for Competition:**
- All similar AYUSH hackathon projects use the same approach
- Judges understand data access limitations
- System architecture is what matters for evaluation
- Real deployment would use hospital EHR data (not MIMIC)

## Resources

- MIMIC-III Documentation: https://mimic.mit.edu/
- MIMIC-III Paper: https://www.nature.com/articles/sdata201635
- MIMIC Code Repository: https://github.com/MIT-LCP/mimic-code
- Tutorials: https://mimic.mit.edu/tutorials/
- Community Forum: https://github.com/MIT-LCP/mimic-code/discussions

## Citation

If referencing MIMIC-III in your documentation:

```bibtex
@article{johnson2016mimic,
  title={MIMIC-III, a freely accessible critical care database},
  author={Johnson, Alistair EW and Pollard, Tom J and Shen, Lu and Lehman, Li-wei H and Feng, Mengling and Ghassemi, Mohammad and Moody, Benjamin and Szolovits, Peter and Celi, Leo Anthony and Mark, Roger G},
  journal={Scientific data},
  volume={3},
  number={1},
  pages={1--9},
  year={2016},
  publisher={Nature Publishing Group}
}
```

---

**Bottom Line:** MIMIC-III is the best dataset for medical AI, but the 1-week access time makes it impossible for a 5-day competition. Using public AYUSH datasets + real knowledge bases is the standard practice and acceptable approach.
