"""
ExplainAI Module - Model Explainability and Monitoring

Provides:
- SHAP explanations for all AI models
- Confidence calibration and uncertainty quantification
- Data/concept drift detection
- Model performance monitoring
"""

from .shap_explainer import ModelExplainer, generate_shap_explanation
from .confidence import ConfidenceCalibrator, UncertaintyEstimator
from .monitoring import DriftDetector, ModelMonitor

__all__ = [
    'ModelExplainer',
    'generate_shap_explanation',
    'ConfidenceCalibrator',
    'UncertaintyEstimator',
    'DriftDetector',
    'ModelMonitor'
]
