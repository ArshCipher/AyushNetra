"""
Disease Graph Builder with Prakriti-Weighted Edges

Creates spatiotemporal graphs for disease outbreak forecasting.
Novel contribution: Edge weights based on Prakriti distribution similarity.
"""

import numpy as np
import pandas as pd
import torch
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from scipy.spatial.distance import cosine, euclidean
from sklearn.metrics.pairwise import haversine_distances


@dataclass
class NodeFeatures:
    """Features for each graph node (location)"""
    location_id: str
    latitude: float
    longitude: float
    population: int
    prakriti_distribution: np.ndarray  # [vata, pitta, kapha] proportions
    climate_zone: str
    disease_counts: np.ndarray  # Time series of disease counts
    temporal_features: np.ndarray  # [day_of_week, month, season, etc.]


@dataclass
class GraphData:
    """Complete graph structure for PyTorch Geometric"""
    x: torch.Tensor  # Node features [num_nodes, num_features]
    edge_index: torch.Tensor  # Edge connectivity [2, num_edges]
    edge_attr: torch.Tensor  # Edge weights [num_edges, edge_features]
    y: torch.Tensor  # Target values (future disease counts)
    
    def to(self, device: str):
        """Move all tensors to device"""
        self.x = self.x.to(device)
        self.edge_index = self.edge_index.to(device)
        self.edge_attr = self.edge_attr.to(device)
        self.y = self.y.to(device)
        return self


