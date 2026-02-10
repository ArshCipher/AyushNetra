# Month 3-6 Action Plan: RL Training & Pilot Deployment

## 🎯 Month 3: Train RL Agents on Real AHMIS Data

### Week 1-2: Data Preparation

#### Step 1: Access AHMIS Database
```powershell
# Contact AYUSH Ministry for AHMIS API access
# Required: Letter from institution, ethics approval

# Once approved, set credentials
$env:AHMIS_API_KEY = "your_api_key_here"
$env:AHMIS_SECRET = "your_secret_here"
```

#### Step 2: Extract Retrospective Data
```powershell
# Extract last 5 years of treatment outcomes
python scripts/extract_ahmis_data.py \
    --start-date 2019-01-01 \
    --end-date 2024-12-31 \
    --output data/ahmis/retrospective_treatments.csv \
    --min-followup-days 30

# Expected: 50,000-100,000 treatment episodes
```

**Data Format Required:**
```csv
patient_id,age,gender,prakriti,disease,herbs_prescribed,dosages,duration_days,outcome_symptom_improvement,outcome_adherence,outcome_satisfaction,adverse_events
PT001,45,M,Vata-Pitta,Ashmari,"Varuna,Punarnava","1500mg,1000mg",60,0.75,0.90,4.2,None
```

#### Step 3: Create RL Dataset
```powershell
# Convert to RL format (state, action, reward, next_state)
python scripts/create_rl_dataset.py \
    --input data/ahmis/retrospective_treatments.csv \
    --output data/rl/ahmis_rl_dataset.pkl \
    --reward-function multi_objective

# Creates MDPDataset for d3rlpy
```

---

### Week 3-4: Train BCQ Agent (Offline RL)

#### Training Script
```powershell
# Train BCQ on historical data
python scripts/train_bcq_agent.py \
    --dataset data/rl/ahmis_rl_dataset.pkl \
    --epochs 1000 \
    --batch-size 256 \
    --gpu 0 \
    --output models/bcq_treatment_agent.pt

# Training metrics logged to MLflow
# Open: http://localhost:5000
```

#### Evaluation
```powershell
# Evaluate on held-out test set
python scripts/evaluate_rl_agent.py \
    --agent bcq \
    --model models/bcq_treatment_agent.pt \
    --test-data data/rl/test_set.pkl

# Target metrics:
# - Average reward > 0.75
# - Safety constraint violations < 1%
# - Recommendation diversity > 0.6
```

#### Validation with Practitioners
```powershell
# Generate 100 test cases for expert review
python scripts/generate_test_cases.py \
    --count 100 \
    --output data/validation/test_cases_bcq.json

# Create review interface
python scripts/practitioner_review_ui.py --port 8003

# Experts rate:
# 1. Clinical appropriateness (1-5)
# 2. Safety (Yes/No)
# 3. Alignment with principles (1-5)
```

---

### Week 5: Train PPO Agent (Online RL)

#### Human-in-the-Loop Setup
```powershell
# Start PPO training with practitioner feedback
python scripts/train_ppo_hitl.py \
    --pretrained-bcq models/bcq_treatment_agent.pt \
    --feedback-interface http://localhost:8003 \
    --episodes 10000 \
    --save-frequency 100

# Process:
# 1. Agent proposes treatment
# 2. Practitioner reviews (approve/modify/reject)
# 3. Agent learns from feedback
# 4. Iterate
```

**Budget for HITL:**
- 3 senior practitioners × 20 hours = 60 hours
- Rate: ₹2,000/hour
- Total: ₹120,000

---

## 🎯 Month 4-5: 10-Centre Pilot Deployment

### Week 1-2: Centre Selection & Setup

#### Selected Centres (Target)
1. **AIIMS Ayurveda Dept** (Delhi) - Tier 1 hospital
2. **NIA Jaipur** - National institute
3. **IPGT&RA Jamnagar** - Research institute
4. **State Ayurveda Hospital** (Kerala) - High volume
5. **State Ayurveda Hospital** (Maharashtra)
6. **CHC with AYUSH wing** (Rajasthan) - Rural
7. **CHC with AYUSH wing** (Uttarakhand) - Rural
8. **Private AYUSH Clinic** (Bangalore) - Urban
9. **Private AYUSH Clinic** (Mumbai) - Urban
10. **Wellness Centre** (Pune) - Preventive care

