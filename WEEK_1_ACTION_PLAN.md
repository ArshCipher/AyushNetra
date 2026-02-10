# Week 1 Action Plan: Data Collection & NER Annotation

## 🎯 Goal
Collect and annotate 1,000 AYUSH clinical sentences for NER training.

---

## Day 1-2: Setup Annotation Tools

### Option A: Doccano (Recommended - Easy Setup)
```powershell
# Install Doccano
pip install doccano

# Create project directory
mkdir data/ner_annotation
cd data/ner_annotation

# Start Doccano server
doccano init
doccano createuser --username admin --password admin123
doccano webserver --port 8001

# Open browser: http://localhost:8001
# Login: admin / admin123
```

**In Doccano UI:**
1. Create New Project → "AYUSH NER"
2. Project Type: "Sequence Labeling"
3. Add Labels:
   - `ROGA` (Disease)
   - `DRAVYA` (Herb/Medicine)
   - `PRAKRITI` (Body constitution)
   - `DOSHA` (Vata/Pitta/Kapha)
   - `KRIYA` (Treatment procedure)
   - `AHARA` (Diet recommendation)
   - `VIHARA` (Lifestyle)
   - `MATRA` (Dosage)
   - `ANUPANA` (Vehicle/adjuvant)

### Option B: Label Studio (More Features)
```powershell
# Install Label Studio
pip install label-studio

# Start server
label-studio start ner_project --port 8001

# Open: http://localhost:8001
```

---

## Day 2-3: Collect Raw Clinical Sentences

### Source 1: AYUSH Research Papers (200 sentences)
```python
# Run this script: scripts/collect_research_sentences.py
python scripts/collect_research_sentences.py
```

Create the collection script:
```python
# I'll create this file next
```

### Source 2: Clinical Case Reports (300 sentences)
**Manual collection from:**
- AYUSH journals (Journal of Ayurveda and Integrative Medicine)
- CCRAS publications
- AYUSH university case studies

**Template for collection:**
```
Patient with Vata-Pitta Prakriti presented with Amavata. 
Prescribed Maharasnadi Kwatha 40ml twice daily with honey as Anupana.
Advised Pathya-Ahara including Kulatha soup.
```

### Source 3: Classical Texts (300 sentences)
**Extract from:**
- Charaka Samhita (Chikitsa Sthana)
- Sushruta Samhita
- Ashtanga Hridaya

**Use the extraction script:**
```powershell
python scripts/extract_classical_texts.py
```

### Source 4: Generate Synthetic (200 sentences)
```powershell
# Use GPT-4 to generate realistic AYUSH sentences
python scripts/generate_synthetic_sentences.py --count 200
```

---

## Day 3-5: Annotate Sentences

### Annotation Guidelines

**Example 1:**
```
Text: "Patient with Vata-Pitta Prakriti diagnosed with Ashmari, prescribed Varunadi Kwatha 40ml twice daily"

Annotations:
- Vata-Pitta → PRAKRITI
- Ashmari → ROGA
- Varunadi Kwatha → DRAVYA
- 40ml → MATRA
- twice daily → MATRA
```

**Example 2:**
```
Text: "Amavata patient advised Abhyanga with Mahanarayana Taila and Ruksha-Ahara"

Annotations:
- Amavata → ROGA
- Abhyanga → KRIYA
- Mahanarayana Taila → DRAVYA
- Ruksha-Ahara → AHARA
```

### Daily Annotation Target
- **Day 3:** 200 sentences (4 hours)
- **Day 4:** 300 sentences (6 hours)
- **Day 5:** 500 sentences (6 hours)

**Tips for Speed:**
1. Use keyboard shortcuts (Doccano: `1-9` for labels)
2. Annotate in batches by type (all diseases first, then herbs)
3. Take breaks every hour
4. Get 2-3 people to help (divide and conquer)

---

## Day 6-7: Quality Check & Export

### Quality Assurance
```python
# Run quality check script
python scripts/check_annotation_quality.py --input data/ner_annotation/annotations.jsonl

# This checks:
# - Inter-annotator agreement (if multiple annotators)
# - Label consistency
# - Missing annotations
# - Overlapping spans
```

### Export Annotations
**From Doccano:**
1. Go to Dataset → Export
2. Format: JSONL
3. Save to: `data/ner_annotation/ayush_ner_v1.jsonl`

**Convert to SpaCy format:**
```powershell
python scripts/convert_to_spacy.py \
    --input data/ner_annotation/ayush_ner_v1.jsonl \
    --output data/ner_training/train.spacy
```

---

## Quick Start (Do This NOW)

### Step 1: Install Doccano (5 minutes)
```powershell
pip install doccano
doccano init
doccano createuser --username admin --password admin123
```

### Step 2: Start Server (1 minute)
```powershell
# In one terminal
doccano webserver --port 8001

# Open browser: http://localhost:8001
```

### Step 3: Create Project (2 minutes)
1. Login with admin/admin123
2. Click "Create" → "Sequence Labeling"
3. Project name: "AYUSH NER"
4. Add 9 labels (ROGA, DRAVYA, PRAKRITI, DOSHA, KRIYA, AHARA, VIHARA, MATRA, ANUPANA)

### Step 4: Import Sample Sentences (5 minutes)
```powershell
# Generate 100 sample sentences
python scripts/generate_sample_sentences.py --output data/sample_100.txt

# Import in Doccano:
# Dataset → Import → Upload sample_100.txt
```

### Step 5: Start Annotating! (Rest of week)
- Open first sentence
- Select text span
- Choose label
- Click "Approve" or press Enter
- Repeat!

---

## Success Metrics for Week 1

✅ **Must Have:**
- [ ] 1,000 sentences collected
- [ ] All 1,000 sentences annotated
- [ ] Exported to JSONL format
- [ ] Converted to SpaCy format

✅ **Quality Targets:**
- [ ] Each sentence has 2-5 entities on average
- [ ] All 9 entity types represented
- [ ] No overlapping annotations
- [ ] Consistent label usage

---

## Troubleshooting

**Problem: Can't find clinical sentences**
- Solution: Use `scripts/generate_synthetic_sentences.py` to generate realistic examples

**Problem: Annotation is slow**
- Solution: Get help! Recruit 2-3 medical students or AYUSH practitioners
- Pay: ₹500-1000 per 100 sentences annotated

**Problem: Doccano won't start**
- Solution: Check if port 8001 is available, try `--port 8002`

**Problem: Don't know what to annotate**
- Solution: Use the guidelines in `ANNOTATION_GUIDELINES.md` (I'll create this)

---

## Next Steps (Week 2)

Once you have 1,000 annotated sentences:
1. Run `python train_ner.py` to train the model
2. Evaluate on test set (target F1 > 0.85)
3. If F1 < 0.85, collect 500 more sentences and retrain

**Expected Timeline:**
- Days 1-2: Setup tools ✅
- Days 3-5: Annotate 1,000 sentences ✅
- Days 6-7: Quality check + export ✅
- **Ready for Week 2 training!**
