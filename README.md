# AyushNetra

Early warning, voice EHR, and treatment recommendation system built for the Ayush Hospital Management Information System (AHMIS).

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-brightgreen)](https://www.docker.com/)

## Overview

AyushNetra extends AHMIS with four modules:

- **VoiceEHR**: Voice-based multilingual EHR creation across 22 Indian languages with FHIR mapping.
- **OutbreakNet**: Disease anomaly detection and 7-14 day regional outbreak forecasting.
- **TreatmentRL**: AYUSH treatment, diet, yoga, and lifestyle recommendations constrained by a clinical knowledge graph.
- **ExplainAI**: Feature attributions, confidence calibration, and model drift monitoring.

## Architecture

```
AyushNetra/
├── modules/
│   ├── voiceehr/        # ASR, NER, and FHIR mapping
│   ├── outbreaknet/     # Anomaly detection and GNN forecasting
│   ├── treatmentrl/     # Knowledge graph + RL recommendation engine
│   └── explainai/       # SHAP explanations, calibration, and drift monitoring
├── infrastructure/      # Federated learning (Flower), edge, and cloud services
├── services/            # FastAPI backend, ABDM/Bhashini/AHMIS integrations, React UI
├── edge/                # ONNX edge runtime
└── data/                # ETL pipelines, governance, and synthetic data generation
```

## Quick Start

### Prerequisites

- Python 3.10+
- Docker 26+
- Node.js 18+ (for frontend)
- NVIDIA GPU (T4 or better recommended for training)

### Installation

```bash
git clone https://github.com/ArshCipher/AyushNetra.git
cd AyushNetra

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt
pre-commit install
dvc init
```

### Run Locally

```bash
docker-compose up -d
```

- Frontend UI: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`

## Modules

### 1. VoiceEHR
Pipeline: Voice-to-text -> NER extraction -> FHIR mapping -> ABHA integration.  
Stack: Whisper, spaCy, IndicTrans2, HAPI FHIR.

### 2. OutbreakNet
Pipeline: Anomaly detection (Isolation Forest + CUSUM) -> Spatiotemporal GNN forecasting.  
Stack: PyTorch Geometric, scikit-learn.

### 3. TreatmentRL
Pipeline: Knowledge graph constraints + offline/online RL (PPO/BCQ).  
Stack: Neo4j, Stable-Baselines3, d3rlpy.

### 4. ExplainAI
Pipeline: SHAP explanations + confidence calibration + data/model drift monitoring.  
Stack: SHAP, Evidently AI, MLflow.

## Privacy & Compliance Design

Designed around:
- DPDP Act 2023
- CERT-In Guidelines
- FHIR R4 / ABDM standards
- Federated training via Flower so raw patient records stay local to each centre

## Target Benchmarks

| Metric | Target |
|--------|--------|
| NER F1 Score | > 0.85 |
| Anomaly Detection Precision | > 0.85 |
| Outbreak Forecast RMSE | < 15% |
| Expert Concordance | > 80% |
| Inference Latency (p95) | < 5s |

## Project Structure

```
AyushNetra/
├── modules/
│   ├── voiceehr/         # asr/, ner/, fhir/, tests/
│   ├── outbreaknet/      # anomaly/, forecast/, tests/
│   ├── treatmentrl/      # knowledge_graph/, rl_agent/, tests/
│   └── explainai/        # shap/, confidence/, monitoring/, tests/
├── infrastructure/       # federated/, edge/, cloud/
├── services/             # api/, integrations/, frontend/
├── data/                 # pipelines/, governance/, synthetic/
├── deployment/           # docker/, k8s/, ansible/
├── docs/
├── tests/
└── scripts/
```

## Development

### Testing

```bash
pytest tests/unit -v
pytest tests/integration -v
pytest --cov=modules --cov-report=html
bandit -r modules/ services/
```

### Formatting & Linting

```bash
black modules/ services/
isort modules/ services/
pylint modules/ services/
mypy modules/ services/
```

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Data Governance](docs/DATA_GOVERNANCE.md)
- [Responsible AI](docs/RESPONSIBLE_AI.md)
- [Contributing Guidelines](CONTRIBUTING.md)

## Roadmap

### Stage 1: Refinement & Pilot (Months 1-6)
- [x] Foundation setup
- [ ] AHMIS API integration
- [ ] Knowledge graph construction
- [ ] NER model fine-tuning
- [ ] Federated infrastructure
- [ ] 50-centre pilot (Delhi, Kerala, Rajasthan)

### Stage 2: Rollout (Months 7-24)
- [ ] Months 7-9: 500 centres (10 states)
- [ ] Months 10-15: 3,000 centres (all 22 languages)
- [ ] Months 16-20: 12,000 centres
- [ ] Months 21-24: Optimization and handover

## Dependencies & Credits

Built with OpenAI Whisper, AI4Bharat IndicTrans2, PyTorch Geometric, Stable-Baselines3, and Flower.

## License

MIT License. See [LICENSE](LICENSE) for details.
