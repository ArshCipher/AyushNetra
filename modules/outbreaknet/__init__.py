"""
AyushNetra Module 2: OutbreakNet
Disease outbreak detection and forecasting using anomaly detection + GNN
"""

__version__ = "2.0.0"

from .anomaly import AnomalyDetector, AnomalyResult
from .forecast import OutbreakGNN, ForecastResult
from .pipeline import OutbreakPipeline

__all__ = [
    "AnomalyDetector",
    "AnomalyResult",
    "OutbreakGNN",
    "ForecastResult",
    "OutbreakPipeline",
]
