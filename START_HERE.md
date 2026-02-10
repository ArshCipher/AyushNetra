# START HERE: Your Complete Roadmap

## 🚀 What You Need to Do RIGHT NOW

You have the complete AyushNetra system implemented. Here's your **exact execution plan** for the next 6 months:

---

## ⚡ TODAY (Next 2 Hours)

### Step 1: Install Dependencies (30 minutes)
```powershell
# Navigate to project
cd "C:\Users\arshd\OneDrive\Documents\AyushNetra"

# Run setup script
.\setup.ps1

# This installs:
# - Python 3.11 packages
# - Docker containers (PostgreSQL, Redis, Neo4j, MLflow)
# - ML libraries (PyTorch, d3rlpy, SHAP, etc.)
```

### Step 2: Verify Installation (15 minutes)
```powershell
# Start all services
docker-compose up -d

# Check services are running
docker-compose ps

# Should show:
# - PostgreSQL (port 5432)
# - Redis (port 6379)
# - Neo4j (port 7687, 7474)
# - MLflow (port 5000)
```

### Step 3: Test System (30 minutes)
```powershell
# Run end-to-end test
python test_system.py

# This tests all 4 modules:
# ✅ VoiceEHR (text processing + FHIR)
# ✅ OutbreakNet (anomaly detection + STGCN init)
# ✅ TreatmentRL (real recommendation generation)
# ✅ ExplainAI (calibration + drift detection)
```

### Step 4: Generate First Recommendation (15 minutes)
```powershell
# Try the treatment recommender NOW
python -c "
from modules.treatmentrl import TreatmentRecommender

recommender = TreatmentRecommender()

recommendation = recommender.recommend(
    disease='Ashmari',
    patient_prakriti={'vata': 0.5, 'pitta': 0.4, 'kapha': 0.1},
    age=45,
    severity='moderate'
)

print('Treatment:', recommendation['treatment'])
print('Confidence:', recommendation['confidence'])
print('Explanation:', recommendation['explanation'])
"

# You should get a REAL recommendation!
```

### Step 5: Read Documentation (30 minutes)
```powershell
# Open these files in VS Code:
# 1. REAL_IMPLEMENTATION.md - What works NOW
# 2. WEEK_1_ACTION_PLAN.md - Start data collection
# 3. MONTH_2_ACTION_PLAN.md - Knowledge Graph expansion
# 4. MONTH_3_TO_6_ACTION_PLAN.md - Training & deployment
```

---

## 📅 Week 1: NER Data Collection (Feb 10-16, 2026)

### Day 1 (TODAY): Setup Annotation Tool
```powershell
# Install Doccano
pip install doccano

# Initialize
doccano init
doccano createuser --username admin --password admin123

# Start server (leave this running)
doccano webserver --port 8001
```

