# Month 2 Action Plan: Expand Knowledge Graph

## 🎯 Goal
Load 500 diseases and 800 herbs into Neo4j Knowledge Graph with relationships.

---

## Week 1-2: Data Collection

### Source 1: Classical AYUSH Texts (Digital)
**Download these resources:**

1. **Charaka Samhita** (Digital version)
   - URL: https://niimh.nic.in/ebooks/e-Nighantu/
   - Extract: Chikitsa Sthana (Treatment chapters)
   - Diseases: ~200
   - Herbs: ~300

2. **CCRAS Medicinal Plants Database**
   - URL: https://www.ccras.nic.in/
   - Download: Medicinal Plants of India PDFs
   - Herbs: ~500

3. **AYUSH Formulary of India**
   - URL: https://main.ayush.gov.in/
   - Download: PDF compilations
   - Formulations: ~800

### Source 2: Modern Databases

1. **Indian Medicinal Plants Database (IMPPAT)**
   - URL: https://cb.imsc.res.in/imppat/
   - Download: CSV export
   - Herbs: 1000+ with phytochemistry

2. **ICD-10 to AYUSH Mapping**
   - Create manual mapping for common diseases
   - Use `scripts/create_icd_ayush_mapping.py`

### Automated Extraction Script
```powershell
# Run data extraction
python scripts/extract_kg_data.py \
    --charaka data/classical_texts/charaka_samhita.pdf \
    --ccras data/ccras/medicinal_plants.csv \
    --output data/kg_structured/
```

---

## Week 3: Structure & Load Data

### Step 1: Create Structured JSON
```json
{
  "diseases": [
    {
      "id": "ASHMARI",
      "name": "Kidney Stone",
      "sanskrit_name": "Aśmarī",
      "dosha_involvement": ["kapha", "vata"],
      "symptoms": ["flank pain", "dysuria", "hematuria"],
      "severity": "moderate",
      "icd_code": "N20.0",
      "source": "Charaka Samhita, Chikitsa 26"
    }
    // ... 499 more diseases
  ],
  "herbs": [
    {
      "id": "VARUNA",
      "name": "Varuna",
      "sanskrit_name": "Varuṇa",
      "botanical_name": "Crataeva nurvala",
      "rasa": ["tikta", "kashaya"],
      "guna": ["laghu"],
      "virya": "ushna",
      "vipaka": "katu",
      "dosha_effect": {
        "vata": "pacifies",
        "pitta": "neutral",
        "kapha": "pacifies"
      },
      "parts_used": ["bark", "root"],
      "safety_rating": "safe",
      "contraindications": ["pregnancy"]
    }
    // ... 799 more herbs
  ],
  "treatments": [
    {
      "disease_id": "ASHMARI",
      "herb_id": "VARUNA",
      "efficacy_score": 0.85,
      "evidence_level": "clinical_trial",
      "source": "J. Ayurveda 2018; 12(3): 245-251",
      "dosage_range": {
        "min_mg": 500,
        "max_mg": 3000,
        "default_mg": 1500
      }
    }
    // ... relationships
  ]
}
```

### Step 2: Load into Neo4j
```powershell
# Start Neo4j (if not running)
docker-compose up -d neo4j

# Load data
python scripts/load_knowledge_graph.py \
    --input data/kg_structured/ayush_kg_v1.json \
    --neo4j-uri bolt://localhost:7687 \
    --username neo4j \
    --password ayushnetra

# Expected output:
# ✅ Loaded 500 diseases
# ✅ Loaded 800 herbs
# ✅ Created 2,400 treatment relationships
# ✅ Added 1,200 contraindication edges
# ✅ Indexed for fast queries
```

### Step 3: Validate Graph
```powershell
# Run validation queries
python scripts/validate_kg.py

# Checks:
# - No orphan nodes
# - All diseases have ≥1 treatment
# - All herbs have dosha effects
# - No duplicate IDs
# - Correct data types
```

---

## Week 4: Quality Assurance

### Expert Review Process

1. **Recruit 3 AYUSH Experts**
   - 1 Vaidya (Ayurveda practitioner)
   - 1 Pharmacologist
   - 1 Clinical researcher
   - Budget: ₹30,000 (₹10k each for 10 hours review)