#### Hardware Deployment
```powershell
# Per centre:
# - 1 Raspberry Pi 5 (8GB) - ₹8,000
# - 1 USB Microphone - ₹2,000
# - 1 Monitor (optional) - ₹10,000
# - Internet connection (existing)
# Total per centre: ₹20,000
# Total 10 centres: ₹200,000
```

#### Software Setup
```powershell
# On each Raspberry Pi
./deployment/edge/setup_pi.sh

# Installs:
# - ONNX Runtime
# - Python 3.11
# - All dependencies
# - Converts models to ONNX
# - Sets up auto-start service
```

---

### Week 3-4: Training & Go-Live

#### Practitioner Training (2 days per centre)

**Day 1: System Training**
- How to record voice notes
- How to review NER extractions
- How to approve/modify treatment recommendations
- How to report adverse events
- Data privacy protocols

**Day 2: Hands-On Practice**
- Process 10 test patients
- Troubleshoot issues
- Q&A session

**Training Materials:**
- Video tutorials (Hindi + English)
- Quick reference cards
- Troubleshooting guide
- 24/7 helpline number

#### Go-Live Checklist
- [ ] All hardware installed
- [ ] Network connectivity tested
- [ ] Models deployed and verified
- [ ] 2 practitioners trained per centre
- [ ] Ethics approval obtained
- [ ] Patient consent forms ready
- [ ] Monitoring dashboard live

---

### Week 5-8: Active Monitoring

#### Daily Monitoring
```powershell
# Start monitoring dashboard
python scripts/pilot_monitoring_dashboard.py --port 8004

# Open: http://localhost:8004
# Displays:
# - Patients processed per centre (real-time)
# - Average processing time
# - NER accuracy (manual corrections)
# - Treatment acceptance rate
# - Adverse events
# - System uptime
```

#### Weekly Check-ins
- Video call with each centre (30 min)
- Review metrics
- Collect feedback
- Address issues
- Share best practices

#### Data Collection
```powershell
# Export pilot data weekly
python scripts/export_pilot_data.py \
    --centres all \
    --week 1 \
    --output data/pilot/week_1_data.csv

# Analyze
python scripts/analyze_pilot_data.py \
    --input data/pilot/week_1_data.csv \
    --report reports/pilot_week_1.html
```

---

## 🎯 Month 6: Evaluation & Scale-Up Planning

### Week 1-2: Comprehensive Evaluation

#### Quantitative Metrics
```python
# Run evaluation script
python scripts/evaluate_pilot.py --duration 2months

# Metrics:
# 1. System Performance
#    - Uptime: Target >99%
#    - ASR accuracy: Target >90%
#    - NER F1: Target >85%
#    - Processing time: Target <2min per patient

# 2. Clinical Outcomes
#    - Treatment acceptance rate: Target >70%
#    - Patient satisfaction: Target >4.0/5
#    - Adverse events: Target <2%
#    - Practitioner time saved: Target >30%

# 3. Research Contributions
#    - Novel Prakriti-disease correlations
#    - Herb efficacy in real-world settings
#    - Dosha imbalance patterns
```

#### Qualitative Feedback
```powershell
# Conduct interviews
python scripts/schedule_interviews.py \
    --practitioners 20 \
    --patients 50 \
    --duration 30min

# Questions:
# - What worked well?
# - What needs improvement?
# - Would you continue using the system?
# - What features are missing?
```

---

### Week 3-4: Publication & Dissemination

#### Research Papers (Target)

**Paper 1: System Architecture**
- Journal: Journal of Biomedical Informatics
- Title: "AyushNetra: A Federated AI Platform for AYUSH Healthcare"
- Submission: Month 6, Week 3

**Paper 2: Clinical Validation**
- Journal: Journal of Ayurveda and Integrative Medicine
- Title: "Real-World Validation of AI-Assisted AYUSH Treatment Recommendations"
- Submission: Month 6, Week 4

**Paper 3: Novel Research**
- Journal: Nature Machine Intelligence
- Title: "Prakriti-Weighted Graph Neural Networks for Disease Outbreak Forecasting"
- Submission: Month 7

#### Conference Presentations
- AAAI 2026 (AI applications)
- AMIA 2026 (Medical informatics)
- ICML 2026 (Machine learning)
- AYUSH Research Convention 2026

---

### Week 4: Scale-Up Planning