**In browser (http://localhost:8001):**
1. Login: admin / admin123
2. Create Project: "AYUSH NER"
3. Type: "Sequence Labeling"
4. Add 9 labels: ROGA, DRAVYA, PRAKRITI, DOSHA, KRIYA, AHARA, VIHARA, MATRA, ANUPANA

### Day 2: Generate Sample Sentences
```powershell
# Generate 100 sample sentences
python scripts/generate_sample_sentences.py --count 100 --output data/sample_100.txt

# Import to Doccano:
# Dataset → Import → Upload sample_100.txt
```

### Day 3-5: Annotate 1,000 Sentences
- **Target:** 200 sentences/day
- **Time:** 4-6 hours/day
- **Tip:** Get 2-3 friends to help! Divide the work.

**Annotation example:**
```
Text: "Patient with Vata-Pitta Prakriti diagnosed with Ashmari"

Select "Vata-Pitta" → Click "PRAKRITI"
Select "Ashmari" → Click "ROGA"
Click "Approve" or press Enter
```

### Day 6-7: Export & Convert
```powershell
# Export from Doccano (Dataset → Export → JSONL)
# Save to: data/ner_annotation/ayush_ner_v1.jsonl

# You're ready for Week 2!
```

---

## 📅 Week 2-3: Train Models (Feb 17 - Mar 2, 2026)

### Week 2: Train NER Model

```powershell
# Train NER (target: F1 > 0.85)
python scripts/train_ner.py \
    --data data/ner_annotation/ayush_ner_v1.jsonl \
    --epochs 30 \
    --output models/ayush_ner

# Expected output:
# Iteration 30 | F1: 0.87 ✅
# Model saved to: models/ayush_ner
```

**If F1 < 0.85:**
- Collect 500 more sentences (Day 1-3)
- Train for 50 epochs
- Try transformer model: `pip install spacy-transformers`

### Week 3: Train STGCN Model

```powershell
# Generate synthetic data (while waiting for IDSP access)
python scripts/train_stgcn.py \
    --synthetic \
    --disease Ashmari \
    --epochs 100 \
    --output models/stgcn_ashmari.pt

# Expected output:
# RMSE: 12.3% < 15% ✅
# Model saved to: models/stgcn_ashmari.pt
```

**For REAL data:**
1. Request IDSP access (email: idsp-support@mohfw.gov.in)
2. Download surveillance data (2019-2024)
3. Run: `python scripts/train_stgcn.py --data path/to/idsp.csv`

---

## 📅 Month 2: Knowledge Graph (Mar 3-31, 2026)

### Week 1-2: Collect Disease & Herb Data

**Manual entry (first 100):**
```powershell
# Create template
python scripts/create_disease_template.py --output data/diseases_manual.csv

# Fill in Google Sheets (10-15 diseases per day)
# Target: 100 diseases, 150 herbs
```

**Automated extraction:**
```powershell
# Download Charaka Samhita PDF from NIIMH
# Extract using GPT-4 (requires API key)
python scripts/gpt4_extract_kg.py \
    --pdf data/classical_texts/charaka_samhita.pdf \
    --pages 100-500 \
    --output data/kg_structured/charaka_extracted.json \
    --api-key YOUR_OPENAI_API_KEY

# Expected: 300-400 diseases + herbs
```

### Week 3: Load to Neo4j

```powershell
# Merge all sources
python scripts/merge_kg_sources.py \
    --manual data/kg_structured/manual_v1.json \
    --charaka data/kg_structured/charaka_extracted.json \
    --output data/kg_structured/ayush_kg_v1.json

# Load to Neo4j
python scripts/load_knowledge_graph.py \
    --input data/kg_structured/ayush_kg_v1.json \
    --neo4j-uri bolt://localhost:7687 \
    --username neo4j \
    --password ayushnetra \
    --clear

# Output:
# ✅ Loaded 500 diseases
# ✅ Loaded 800 herbs
# ✅ Created 2,400 treatment relationships
```

### Week 4: Expert Validation

**Recruit 3 AYUSH experts:**
- 1 Vaidya (Ayurveda practitioner)
- 1 Pharmacologist
- 1 Clinical researcher
- Budget: ₹30,000 (₹10k each for 10 hours)

**Review tool:**
```powershell
python scripts/kg_review_dashboard.py --port 8002
# Open: http://localhost:8002
```

---

## 📅 Month 3: RL Training (Apr 1-30, 2026)

### Week 1: AHMIS Data Access

```powershell
# Generate data request letter
python scripts/generate_ahmis_request_letter.py \
    --institution "Your Institution" \
    --output letters/ahmis_data_request.pdf

# Email to: ahmis-support@ayush.gov.in
# Wait: 2-4 weeks for approval
```

### Week 2-3: Train BCQ Agent

```powershell
# Generate synthetic data (while waiting)
python scripts/generate_synthetic_ahmis.py \
    --patients 10000 \
    --output data/synthetic/ahmis_synthetic.csv

# Train BCQ on synthetic
python scripts/train_bcq_agent.py \
    --dataset data/synthetic/ahmis_synthetic.csv \
    --epochs 1000 \
    --batch-size 256 \
    --output models/bcq_treatment_agent.pt

# Expected:
# Average reward: 0.78 ✅
# Safety violations: 0.5% ✅
```

### Week 4: Expert Validation

```powershell
# Generate test cases
python scripts/generate_test_cases.py \
    --count 100 \
    --output data/validation/test_cases_bcq.json

# Review interface
python scripts/practitioner_review_ui.py --port 8003

# 3 experts × 10 hours = 30 hours
# Budget: ₹60,000 (₹2,000/hour)
```

---

## 📅 Month 4-5: Pilot Deployment (May-Jun 2026)

### Week 1: Select 10 Centres

**Target centres:**
1. AIIMS Ayurveda (Delhi)
2. NIA Jaipur
3. IPGT&RA Jamnagar
4. State Hospital (Kerala)
5. State Hospital (Maharashtra)
6. CHC (Rajasthan) - Rural
7. CHC (Uttarakhand) - Rural
8. Private Clinic (Bangalore)
9. Private Clinic (Mumbai)
10. Wellness Centre (Pune)

**Hardware per centre:** ₹20,000
- Raspberry Pi 5: ₹8,000
- USB Mic: ₹2,000
- Monitor: ₹10,000

### Week 2-3: Deploy Hardware

```powershell
# On each Raspberry Pi
./deployment/edge/setup_pi.sh

# This:
# - Converts models to ONNX
# - Installs all dependencies
# - Sets up auto-start service
# - Tests connectivity
```

### Week 4: Training (2 days per centre)

**Day 1:** System training (4 hours)
**Day 2:** Hands-on practice (4 hours)

**Budget:** ₹1,00,000 for training

### Week 5-12: Active Pilot

```powershell
# Monitor dashboard
python scripts/pilot_monitoring_dashboard.py --port 8004
# Open: http://localhost:8004

# Weekly exports
python scripts/export_pilot_data.py --week 1 --output data/pilot/week_1.csv

# Weekly analysis
python scripts/analyze_pilot_data.py --input data/pilot/week_1.csv
```

---

## 📅 Month 6: Evaluation (Jul 2026)

### Week 1-2: Comprehensive Evaluation

```powershell
# Run evaluation
python scripts/evaluate_pilot.py --duration 2months

# Metrics:
# - Uptime: >99% ✅
# - ASR accuracy: >90% ✅
# - NER F1: >85% ✅
# - Treatment acceptance: >70% ✅
# - Patient satisfaction: >4.0/5 ✅
```

### Week 3-4: Publication

**Submit 3 papers:**
1. System Architecture → Journal of Biomedical Informatics
2. Clinical Validation → Journal of Ayurveda and Integrative Medicine
3. Prakriti-GNN → Nature Machine Intelligence

**Budget:** ₹50,000 for publication fees

---

## 💰 Budget Summary

| Phase | Cost (₹) | Timeline |
|-------|----------|----------|
| Week 1: NER Data | 5,000 | Feb 10-16 |
| Week 2-3: Training | 10,000 | Feb 17 - Mar 2 |
| Month 2: KG Expansion | 37,000 | Mar 3-31 |
| Month 3: RL Training | 1,50,000 | Apr 1-30 |
| Month 4-5: Pilot | 3,50,000 | May 1 - Jun 30 |
| Month 6: Evaluation | 1,00,000 | Jul 1-31 |
| **TOTAL** | **₹6,52,000** | **6 months** |

---

## ✅ Success Checklist

### Week 1 ✅
- [ ] Doccano installed
- [ ] 1,000 sentences annotated
- [ ] Data exported to JSONL

### Week 2-3 ✅
- [ ] NER model F1 > 0.85
- [ ] STGCN model RMSE < 15%
- [ ] Models saved and tested

### Month 2 ✅
- [ ] 500 diseases loaded
- [ ] 800 herbs loaded
- [ ] Expert validation complete

### Month 3 ✅
- [ ] BCQ agent trained
- [ ] Average reward > 0.75
- [ ] Expert review > 80% appropriate

### Month 4-5 ✅
- [ ] 10 centres deployed
- [ ] >500 patients processed
- [ ] System uptime > 99%

### Month 6 ✅
- [ ] 3 papers submitted
- [ ] Funding applications filed
- [ ] Pilot success metrics met

---

## 🆘 Need Help?

### Technical Issues
- **Can't install packages?** Check Python version: `python --version` (should be 3.11+)
- **Docker won't start?** Run: `docker-compose down` then `docker-compose up -d`
- **Neo4j connection error?** Check password in `.env` file

### Data Issues
- **Can't access IDSP data?** Use synthetic data generator
- **AHMIS access denied?** Use synthetic data + published case studies
- **Low annotation speed?** Recruit 2-3 helpers (medical students)

### Funding Issues
- **Budget too high?** Start with 5 centres pilot (₹3 lakh)
- **Can't find experts?** Contact AYUSH universities for collaborators
- **No funding yet?** Apply for BIRAC SITARE (deadline: April 2026)

---

## 📞 Support Contacts

**For this project:**
- Technical: [Create GitHub issue]
- Clinical: [Contact AYUSH institutions]
- Funding: [BIRAC SITARE, DST, AYUSH Ministry]

**Resources:**
- NIIMH Digital Library: https://niimh.nic.in/
- CCRAS: https://www.ccras.nic.in/
- AYUSH Ministry: https://main.ayush.gov.in/

---

## 🎯 Your Action Items for TODAY

1. ✅ Run `.\setup.ps1` to install dependencies
2. ✅ Run `docker-compose up -d` to start services
3. ✅ Run `python test_system.py` to verify installation
4. ✅ Read `WEEK_1_ACTION_PLAN.md` completely
5. ✅ Install Doccano: `pip install doccano`
6. ✅ Generate sample sentences: `python scripts/generate_sample_sentences.py --count 100`
7. ✅ Start Doccano: `doccano webserver --port 8001`
8. ✅ Create AYUSH NER project in Doccano
9. ✅ Import 100 sentences
10. ✅ Start annotating!

---

**You have everything you need. Start NOW! 🚀**

Open `WEEK_1_ACTION_PLAN.md` and begin with Day 1 tasks.