2. **Review Tasks**
   - Verify disease descriptions
   - Validate herb properties (Rasa/Guna/Virya)
   - Check treatment efficacy scores
   - Add missing contraindications

3. **Review Tool**
```powershell
# Start review dashboard
python scripts/kg_review_dashboard.py --port 8002

# Open: http://localhost:8002
# Features:
# - Browse diseases/herbs
# - Edit properties
# - Add comments
# - Flag errors
```

4. **Incorporate Feedback**
```powershell
# Export review comments
python scripts/export_review_comments.py --output data/expert_reviews.csv

# Apply corrections
python scripts/apply_corrections.py --input data/expert_reviews.csv
```

---

## Quick Start (Do This NOW)

### Day 1: Download Resources
```powershell
# Create directories
mkdir data/classical_texts
mkdir data/ccras
mkdir data/kg_structured

# Download Charaka Samhita PDF from NIIMH
# Download CCRAS medicinal plants database
# Save to respective folders
```

### Day 2-7: Manual Data Entry (First 100)
```powershell
# Use the template
python scripts/create_disease_template.py --output data/diseases_manual.csv

# Fill in Google Sheets:
# 1. Open diseases_manual.csv in Google Sheets
# 2. Fill 100 rows (10-15 per day)
# 3. Export as CSV

# Import to JSON
python scripts/csv_to_json.py \
    --diseases data/diseases_manual.csv \
    --herbs data/herbs_manual.csv \
    --output data/kg_structured/manual_v1.json
```

### Day 8-14: Automated Extraction
```powershell
# Use GPT-4 API for text extraction
python scripts/gpt4_extract_kg.py \
    --pdf data/classical_texts/charaka_samhita.pdf \
    --pages 100-500 \
    --output data/kg_structured/charaka_extracted.json \
    --api-key YOUR_OPENAI_API_KEY

# Expected: 300-400 diseases + herbs
```

### Day 15-21: Merge & Load
```powershell
# Merge all sources
python scripts/merge_kg_sources.py \
    --manual data/kg_structured/manual_v1.json \
    --charaka data/kg_structured/charaka_extracted.json \
    --ccras data/ccras/medicinal_plants.json \
    --output data/kg_structured/ayush_kg_complete_v1.json

# Load to Neo4j
python scripts/load_knowledge_graph.py \
    --input data/kg_structured/ayush_kg_complete_v1.json
```

### Day 22-28: Review & Validate
```powershell
# Generate review report
python scripts/generate_kg_report.py --output reports/kg_month2_report.html

# Schedule expert review sessions
# Week 4, Day 1-5: Review sessions (2 hours/day)
```

---

## Success Metrics

✅ **Quantitative:**
- [ ] 500+ diseases loaded
- [ ] 800+ herbs loaded
- [ ] 2,000+ treatment relationships
- [ ] 1,000+ contraindication edges
- [ ] 100% of nodes have required properties

✅ **Qualitative:**
- [ ] Expert validation: 90%+ accuracy
- [ ] No critical errors (wrong contraindications)
- [ ] All sources cited
- [ ] Graph queries return results in <100ms

---

## Budget Breakdown

| Item | Cost (₹) |
|------|----------|
| 3 AYUSH Experts (30 hours total) | 30,000 |
| GPT-4 API (text extraction) | 5,000 |
| Database hosting (Neo4j cloud) | 2,000 |
| **Total** | **37,000** |

---

## Tools & Scripts

All scripts are in `scripts/` folder:
- `extract_kg_data.py` - Extract from PDFs
- `load_knowledge_graph.py` - Load to Neo4j
- `validate_kg.py` - Run validation checks
- `kg_review_dashboard.py` - Expert review UI
- `generate_kg_report.py` - Create reports

---

## Next Steps (Month 3)

Once Knowledge Graph is complete:
1. Train BCQ agent on AHMIS retrospective data
2. Integrate KG with RL agent
3. Test treatment recommendations
4. Validate with practitioners

**Milestone:** Complete, validated Knowledge Graph ready for AI training!
