"""
OutbreakNet Disease Forecasting Module

Implements Spatiotemporal Graph Convolutional Network (STGCN) for disease outbreak
prediction with novel Prakriti-based edge weighting.
"""

from .stgcn import STGCNForecaster, STGCNModel
from .graph_builder import DiseaseGraph, PrakritiWeightedGraph

__all__ = [
    'STGCNForecaster',
    'STGCNModel',
    'DiseaseGraph',
    'PrakritiWeightedGraph'
]