#### Phase 2 Expansion (Next 6 months)
```
Target: 100 centres
- 50 public AYUSH hospitals
- 30 CHCs with AYUSH
- 20 private clinics

Investment: ₹2 crore
- Hardware: ₹20 lakh (100 × ₹20k)
- Training: ₹30 lakh
- Cloud infrastructure: ₹50 lakh/year
- Team expansion: ₹1 crore (10 engineers, 5 researchers)
```

#### Funding Applications
- **BIRAC/SITARE** - ₹2 crore
- **DST Technology Development** - ₹1.5 crore
- **AYUSH Ministry Innovation** - ₹1 crore
- **Total target funding:** ₹4.5 crore

---

## Quick Start (Month 3, Do This NOW)

### Day 1: AHMIS Access
```powershell
# Draft data access request
python scripts/generate_ahmis_request_letter.py \
    --institution "Your Institution" \
    --purpose "AI Training for IndiaAI Challenge" \
    --output letters/ahmis_data_request.pdf

# Email to: ahmis-support@ayush.gov.in
```

### Day 2-7: Ethics Approval
```powershell
# Prepare IRB application
python scripts/generate_irb_application.py \
    --protocol data/ethics/protocol_v1.pdf \
    --consent-form data/ethics/consent_form_v1.pdf \
    --output applications/irb_application.pdf

# Submit to institutional ethics committee
# Timeline: 2-4 weeks for approval
```

### Day 8-14: Synthetic Data Training (While Waiting)
```powershell
# Generate synthetic AHMIS data for testing
python scripts/generate_synthetic_ahmis.py \
    --patients 10000 \
    --output data/synthetic/ahmis_synthetic.csv

# Train BCQ on synthetic data
python scripts/train_bcq_agent.py \
    --dataset data/synthetic/ahmis_synthetic.csv \
    --epochs 500 \
    --output models/bcq_synthetic.pt

# This validates training pipeline before real data arrives
```

---

## Success Metrics Summary

### Month 3: RL Training
✅ **Must Have:**
- [ ] BCQ agent trained on >50k episodes
- [ ] Average reward >0.75
- [ ] Safety violations <1%
- [ ] Expert validation >80% appropriate

### Month 4-5: Pilot Deployment
✅ **Must Have:**
- [ ] 10 centres deployed
- [ ] >500 patients processed
- [ ] System uptime >99%
- [ ] Practitioner satisfaction >4/5

### Month 6: Evaluation
✅ **Must Have:**
- [ ] 2 research papers submitted
- [ ] Funding applications submitted
- [ ] Scale-up plan approved
- [ ] Pilot success metrics met

---

## Budget Summary

| Phase | Cost (₹) |
|-------|----------|
| Month 3: RL Training | 1,50,000 |
| - AHMIS data access | 20,000 |
| - GPU cloud (training) | 50,000 |
| - HITL experts (60 hrs) | 1,20,000 |
| | |
| Month 4-5: Pilot | 3,50,000 |
| - Hardware (10 centres) | 2,00,000 |
| - Training (10 centres) | 1,00,000 |
| - Travel & logistics | 50,000 |
| | |
| Month 6: Evaluation | 1,00,000 |
| - Interviews & surveys | 30,000 |
| - Publication fees | 50,000 |
| - Miscellaneous | 20,000 |
| | |
| **TOTAL (Months 3-6)** | **₹6,00,000** |

---

## Risk Mitigation

**Risk 1: AHMIS data access denied**
- Mitigation: Use synthetic data + published case studies + small-scale data collection

**Risk 2: Low pilot adoption**
- Mitigation: Intensive training, 24/7 support, incentives for participation

**Risk 3: Poor model performance**
- Mitigation: Continuous retraining, human-in-loop fallback, conservative recommendations

**Risk 4: Funding shortfall**
- Mitigation: Phased deployment (5 centres first), open-source community support

---

## Contact & Support

**Project Lead:** [Your Name]
- Email: [your.email@institution.edu]
- Phone: [Your Phone]

**Technical Support:** 24/7 Helpline
- Phone: [Helpline Number]
- Email: support@ayushnetra.org

**Emergency Escalation:**
- Critical system failure: [Emergency Contact]
- Patient safety concern: [Medical Lead]

---

**Next Actions:**
1. Review WEEK_1_ACTION_PLAN.md
2. Run `python scripts/generate_sample_sentences.py --count 100`
3. Install Doccano: `pip install doccano`
4. Start annotating TODAY!