class DiseaseGraph:
    """
    Builds spatial graph connecting disease surveillance locations.
    """
    
    def __init__(
        self,
        max_distance_km: float = 200.0,
        k_nearest: int = 5,
        include_prakriti_weights: bool = True
    ):
        """
        Args:
            max_distance_km: Maximum distance to consider for edges
            k_nearest: Number of nearest neighbors to connect
            include_prakriti_weights: Use Prakriti similarity for edge weights
        """
        self.max_distance_km = max_distance_km
        self.k_nearest = k_nearest
        self.include_prakriti_weights = include_prakriti_weights
        
    def build_graph(
        self,
        nodes: List[NodeFeatures],
        disease: str,
        lookback_days: int = 14
    ) -> GraphData:
        """
        Build spatiotemporal graph from node features.
        
        Args:
            nodes: List of location features
            disease: Disease name for filtering
            lookback_days: Historical window for features
            
        Returns:
            GraphData object ready for STGCN
        """
        num_nodes = len(nodes)
        
        # Build node feature matrix
        node_features = []
        for node in nodes:
            features = self._extract_node_features(node, lookback_days)
            node_features.append(features)
        
        x = torch.FloatTensor(np.array(node_features))
        
        # Build edge connectivity and weights
        edge_index, edge_weights = self._build_edges(nodes)
        
        # Extract targets (next 7 days disease counts)
        targets = []
        for node in nodes:
            # Last 7 values of disease_counts as prediction target
            targets.append(node.disease_counts[-7:])
        
        y = torch.FloatTensor(np.array(targets))
        
        return GraphData(
            x=x,
            edge_index=edge_index,
            edge_attr=edge_weights,
            y=y
        )
    
    def _extract_node_features(
        self,
        node: NodeFeatures,
        lookback_days: int
    ) -> np.ndarray:
        """
        Extract feature vector for a node.
        
        Features:
        - Disease counts (last N days)
        - Prakriti distribution (3 values)
        - Population (normalized)
        - Temporal features
        - Climate encoding
        """
        features = []
        
        # Historical disease counts
        disease_history = node.disease_counts[-lookback_days:]
        features.extend(disease_history)
        
        # Prakriti distribution
        features.extend(node.prakriti_distribution)
        
        # Population (log-normalized)
        features.append(np.log10(node.population + 1))
        
        # Temporal features
        features.extend(node.temporal_features)
        
        # Climate one-hot encoding
        climate_zones = ['tropical', 'subtropical', 'temperate', 'arid', 'mountain']
        climate_encoding = [1.0 if node.climate_zone == zone else 0.0 
                          for zone in climate_zones]
        features.extend(climate_encoding)
        
        return np.array(features, dtype=np.float32)
    
    def _build_edges(
        self,
        nodes: List[NodeFeatures]
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Build edge connectivity based on spatial proximity and Prakriti similarity.
        
        Returns:
            edge_index: [2, num_edges] tensor
            edge_weights: [num_edges, num_edge_features] tensor
        """
        num_nodes = len(nodes)
        edges = []
        weights = []
        
        # Extract coordinates
        coords = np.array([
            [np.radians(node.latitude), np.radians(node.longitude)]
            for node in nodes
        ])
        
        # Compute pairwise haversine distances (in radians)
        distances_rad = haversine_distances(coords)
        distances_km = distances_rad * 6371  # Earth radius in km
        
        for i in range(num_nodes):
            # Get k-nearest neighbors within max distance
            neighbor_distances = distances_km[i]
            valid_neighbors = np.where(
                (neighbor_distances <= self.max_distance_km) & 
                (neighbor_distances > 0)
            )[0]
            
            # Sort by distance and take k nearest
            nearest_indices = valid_neighbors[
                np.argsort(neighbor_distances[valid_neighbors])[:self.k_nearest]
            ]
            
            for j in nearest_indices:
                # Bidirectional edges
                edges.append([i, j])
                edges.append([j, i])
                
                # Compute edge weight
                weight = self._compute_edge_weight(
                    nodes[i],
                    nodes[j],
                    distances_km[i, j]
                )
                weights.append(weight)
                weights.append(weight)  # Same weight for reverse edge
        
        edge_index = torch.LongTensor(np.array(edges).T)
        edge_weights = torch.FloatTensor(np.array(weights))
        
        return edge_index, edge_weights.unsqueeze(1)
    
    def _compute_edge_weight(
        self,
        node_i: NodeFeatures,
        node_j: NodeFeatures,
        distance_km: float
    ) -> float:
        """
        Compute edge weight combining distance and Prakriti similarity.
        
        Novel contribution: Prakriti-weighted edges.
        Hypothesis: Locations with similar Prakriti distributions show
        similar disease progression patterns.
        """
        # Distance-based weight (inverse distance)
        distance_weight = 1.0 / (1.0 + distance_km / 100.0)
        
        if not self.include_prakriti_weights:
            return distance_weight
        
        # Prakriti similarity (1 - cosine distance)
        prakriti_i = node_i.prakriti_distribution
        prakriti_j = node_j.prakriti_distribution
        
        # Handle edge case of zero vectors
        if np.sum(prakriti_i) == 0 or np.sum(prakriti_j) == 0:
            prakriti_similarity = 0.5
        else:
            prakriti_similarity = 1.0 - cosine(prakriti_i, prakriti_j)
        
        # Combined weight (geometric mean)
        combined_weight = np.sqrt(distance_weight * prakriti_similarity)
        
        return float(combined_weight)


class PrakritiWeightedGraph(DiseaseGraph):
    """
    Extended graph builder with advanced Prakriti weighting schemes.
    """
    
    def __init__(
        self,
        max_distance_km: float = 200.0,
        k_nearest: int = 5,
        prakriti_weight: float = 0.5,
        climate_weight: float = 0.3,
        population_weight: float = 0.2
    ):
        """
        Args:
            prakriti_weight: Importance of Prakriti similarity (0-1)
            climate_weight: Importance of climate similarity (0-1)
            population_weight: Importance of population similarity (0-1)
        """
        super().__init__(max_distance_km, k_nearest, True)
        
        # Normalize weights
        total = prakriti_weight + climate_weight + population_weight
        self.prakriti_w = prakriti_weight / total
        self.climate_w = climate_weight / total
        self.population_w = population_weight / total
    
    def _compute_edge_weight(
        self,
        node_i: NodeFeatures,
        node_j: NodeFeatures,
        distance_km: float
    ) -> float:
        """
        Multi-factor edge weight computation.
        """
        # Base distance weight
        distance_weight = 1.0 / (1.0 + distance_km / 100.0)
        
        # Prakriti similarity
        prakriti_i = node_i.prakriti_distribution
        prakriti_j = node_j.prakriti_distribution
        
        if np.sum(prakriti_i) > 0 and np.sum(prakriti_j) > 0:
            prakriti_sim = 1.0 - cosine(prakriti_i, prakriti_j)
        else:
            prakriti_sim = 0.5
        
        # Climate similarity
        climate_sim = 1.0 if node_i.climate_zone == node_j.climate_zone else 0.3
        
        # Population similarity (log ratio)
        pop_ratio = min(node_i.population, node_j.population) / \
                   max(node_i.population, node_j.population)
        population_sim = pop_ratio
        
        # Weighted combination
        feature_similarity = (
            self.prakriti_w * prakriti_sim +
            self.climate_w * climate_sim +
            self.population_w * population_sim
        )
        
        # Final weight combines distance and features
        final_weight = 0.6 * distance_weight + 0.4 * feature_similarity
        
        return float(final_weight)


def create_graph_from_dataframe(
    df: pd.DataFrame,
    disease: str,
    lookback_days: int = 14,
    forecast_days: int = 7
) -> GraphData:
    """
    Convenience function to create graph from pandas DataFrame.
    
    Expected columns:
    - location_id, latitude, longitude, population
    - vata_prop, pitta_prop, kapha_prop
    - climate_zone
    - date, disease, count
    
    Args:
        df: DataFrame with disease surveillance data
        disease: Disease name to filter
        lookback_days: Historical window
        forecast_days: Prediction horizon
        
    Returns:
        GraphData ready for STGCN training
    """
    # Filter disease
    disease_df = df[df['disease'] == disease].copy()
    
    # Group by location
    locations = disease_df['location_id'].unique()
    nodes = []
    
    for loc in locations:
        loc_df = disease_df[disease_df['location_id'] == loc].sort_values('date')
        
        if len(loc_df) < lookback_days + forecast_days:
            continue  # Skip locations with insufficient data
        
        # Extract node features
        node = NodeFeatures(
            location_id=loc,
            latitude=loc_df['latitude'].iloc[0],
            longitude=loc_df['longitude'].iloc[0],
            population=int(loc_df['population'].iloc[0]),
            prakriti_distribution=np.array([
                loc_df['vata_prop'].iloc[0],
                loc_df['pitta_prop'].iloc[0],
                loc_df['kapha_prop'].iloc[0]
            ]),
            climate_zone=loc_df['climate_zone'].iloc[0],
            disease_counts=loc_df['count'].values[-(lookback_days + forecast_days):-forecast_days],
            temporal_features=np.array([
                loc_df['date'].iloc[-1].dayofweek,
                loc_df['date'].iloc[-1].month,
                (loc_df['date'].iloc[-1].month - 1) // 3  # Season (0-3)
            ], dtype=np.float32)
        )
        nodes.append(node)
    
    # Build graph
    graph_builder = PrakritiWeightedGraph()
    return graph_builder.build_graph(nodes, disease, lookback_days)
