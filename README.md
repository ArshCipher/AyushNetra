# AyushNetra v2.0

**AI-Enabled Integrated Early Warning, Treatment & Lifestyle Recommendation System for AHMIS**

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-brightgreen)](https://www.docker.com/)
[![TRL](https://img.shields.io/badge/TRL-4%20→%209-orange)](docs/ARCHITECTURE.md)

## 🎯 Overview

AyushNetra transforms the Ayush Hospital Management Information System (AHMIS) — deployed across 12,000+ centres — into an intelligent health ecosystem delivering:

- **VoiceEHR**: Secure, voice-based multilingual EHR creation in 22 Indian languages
- **OutbreakNet**: Real-time disease outbreak detection and 7-14 day regional forecasting
- **TreatmentRL**: Personalized AYUSH treatment, dietary, yoga & lifestyle recommendations
- **ExplainAI**: Explainable, confidence-scored outputs with continuous clinical learning

## 🏗️ Architecture

```
AyushNetra/
├── modules/              # 4 Core AI Modules
│   ├── voiceehr/        # Voice-based EHR creation
│   ├── outbreaknet/     # Disease outbreak detection
│   ├── treatmentrl/     # Treatment recommendation engine
│   └── explainai/       # Explainability & monitoring
├── infrastructure/       # Federated learning & deployment
├── services/            # API layer & integrations
├── edge/                # Edge deployment (ONNX)
└── data/                # Data pipelines & governance
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Docker 26+
- Node.js 18+ (for frontend)
- GPU recommended (NVIDIA T4 or better) for training

### Installation

```bash
# Clone repository
git clone https://github.com/your-org/ayushnetra.git
cd ayushnetra

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup pre-commit hooks
pre-commit install

# Initialize data versioning
dvc init
```

### Run Locally

```bash
# Start all services
docker-compose up -d

# Access UI
open http://localhost:3000

# Access API docs
open http://localhost:8000/docs
```

## 📊 Modules

### Module 1: VoiceEHR
Voice-to-text → NER extraction → FHIR mapping → ABHA integration

**Tech Stack**: Whisper, SpaCy, IndicTrans2, HAPI FHIR

### Module 2: OutbreakNet
Anomaly detection (Isolation Forest + CUSUM) → Spatiotemporal GNN forecasting

**Tech Stack**: PyTorch Geometric, scikit-learn

### Module 3: TreatmentRL
Knowledge Graph constraints + Reinforcement Learning (PPO/BCQ)

**Tech Stack**: Neo4j, Stable-Baselines3, d3rlpy

### Module 4: ExplainAI
SHAP explanations + Confidence calibration + Drift monitoring

**Tech Stack**: SHAP, Evidently AI, MLflow

## 🔐 Security & Compliance

- ✅ DPDP Act 2023
- ✅ CERT-In Guidelines 2025
- ✅ NITI Aayog Responsible AI Principles
- ✅ ISO 42001 Aligned
- ✅ FHIR R4 / ABDM Compliant

**Privacy**: Federated learning ensures zero raw patient data leaves any AHMIS centre.

## 📈 Performance Targets

| Metric | Target | Current |
|--------|--------|---------|
| NER F1 Score | >0.85 | TBD |
| Anomaly Detection Precision | >0.85 | TBD |
| Outbreak Forecast RMSE | <15% | TBD |
| Expert Concordance | >80% | TBD |
| Inference Latency (p95) | <5s | TBD |

## 🛠️ Development

### Project Structure

```
ayushnetra/
├── modules/
│   ├── voiceehr/
│   │   ├── asr/              # Automatic Speech Recognition
│   │   ├── ner/              # Named Entity Recognition
│   │   ├── fhir/             # FHIR mapping
│   │   └── tests/
│   ├── outbreaknet/
│   │   ├── anomaly/          # Anomaly detection
│   │   ├── forecast/         # GNN forecasting
│   │   └── tests/
│   ├── treatmentrl/
│   │   ├── knowledge_graph/  # Neo4j AYUSH KG
│   │   ├── rl_agent/         # PPO/BCQ agents
│   │   └── tests/
│   └── explainai/
│       ├── shap/             # SHAP explainer
│       ├── confidence/       # Calibration
│       ├── monitoring/       # Drift detection
│       └── tests/
├── infrastructure/
│   ├── federated/            # Flower framework
│   ├── edge/                 # Edge deployment
│   └── cloud/                # Central aggregator
├── services/
│   ├── api/                  # FastAPI backend
│   ├── integrations/         # ABDM, Bhashini, AHMIS
│   └── frontend/             # React UI
├── data/
│   ├── pipelines/            # ETL, preprocessing
│   ├── governance/           # DVC, Great Expectations
│   └── synthetic/            # CTGAN data generation
├── deployment/
│   ├── docker/               # Dockerfiles
│   ├── k8s/                  # Kubernetes manifests
│   └── ansible/              # Provisioning scripts
├── docs/                     # Documentation
├── tests/                    # Integration tests
└── scripts/                  # Utility scripts
```

### Testing

```bash
# Unit tests
pytest tests/unit -v

# Integration tests
pytest tests/integration -v

# Coverage report
pytest --cov=modules --cov-report=html

# Security scan
bandit -r modules/ services/
```

### Code Quality

```bash
# Format code
black modules/ services/
isort modules/ services/

# Lint
pylint modules/ services/
mypy modules/ services/

# Security
safety check
```

## 📚 Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Data Governance](docs/DATA_GOVERNANCE.md)
- [Responsible AI](docs/RESPONSIBLE_AI.md)
- [Contributing Guidelines](CONTRIBUTING.md)

## 🗺️ Roadmap

### Stage 1: Solution Refinement & Pilot (Month 1-6) — ₹25L

- [x] Foundation setup
- [ ] AHMIS API integration
- [ ] Knowledge Graph construction
- [ ] NER model fine-tuning
- [ ] Federated infrastructure
- [ ] 50-centre pilot (Delhi, Kerala, Rajasthan)

### Stage 2: Deployment & Scale (Month 7-24) — ₹75L

- [ ] Month 7-9: 500 centres (10 states)
- [ ] Month 10-15: 3,000 centres (all 22 languages)
- [ ] Month 16-20: 12,000 centres (national)
- [ ] Month 21-24: Optimization & handover

**Current TRL**: 4 → **Target TRL**: 9 by Month 24

## 🤝 Team & Partners

- **Ministry of AYUSH**: Primary stakeholder
- **IndiaAI / MeitY**: Infrastructure + Bhashini
- **AI4Bharat (IIT Madras)**: IndicTrans2 support
- **CCRAS**: Research validation
- **NIC**: Government cloud + AHMIS access

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI Whisper (MIT)
- AI4Bharat IndicTrans2 (MIT)
- PyTorch Geometric (MIT)
- Stable-Baselines3 (MIT)
- Flower Federated Learning (Apache 2.0)

## 📞 Contact

For queries related to IndiaAI Innovation Challenge 2026:
- Email: [team@ayushnetra.ai](mailto:team@ayushnetra.ai)
- Website: [ayushnetra.ai](https://ayushnetra.ai)

---

**Built for IndiaAI Innovation Challenge 2026 | Problem Statement 3 — Ministry of AYUSH**
